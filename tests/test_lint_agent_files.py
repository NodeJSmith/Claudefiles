"""Tests for bin/lint-agent-files."""

import runpy
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).parent.parent
SCRIPT = REPO_ROOT / "bin" / "lint-agent-files"
SUBPROCESS_TIMEOUT_SECONDS = 30


def _load_script() -> dict:
    return runpy.run_path(str(SCRIPT))


def _write_skill(root: Path, dirname: str, name: str, description: str) -> Path:
    skill_dir = root / "skills" / dirname
    skill_dir.mkdir(parents=True)
    path = skill_dir / "SKILL.md"
    path.write_text(f"---\nname: {name}\ndescription: {description}\n---\nbody\n")
    return path


def _write_agent(root: Path, filename: str, name: str, description: str) -> Path:
    agents_dir = root / "agents"
    agents_dir.mkdir(parents=True, exist_ok=True)
    path = agents_dir / filename
    path.write_text(f"---\nname: {name}\ndescription: {description}\n---\nbody\n")
    return path


def test_lint_agent_files_passes_current_repo() -> None:
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "."],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
        timeout=SUBPROCESS_TIMEOUT_SECONDS,
        check=False,
    )

    assert result.returncode == 0
    assert "OK" in result.stdout


def test_valid_skill_and_agent_pass(tmp_path: Path) -> None:
    _write_skill(
        tmp_path, "good-skill", "good-skill", '"Use when testing. Does a thing."'
    )
    _write_agent(tmp_path, "good-agent.md", "good-agent", "An agent for testing.")

    module = _load_script()
    errors = module["check_skill"](
        tmp_path / "skills" / "good-skill" / "SKILL.md", tmp_path
    )
    errors += module["check_agent"](tmp_path / "agents" / "good-agent.md", tmp_path)

    assert errors == []


def test_skill_missing_frontmatter(tmp_path: Path) -> None:
    skill_dir = tmp_path / "skills" / "no-frontmatter"
    skill_dir.mkdir(parents=True)
    path = skill_dir / "SKILL.md"
    path.write_text("no frontmatter block here\n")

    module = _load_script()
    errors = module["check_skill"](path, tmp_path)

    assert len(errors) == 1
    assert "must have YAML frontmatter" in errors[0]


def test_skill_missing_name_field(tmp_path: Path) -> None:
    skill_dir = tmp_path / "skills" / "no-name"
    skill_dir.mkdir(parents=True)
    path = skill_dir / "SKILL.md"
    path.write_text('---\ndescription: "Use when testing."\n---\nbody\n')

    module = _load_script()
    errors = module["check_skill"](path, tmp_path)

    assert any("missing required 'name' field" in e for e in errors)


def test_skill_missing_description_field(tmp_path: Path) -> None:
    path = _write_skill(tmp_path, "no-desc", "no-desc", "")
    path.write_text("---\nname: no-desc\n---\nbody\n")

    module = _load_script()
    errors = module["check_skill"](path, tmp_path)

    assert any("missing required 'description' field" in e for e in errors)


def test_skill_name_not_kebab_case(tmp_path: Path) -> None:
    path = _write_skill(
        tmp_path, "bad-name", "BadName_Not_Kebab", '"Use when testing."'
    )

    module = _load_script()
    errors = module["check_skill"](path, tmp_path)

    assert any("lowercase" in e for e in errors)


def test_skill_name_must_match_parent_directory(tmp_path: Path) -> None:
    path = _write_skill(tmp_path, "actual-dir", "different-name", '"Use when testing."')

    module = _load_script()
    errors = module["check_skill"](path, tmp_path)

    assert any("must match parent directory 'actual-dir'" in e for e in errors)


def test_skill_description_without_trigger_phrase(tmp_path: Path) -> None:
    path = _write_skill(
        tmp_path, "no-trigger", "no-trigger", '"Does something useful."'
    )

    module = _load_script()
    errors = module["check_skill"](path, tmp_path)

    assert any("Use when..." in e for e in errors)


@pytest.mark.parametrize("fragment", ["review PR <number>", "a < b", "a -> b"])
def test_skill_description_with_angle_bracket_flagged(
    tmp_path: Path, fragment: str
) -> None:
    path = _write_skill(
        tmp_path, "has-bracket", "has-bracket", f'"Use when testing: {fragment}."'
    )

    module = _load_script()
    errors = module["check_skill"](path, tmp_path)

    assert len(errors) == 1
    assert "skills/has-bracket/SKILL.md" in errors[0]
    assert "must not contain '<' or '>'" in errors[0]


