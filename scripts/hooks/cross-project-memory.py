#!/usr/bin/env python3
"""PostToolUse hook: load another project's memory index when a session starts working in it.

Claude Code loads the auto-memory index (MEMORY.md) only for the project the
session started in. Work often wanders into a second repo, and that repo's
memories never load, so the session repeats mistakes they were written to stop.

When a file tool (Read, Edit, Write, Grep, Glob, NotebookEdit) or a Bash command
touches a path inside a project that has its own memory directory, this hook
adds that project's MEMORY.md to the session's context, once per project per
session. The project the session started in (CLAUDE_PROJECT_DIR, or the
payload's cwd when that is unset) is skipped, since Claude Code already loaded
it. The live cwd is not used for this: after a `cd` into another repo it points
at the very project whose memories are missing.

A path belongs to a project when one of its ancestors has a memory directory at
<config dir>/projects/<slug>/memory/MEMORY.md, where the slug is the absolute
path with every character other than a letter or digit replaced by "-" (how
Claude Code names project directories). The nearest such ancestor wins, so a
worktree under .claude/worktrees/ finds its main clone's memories.

A long index is cut the way Claude Code cuts its own (see fit_index), so a
second project's memories load exactly as they would have at session start.

Bash paths are pulled from the command text: any token starting with "/" or
"~/" (see BASH_PATH_RE), so markdown like "~~struck~~" isn't taken for a path.
A relative path in a Bash command is missed, which is rare enough to leave.
File-tool paths resolve against the payload's cwd.

Failures fail open: unreadable input or index files are skipped, as is a
"~name" path whose user doesn't exist, and if the state file can't be written
the index is injected again on a later call rather than never.
"""

import json
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import NamedTuple

PATH_KEYS = ("file_path", "path", "notebook_path")
# A "/" or "~/" path token, preceded by start of string, whitespace, a quote, "=", ":" or "("
# so `--dir=/x` and `"$(cat /x)"` count. URLs (`https://h/p`) match too, but resolve to no project.
BASH_PATH_RE = re.compile(r"""(?:^|[\s=:'"(])((?:~/|/)[^\s'";|&)<>`]+)""")
MAX_BASH_PATHS = 20
# Claude Code's own limits for the MEMORY.md it loads (2.1.x); fit_index() applies them the same way.
MAX_INDEX_LINES = 200
MAX_INDEX_CHARS = 25_000
STATE_DIR = Path(tempfile.gettempdir()) / "claude-cross-project-memory"


class ProjectMemory(NamedTuple):
    root: Path
    index: Path


def config_dir() -> Path:
    raw = os.environ.get("CLAUDE_CONFIG_DIR", "").strip()
    return Path(raw).expanduser() if raw else Path.home() / ".claude"


def project_slug(path: Path) -> str:
    """Claude Code's directory name for a project: every non-alphanumeric character becomes "-".

    project-docs-check.sh and project-meta-prompt.sh use `tr '/.' '--'`, which agrees
    only for paths made of letters, digits, "/" and ".".
    """
    return re.sub(r"[^A-Za-z0-9]", "-", str(path))


def find_memory(path: Path, projects: Path) -> ProjectMemory | None:
    """Return the nearest ancestor of path (itself included) that has a MEMORY.md."""
    for candidate in (path, *path.parents):
        index = projects / project_slug(candidate) / "memory" / "MEMORY.md"
        if index.is_file():
            return ProjectMemory(candidate, index)
    return None


def touched_paths(tool_name: str, tool_input: dict) -> list[str]:
    if tool_name == "Bash":
        command = tool_input.get("command") or ""
        return BASH_PATH_RE.findall(command)[:MAX_BASH_PATHS]
    return [
        tool_input[key] for key in PATH_KEYS if isinstance(tool_input.get(key), str)
    ]


def resolve(raw: str, cwd: str) -> Path:
    path = Path(raw).expanduser()
    if not path.is_absolute():
        path = Path(cwd) / path
    return path.resolve(strict=False)


