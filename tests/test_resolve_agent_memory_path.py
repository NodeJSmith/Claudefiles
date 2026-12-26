"""resolve-agent-memory-path: where a reviewer agent finds its saved notes."""

import os
import subprocess
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "bin" / "resolve-agent-memory-path"


def resolve(
    cwd: Path, config_dir: Path, **env: str
) -> subprocess.CompletedProcess[str]:
    base = {k: v for k, v in os.environ.items() if k != "AGENT_MEMORY_DIR"}
    return subprocess.run(
        [str(SCRIPT), "code-reviewer"],
        cwd=cwd,
        env={**base, "CLAUDE_CONFIG_DIR": str(config_dir), **env},
        capture_output=True,
        text=True,
        check=True,
    )


def test_defaults_to_the_current_repos_notes_and_creates_the_folder(
    tmp_path: Path,
) -> None:
    result = resolve(tmp_path, tmp_path / "config")

    path = Path(result.stdout.strip())
    assert path.is_relative_to(tmp_path / "config" / "projects")
    assert path.parent.is_dir()
    assert "skip the Read" in result.stderr


def test_lent_notes_are_used_and_nothing_is_created(tmp_path: Path) -> None:
    notes = tmp_path / "lent" / "code-reviewer" / "MEMORY.md"
    notes.parent.mkdir(parents=True)
    notes.write_text("a note\n")

    result = resolve(
        tmp_path, tmp_path / "config", AGENT_MEMORY_DIR=str(tmp_path / "lent")
    )

    assert result.stdout.strip() == str(notes)
    assert "read-only" in result.stderr
    assert not (tmp_path / "config").exists()


def test_missing_lent_notes_say_so_without_creating_them(tmp_path: Path) -> None:
    result = resolve(
        tmp_path, tmp_path / "config", AGENT_MEMORY_DIR=str(tmp_path / "lent")
    )

    assert "skip the Read" in result.stderr
    assert not (tmp_path / "lent").exists()
    assert not (tmp_path / "config").exists()