def test_skill_angle_brackets_outside_description_not_flagged(tmp_path: Path) -> None:
    path = _write_skill(tmp_path, "body-only", "body-only", '"Use when testing."')
    path.write_text(
        '---\nname: body-only\ndescription: "Use when testing."\n'
        'argument-hint: "<number>"\n---\nRun `/body-only <number>`.\n'
    )

    module = _load_script()
    errors = module["check_skill"](path, tmp_path)

    assert errors == []


def test_agent_missing_name_field(tmp_path: Path) -> None:
    path = _write_agent(tmp_path, "no-name.md", "", "")
    path.write_text('---\ndescription: "an agent"\n---\nbody\n')

    module = _load_script()
    errors = module["check_agent"](path, tmp_path)

    assert any("missing required 'name' field" in e for e in errors)


def test_agent_missing_description_field(tmp_path: Path) -> None:
    path = _write_agent(tmp_path, "no-desc.md", "", "")
    path.write_text("---\nname: no-desc\n---\nbody\n")

    module = _load_script()
    errors = module["check_agent"](path, tmp_path)

    assert any("missing required 'description' field" in e for e in errors)


def test_hardcoded_username_path_flagged(tmp_path: Path) -> None:
    path = tmp_path / "CLAUDE.md"
    path.write_text("absolute path /home/jessica/foo/bar for testing\n")

    module = _load_script()
    errors = module["check_hardcoded_paths"](path, tmp_path)

    assert len(errors) == 1
    assert "/home/jessica/" in errors[0]


def test_tilde_and_generic_paths_not_flagged(tmp_path: Path) -> None:
    path = tmp_path / "CLAUDE.md"
    path.write_text("tilde path ~/.claude/ is fine\ngeneric /home/user/ is fine\n")

    module = _load_script()
    errors = module["check_hardcoded_paths"](path, tmp_path)

    assert errors == []


def test_cli_reports_multiple_errors_and_exits_nonzero(tmp_path: Path) -> None:
    _write_skill(tmp_path, "broken", "broken", '"no trigger phrase here"')

    result = subprocess.run(
        [sys.executable, str(SCRIPT), str(tmp_path)],
        capture_output=True,
        text=True,
        timeout=SUBPROCESS_TIMEOUT_SECONDS,
        check=False,
    )

    assert result.returncode == 1
    assert "Use when..." in result.stderr