def state_path(session_id: str) -> Path:
    return STATE_DIR / f"{re.sub(r'[^A-Za-z0-9_-]', '_', session_id) or 'unknown'}.json"


def load_seen(state_file: Path) -> set[str]:
    try:
        return set(json.loads(state_file.read_text()))
    except (OSError, ValueError, TypeError):
        return set()


def save_seen(state_file: Path, seen: set[str]) -> None:
    try:
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        state_file.write_text(json.dumps(sorted(seen)))
    except OSError:
        pass  # fail open: the index is injected again next time instead of never


def fit_index(raw: str) -> str:
    """Cut an index the way Claude Code cuts its own MEMORY.md, warning line included.

    Keep the first MAX_INDEX_LINES lines, then cut back to the last line break before
    MAX_INDEX_CHARS if that is still too long.
    """
    text = raw.strip()
    lines = text.count("\n") + 1
    over_lines, over_chars = lines > MAX_INDEX_LINES, len(text) > MAX_INDEX_CHARS
    if not over_lines and not over_chars:
        return text
    kept = "\n".join(text.split("\n")[:MAX_INDEX_LINES]) if over_lines else text
    if len(kept) > MAX_INDEX_CHARS:
        cut = kept.rfind("\n", 0, MAX_INDEX_CHARS)
        kept = kept[: cut if cut > 0 else MAX_INDEX_CHARS]
    if text[len(kept) : len(kept) + 1] == "\n":
        kept_lines = kept.count("\n") + 1
        lost = f"{lines - kept_lines} of {lines} lines were cut off, starting at line {kept_lines + 1}"
    else:
        lost = (
            f"everything after the first {len(kept)} characters of line 1 was cut off"
        )
    if over_lines and over_chars:
        size = f"{lines} lines and {len(text)} characters"
    elif over_lines:
        size = f"{lines} lines (limit: {MAX_INDEX_LINES})"
    else:
        size = f"{len(text)} characters (limit: {MAX_INDEX_CHARS}) — index entries are too long"
    return (
        f"{kept}\n\n> WARNING: MEMORY.md is {size}. Only part of it was loaded: {lost}. "
        "Keep index entries to one line under ~200 chars; move detail into topic files."
    )


def render_block(memory: ProjectMemory, raw: str) -> str:
    text = fit_index(raw)
    return (
        f"This session just touched `{memory.root}`, a different project from the one it started in, "
        f"and that project has saved memories Claude Code did not load. Its memory index "
        f"(`{memory.index}`) follows. Treat these as you would your own project's memories while "
        f"working in `{memory.root}`, and Read a memory file from `{memory.index.parent}/` when its line "
        f"looks relevant.\n\n{text}"
    )


def main() -> None:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        return
    if not isinstance(payload, dict) or not isinstance(payload.get("tool_input"), dict):
        return
    cwd = payload.get("cwd") or os.getcwd()
    projects = config_dir() / "projects"

    start = os.environ.get("CLAUDE_PROJECT_DIR") or cwd
    home = find_memory(resolve(start, cwd), projects)
    state_file = state_path(str(payload.get("session_id") or ""))
    seen = load_seen(state_file)

    blocks = []
    for raw in touched_paths(
        str(payload.get("tool_name") or ""), payload["tool_input"]
    ):
        try:
            memory = find_memory(resolve(raw, cwd), projects)
        except RuntimeError:  # expanduser() on "~name" for a user that doesn't exist
            continue
        if not memory or memory == home or str(memory.index) in seen:
            continue
        try:
            text = memory.index.read_text(errors="replace")
        except OSError:
            continue
        seen.add(str(memory.index))
        blocks.append(render_block(memory, text))

    if not blocks:
        return
    save_seen(state_file, seen)
    print(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": payload.get("hook_event_name", "PostToolUse"),
                    "additionalContext": "\n\n---\n\n".join(blocks),
                }
            }
        )
    )


if __name__ == "__main__":
    main()
