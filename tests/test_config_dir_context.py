"""Tests for the config-dir-context.py SessionStart/SubagentStart hook."""

import json
import os
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent
HOOK = REPO_ROOT / "scripts" / "hooks" / "config-dir-context.py"


def run_hook(stdin: str, config_dir: str | None) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_CONFIG_DIR"}
    if config_dir is not None:
        env["CLAUDE_CONFIG_DIR"] = config_dir
    return subprocess.run(
        [str(HOOK)],
        input=stdin,
        capture_output=True,
        text=True,
        env=env,
        timeout=5,
        check=False,
    )


def test_silent_when_config_dir_unset() -> None:
    result = run_hook('{"hook_event_name": "SessionStart"}', None)

    assert result.returncode == 0
    assert result.stdout == ""


def test_subagent_start_gets_resolved_dir(tmp_path: Path) -> None:
    result = run_hook('{"hook_event_name": "SubagentStart"}', str(tmp_path))

    output = json.loads(result.stdout)["hookSpecificOutput"]
    assert output["hookEventName"] == "SubagentStart"
    assert f"`{tmp_path.resolve()}/`" in output["additionalContext"]


def test_session_start_echoes_its_event_name(tmp_path: Path) -> None:
    result = run_hook('{"hook_event_name": "SessionStart"}', str(tmp_path))

    assert (
        json.loads(result.stdout)["hookSpecificOutput"]["hookEventName"]
        == "SessionStart"
    )


def test_unparseable_stdin_still_emits(tmp_path: Path) -> None:
    result = run_hook("not json", str(tmp_path))

    assert result.returncode == 0
    assert (
        json.loads(result.stdout)["hookSpecificOutput"]["hookEventName"]
        == "SessionStart"
    )


def test_silent_when_config_dir_is_the_default(tmp_path: Path) -> None:
    result = run_hook(
        '{"hook_event_name": "SessionStart"}', str(Path.home() / ".claude")
    )

    assert result.stdout == ""