def test_markdown_path_that_is_not_a_file_is_skipped(tmp_path: Path) -> None:
    (tmp_path / ".claude" / "loop.md").mkdir(parents=True)

    result = subprocess.run(
        [sys.executable, str(SCRIPT), str(tmp_path)],
        capture_output=True,
        text=True,
        timeout=SUBPROCESS_TIMEOUT_SECONDS,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr


def test_malformed_opening_delimiter_not_treated_as_frontmatter(tmp_path: Path) -> None:
    path = tmp_path / "CLAUDE.md"
    path.write_text(
        '---invalid\nname: x\ndescription: "Use when testing."\n---\nbody\n'
    )

    module = _load_script()
    fm = module["parse_frontmatter"](path.read_text())

    assert fm is None


def test_embedded_triple_dash_does_not_satisfy_closing_delimiter(
    tmp_path: Path,
) -> None:
    # A "---" appearing mid-body must not substitute for a missing closing
    # delimiter on its own line.
    text = "---\nname: x\ndescription: has --- embedded, no real closer\nbody\n"

    module = _load_script()
    fm = module["parse_frontmatter"](text)

    assert fm is None


def test_agents_dir_passed_directly_is_scanned(tmp_path: Path) -> None:
    agents_dir = tmp_path / "agents"
    agents_dir.mkdir()
    (agents_dir / "broken.md").write_text("---\nname: broken\n---\nbody\n")

    result = subprocess.run(
        [sys.executable, str(SCRIPT), str(agents_dir)],
        capture_output=True,
        text=True,
        timeout=SUBPROCESS_TIMEOUT_SECONDS,
        check=False,
    )

    assert result.returncode == 1
    assert "missing required 'description' field" in result.stderr


def _write_shell_script(root: Path, subdir: str, filename: str, body: str) -> Path:
    script_dir = root / subdir
    script_dir.mkdir(parents=True, exist_ok=True)
    path = script_dir / filename
    path.write_text(body)
    path.chmod(0o755)
    return path


def test_bare_claude_config_path_flagged(tmp_path: Path) -> None:
    path = _write_shell_script(
        tmp_path,
        "scripts/hooks",
        "example.sh",
        '#!/usr/bin/env bash\nfind ~/.claude/projects -name "*.jsonl"\n',
    )

    module = _load_script()
    errors = module["check_hardcoded_config_dir"](path, tmp_path)

    assert len(errors) == 1
    assert "~/.claude" in errors[0]


def test_bare_home_claude_config_path_flagged(tmp_path: Path) -> None:
    path = _write_shell_script(
        tmp_path,
        "bin",
        "example",
        '#!/usr/bin/env bash\ncat "$HOME/.claude/settings.json"\n',
    )

    module = _load_script()
    errors = module["check_hardcoded_config_dir"](path, tmp_path)

    assert len(errors) == 1
    assert "$HOME/.claude" in errors[0]


def test_guarded_claude_config_dir_not_flagged(tmp_path: Path) -> None:
    path = _write_shell_script(
        tmp_path,
        "scripts/hooks",
        "example.sh",
        '#!/usr/bin/env bash\nconfig_dir="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"\n'
        'other="${CLAUDE_CONFIG_DIR:-~/.claude}"\n',
    )

    module = _load_script()
    errors = module["check_hardcoded_config_dir"](path, tmp_path)

    assert errors == []


def test_comment_mentioning_bare_path_not_flagged(tmp_path: Path) -> None:
    path = _write_shell_script(
        tmp_path,
        "scripts/hooks",
        "example.sh",
        "#!/usr/bin/env bash\n"
        "# e.g. a command like `grep foo ~/.claude/projects`\n"
        "#   or one referencing $HOME/.claude/skills directly\n"
        "exit 0\n",
    )

    module = _load_script()
    errors = module["check_hardcoded_config_dir"](path, tmp_path)

    assert errors == []


def test_trailing_inline_comment_with_bare_path_not_flagged(tmp_path: Path) -> None:
    path = _write_shell_script(
        tmp_path,
        "scripts/hooks",
        "example.sh",
        "#!/usr/bin/env bash\n"
        "do_something foo bar  # matches paths like ~/.claude/projects\n",
    )

    module = _load_script()
    errors = module["check_hardcoded_config_dir"](path, tmp_path)

    assert errors == []


def test_non_shell_script_not_scanned(tmp_path: Path) -> None:
    path = _write_shell_script(
        tmp_path,
        "scripts/hooks",
        "example.py",
        '#!/usr/bin/env python3\npath = "~/.claude/projects"\n',
    )

    module = _load_script()
    assert path not in module["iter_shell_scripts"](tmp_path)


def test_cli_flags_bare_claude_config_path_in_hook_script(tmp_path: Path) -> None:
    _write_shell_script(
        tmp_path,
        "scripts/hooks",
        "broken.sh",
        '#!/usr/bin/env bash\nfind ~/.claude/projects -name "*.jsonl"\n',
    )

    result = subprocess.run(
        [sys.executable, str(SCRIPT), str(tmp_path)],
        capture_output=True,
        text=True,
        timeout=SUBPROCESS_TIMEOUT_SECONDS,
        check=False,
    )

    assert result.returncode == 1
    assert "hard-coded '~/.claude'" in result.stderr


def test_bin_dir_passed_directly_is_scanned(tmp_path: Path) -> None:
    bin_dir = tmp_path / "bin"
    _write_shell_script(
        tmp_path,
        "bin",
        "broken",
        '#!/usr/bin/env bash\nfind ~/.claude/projects -name "*.jsonl"\n',
    )

    module = _load_script()
    scripts = module["iter_shell_scripts"](bin_dir)

    assert scripts == [bin_dir / "broken"]


def test_scripts_hooks_dir_passed_directly_is_scanned(tmp_path: Path) -> None:
    hooks_dir = tmp_path / "scripts" / "hooks"
    _write_shell_script(
        tmp_path,
        "scripts/hooks",
        "broken.sh",
        '#!/usr/bin/env bash\nfind ~/.claude/projects -name "*.jsonl"\n',
    )

    module = _load_script()
    scripts = module["iter_shell_scripts"](hooks_dir)

    assert scripts == [hooks_dir / "broken.sh"]


def test_cli_flags_bare_path_when_bin_dir_passed_directly(tmp_path: Path) -> None:
    bin_dir = tmp_path / "bin"
    _write_shell_script(
        tmp_path,
        "bin",
        "broken",
        '#!/usr/bin/env bash\nfind ~/.claude/projects -name "*.jsonl"\n',
    )

    result = subprocess.run(
        [sys.executable, str(SCRIPT), str(bin_dir)],
        capture_output=True,
        text=True,
        timeout=SUBPROCESS_TIMEOUT_SECONDS,
        check=False,
    )

    assert result.returncode == 1
    assert "hard-coded '~/.claude'" in result.stderr


def test_scripts_root_dir_passed_directly_scans_nested_hooks(tmp_path: Path) -> None:
    # root ends in "scripts" (a prefix of the "scripts/hooks" subdir entry,
    # not the whole thing) — resolve_target_dir must append only the
    # remainder ("hooks"), not re-append "scripts/hooks" under it.
    scripts_dir = tmp_path / "scripts"
    path = _write_shell_script(
        tmp_path,
        "scripts/hooks",
        "broken.sh",
        '#!/usr/bin/env bash\nfind ~/.claude/projects -name "*.jsonl"\n',
    )

    module = _load_script()
    scripts = module["iter_shell_scripts"](scripts_dir)

    assert scripts == [path]


def test_cli_flags_bare_path_when_scripts_root_dir_passed_directly(
    tmp_path: Path,
) -> None:
    scripts_dir = tmp_path / "scripts"
    _write_shell_script(
        tmp_path,
        "scripts/hooks",
        "broken.sh",
        '#!/usr/bin/env bash\nfind ~/.claude/projects -name "*.jsonl"\n',
    )

    result = subprocess.run(
        [sys.executable, str(SCRIPT), str(scripts_dir)],
        capture_output=True,
        text=True,
        timeout=SUBPROCESS_TIMEOUT_SECONDS,
        check=False,
    )

    assert result.returncode == 1
    assert "hard-coded '~/.claude'" in result.stderr


def test_nested_script_dir_not_scanned_twice(tmp_path: Path) -> None:
    # root's own name coincidentally matches one SHELL_SCRIPT_DIRS entry
    # ("bin") while also containing another nested inside it
    # ("scripts/hooks") — the nested file must be found once, not twice.
    root = tmp_path / "bin"
    path = _write_shell_script(
        root,
        "scripts/hooks",
        "broken.sh",
        '#!/usr/bin/env bash\nfind ~/.claude/projects -name "*.jsonl"\n',
    )

    module = _load_script()
    scripts = module["iter_shell_scripts"](root)

    assert scripts == [path]


def test_skill_self_reference_through_config_dir_flagged(tmp_path: Path) -> None:
    path = _write_skill(tmp_path, "self-ref", "self-ref", '"Use when testing."')
    path.write_text(
        path.read_text()
        + "Read `${CLAUDE_CONFIG_DIR:-~/.claude}/skills/self-ref/worker.md`.\n"
    )

    module = _load_script()
    errors = module["check_skill"](path, tmp_path)

    assert any("${CLAUDE_SKILL_DIR}" in e for e in errors)


def test_skill_reference_to_other_skill_through_config_dir_not_flagged(
    tmp_path: Path,
) -> None:
    path = _write_skill(tmp_path, "cross-ref", "cross-ref", '"Use when testing."')
    path.write_text(
        path.read_text()
        + "Read `${CLAUDE_CONFIG_DIR:-~/.claude}/skills/other-skill/worker.md`"
        " and `${CLAUDE_SKILL_DIR}/own.md`.\n"
    )

    module = _load_script()
    errors = module["check_skill"](path, tmp_path)

    assert errors == []


@pytest.mark.parametrize(
    "git_marker", ["file", "dir"], ids=["worktree", "nested-clone"]
)
def test_cli_skips_other_checkouts_under_root(tmp_path: Path, git_marker: str) -> None:
    _write_skill(
        tmp_path, "good-skill", "good-skill", '"Use when testing. Does a thing."'
    )
    other = tmp_path / ".claude" / "worktrees" / "old-branch"
    other.mkdir(parents=True)
    if git_marker == "file":
        (other / ".git").write_text("gitdir: /elsewhere/.git/worktrees/old-branch\n")
    else:
        (other / ".git").mkdir()
    bad_dir = other / "skills" / "bad"
    bad_dir.mkdir(parents=True)
    (bad_dir / "SKILL.md").write_text("no frontmatter, path /home/someone/x\n")
    hooks = other / "scripts" / "hooks"
    hooks.mkdir(parents=True)
    (hooks / "h.sh").write_text("#!/bin/bash\ncat ~/.claude/settings.json\n")

    result = subprocess.run(
        [sys.executable, str(SCRIPT), str(tmp_path)],
        capture_output=True,
        text=True,
        timeout=SUBPROCESS_TIMEOUT_SECONDS,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert "1 skill(s)" in result.stdout
