"""Tests for the cross-project-memory.py PostToolUse hook."""

import json
import os
import re
import subprocess
import uuid
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent
HOOK = REPO_ROOT / "scripts" / "hooks" / "cross-project-memory.py"


def add_memory(config: Path, project: Path, text: str) -> Path:
    # Mirrors project_slug() in the hook, which can't be imported (hyphenated filename).
    index = (
        config
        / "projects"
        / re.sub(r"[^A-Za-z0-9]", "-", str(project))
        / "memory"
        / "MEMORY.md"
    )
    index.parent.mkdir(parents=True)
    index.write_text(text)
    return index


def run_hook(config: Path, event: dict, project_dir: Path | None = None) -> str:
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
    env["CLAUDE_CONFIG_DIR"] = str(config)
    if project_dir is not None:
        env["CLAUDE_PROJECT_DIR"] = str(project_dir)
    result = subprocess.run(
        [str(HOOK)],
        input=json.dumps(event),
        capture_output=True,
        text=True,
        env=env,
        timeout=5,
        check=True,
    )
    return result.stdout


def context(stdout: str) -> str:
    return json.loads(stdout)["hookSpecificOutput"]["additionalContext"]


def make_projects(tmp_path: Path) -> tuple[Path, Path, Path]:
    config = tmp_path / "config"
    home = tmp_path / "home-repo"
    other = tmp_path / "other-repo"
    for d in (home, other):
        d.mkdir()
    add_memory(config, home, "- home memory")
    add_memory(config, other, "- other memory")
    return config, home, other


def payload(
    home: Path, tool: str, tool_input: dict, session: str | None = None
) -> dict:
    return {
        "session_id": session or uuid.uuid4().hex,
        "cwd": str(home),
        "tool_name": tool,
        "tool_input": tool_input,
        "hook_event_name": "PostToolUse",
    }


def test_read_in_other_project_injects_its_index(tmp_path: Path) -> None:
    config, home, other = make_projects(tmp_path)

    out = run_hook(
        config, payload(home, "Read", {"file_path": str(other / "src" / "a.py")})
    )

    assert "- other memory" in context(out)
    assert "- home memory" not in context(out)


def test_own_project_is_skipped(tmp_path: Path) -> None:
    config, home, _ = make_projects(tmp_path)

    assert (
        run_hook(config, payload(home, "Edit", {"file_path": str(home / "x.py")})) == ""
    )


def test_worktree_of_own_project_is_skipped(tmp_path: Path) -> None:
    config, home, _ = make_projects(tmp_path)

    out = run_hook(
        config,
        payload(
            home,
            "Read",
            {"file_path": str(home / ".claude" / "worktrees" / "b" / "x.py")},
        ),
    )

    assert out == ""


def test_only_once_per_session(tmp_path: Path) -> None:
    config, home, other = make_projects(tmp_path)
    session = uuid.uuid4().hex

    first = run_hook(
        config, payload(home, "Read", {"file_path": str(other / "a")}, session)
    )
    second = run_hook(config, payload(home, "Grep", {"path": str(other)}, session))

    assert "- other memory" in context(first)
    assert second == ""


def test_bash_command_paths_are_detected(tmp_path: Path) -> None:
    config, home, other = make_projects(tmp_path)

    out = run_hook(
        config, payload(home, "Bash", {"command": f"git -C {other} log -1 | head"})
    )

    assert "- other memory" in context(out)


def test_tilde_word_in_bash_command_is_not_a_path(tmp_path: Path) -> None:
    config, home, other = make_projects(tmp_path)

    out = run_hook(
        config,
        payload(home, "Bash", {"command": f"echo '~~done~~' > {other}/notes.md"}),
    )

    assert "- other memory" in context(out)


def test_unknown_user_home_is_skipped(tmp_path: Path) -> None:
    config, home, _ = make_projects(tmp_path)

    out = run_hook(
        config, payload(home, "Read", {"file_path": "~no-such-user-xyz/a.md"})
    )

    assert out == ""


def test_project_without_memories_is_silent(tmp_path: Path) -> None:
    config, home, _ = make_projects(tmp_path)
    bare = tmp_path / "bare-repo"
    bare.mkdir()

    assert run_hook(config, payload(home, "Read", {"file_path": str(bare / "a")})) == ""


def test_garbage_stdin_is_silent(tmp_path: Path) -> None:
    result = subprocess.run(
        [str(HOOK)],
        input="not json",
        capture_output=True,
        text=True,
        env={**os.environ, "CLAUDE_CONFIG_DIR": str(tmp_path)},
        timeout=5,
        check=False,
    )

    assert result.returncode == 0
    assert result.stdout == ""


def test_cd_into_other_project_still_injects_it(tmp_path: Path) -> None:
    config, home, other = make_projects(tmp_path)
    event = payload(other, "Read", {"file_path": str(other / "a.py")})

    out = run_hook(config, event, project_dir=home)

    assert "- other memory" in context(out)


def test_long_line_is_cut_at_char_limit(tmp_path: Path) -> None:
    config, home, _ = make_projects(tmp_path)
    big = tmp_path / "big-repo"
    big.mkdir()
    add_memory(config, big, "x" * 30_000)

    out = context(
        run_hook(config, payload(home, "Read", {"file_path": str(big / "a")}))
    )

    assert "x" * 25_000 in out
    assert "x" * 25_001 not in out
    assert "everything after the first 25000 characters of line 1 was cut off" in out


def test_index_over_200_lines_keeps_the_first_200(tmp_path: Path) -> None:
    config, home, _ = make_projects(tmp_path)
    big = tmp_path / "big-repo"
    big.mkdir()
    add_memory(config, big, "\n".join(f"- entry {n}" for n in range(1, 251)))

    out = context(
        run_hook(config, payload(home, "Read", {"file_path": str(big / "a")}))
    )

    assert "- entry 200\n" in out
    assert "- entry 201" not in out
    assert "MEMORY.md is 250 lines (limit: 200)" in out
    assert "50 of 250 lines were cut off, starting at line 201" in out
