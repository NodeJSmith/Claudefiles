"""Tests for bin/review-census."""

import json
import runpy
from pathlib import Path

SCRIPT = Path(__file__).parent.parent / "bin" / "review-census"
_ns = runpy.run_path(str(SCRIPT))
scan_session, tally = _ns["scan_session"], _ns["tally"]


def tool_use(name: str, ts: str = "2026-10-14T12:00:00Z", **args) -> dict:
    block = {"type": "tool_use", "name": name, "input": args}
    return {"type": "assistant", "timestamp": ts, "message": {"content": [block]}}


def write(path: Path, entries: list[dict], entrypoint: str | None = None) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    head = {"type": "user", "entrypoint": entrypoint, "message": {"content": "hi"}}
    lines = [json.dumps(head)] if entrypoint else []
    lines += [json.dumps(e) for e in entries]
    path.write_text("\n".join(lines) + "\n")
    return path


def week(**cells) -> dict:
    empty = {"committed": 0, "reviewed": 0}
    return {
        kind: cells.get(kind, empty) for kind in ("interactive", "headless", "unknown")
    }


def test_reviewer_dispatched_from_a_subagent_counts_for_the_session(
    tmp_path: Path,
) -> None:
    commit = tool_use("Bash", command="git -C /repo commit -m x")
    main = write(tmp_path / "s1.jsonl", [commit], "cli")
    review = tool_use("Agent", subagent_type="code-reviewer")
    sub = write(tmp_path / "s1" / "subagents" / "agent-1.jsonl", [review])
    assert scan_session(main, [sub]) == {
        "kind": "interactive",
        "first_commit": "2026-10-14",
        "reviewed": True,
    }


def test_typed_mine_review_counts_and_sdk_session_is_headless(tmp_path: Path) -> None:
    slash = {
        "type": "user",
        "timestamp": "2026-10-14T11:00:00Z",
        "message": {"content": "<command-name>/mine-review</command-name>"},
    }
    commit = tool_use("Bash", command="git commit -F msg.md")
    main = write(tmp_path / "s2.jsonl", [slash, commit], "sdk-py")
    assert scan_session(main, []) == {
        "kind": "headless",
        "first_commit": "2026-10-14",
        "reviewed": True,
    }


def test_session_lands_in_week_of_its_first_commit(tmp_path: Path) -> None:
    entries = [
        tool_use("Bash", ts="2026-10-19T09:00:00Z", command="git commit -m b"),
        tool_use("Bash", ts="2026-10-12T09:00:00Z", command="git commit -m a"),
        tool_use("Agent", subagent_type="general-purpose"),
        tool_use("Bash", ts="2026-10-05T09:00:00Z", command="git commit-tree abc"),
    ]
    s = scan_session(write(tmp_path / "s3.jsonl", entries, "cli"), [])
    assert s["first_commit"] == "2026-10-12"
    committed = {"committed": 1, "reviewed": 0}
    assert tally([s]) == {"2026-W42": week(interactive=committed)}


def test_missing_entrypoint_is_unknown_not_headless(tmp_path: Path) -> None:
    commit = tool_use("Bash", command="git commit -m x")
    s = scan_session(write(tmp_path / "s4.jsonl", [commit]), [])
    assert s["kind"] == "unknown"


def test_session_without_a_commit_is_not_counted(tmp_path: Path) -> None:
    review = tool_use("Agent", subagent_type="code-reviewer")
    s = scan_session(write(tmp_path / "s5.jsonl", [review], "cli"), [])
    assert tally([s]) == {}


def commit_day_of(command: str) -> str | None:
    return _ns["classify_event"](tool_use("Bash", command=command))[1]


def test_commit_detected_only_where_a_command_starts() -> None:
    for command in (
        "git commit -m x",
        'git -C "/tmp/my repo" commit -m x',
        "git -C '/tmp/my repo' commit -m x",
        "cd repo && git commit -F msg.md && git push",
        "ruff check . ; git commit -m x",
        "out=$(git commit -m x)",
        "if true; then git commit -m x; fi",
        "GIT_EDITOR=true git commit --amend",
        "git add . && \\\n  git commit -m x",
    ):
        assert commit_day_of(command) == "2026-10-14", command
    for command in (
        "rg 'git commit' rules/common/git-workflow.md",
        "echo 'git commit -m example'",
        "git commit-tree abc",
        "git log --grep commit",
    ):
        assert commit_day_of(command) is None, command
