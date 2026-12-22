---
audience: personal tool
developers: solo
data-sensitivity: internal
peers: obra/superpowers, SuperClaude-Org/SuperClaude_Framework, mattpocock/skills, Q00/ouroboros, citypaul/.dotfiles
---

# CLAUDE.md

A personal Claude Code configuration repository — skills, commands, agents, rules, and hooks that symlink into `$CLAUDE_CONFIG_DIR` (defaults to `~/.claude/`).

## Installation

Requires [uv](https://docs.astral.sh/uv/getting-started/installation/).

```bash
uv run install.py
```

Symlinks skills, agents, hooks, rules, commands, and bin scripts into `$CLAUDE_CONFIG_DIR` (default: `~/.claude/`), installs the required packages, and removes symlinks to anything retired from the repo. It never prompts and is safe to re-run.

Use `--uninstall` to remove everything.

## Running Tests

Repo-level tests (`tests/`) use the dev dependency group in the root `pyproject.toml`: `uv run --group dev pytest`, or `mise run test:root` (which also strips the `GIT_*` env vars). Package suites run via `mise run 'test:*'`. The `/teams-copy` mod's suite is `mise run plugin-test:teams-copy` (needs `claude` on PATH, so it runs at pre-push but not in CI).

## Naming Conventions

- `mine-*` — personal skills and commands

## Bash Tool State

Command substitution (`$(...)`), backticks, and pipes work normally in the Bash tool — use them freely within a single call. The one limit: shell state (env vars, variables, `cd`) does **not** persist across separate Bash tool calls, since each call is a fresh shell. When you need a value in a later command, either inline the substitution in one call (`git diff "$(git-branch-base)"...HEAD`) or write it to a file.

## Path References to the Claude Config Directory

Never hardcode `~/.claude` (or `$HOME/.claude`) anywhere — always resolve through `$CLAUDE_CONFIG_DIR`, which can point elsewhere. This applies to every place that location shows up, not just doc references:

- **In SKILL.md/agent Markdown**, when referencing installed skill, agent, or persona files: `${CLAUDE_CONFIG_DIR:-~/.claude}/skills/mine-challenge/findings-protocol.md` — never `~/.claude/skills/mine-challenge/findings-protocol.md`.
- **In a SKILL.md pointing at a file in its own directory**: `${CLAUDE_SKILL_DIR}/<file>`. Claude Code replaces it with the real path before the model reads the skill. The fallback form above leaves the model to work out the path for Read, and the `config-dir-context.py` hook only tells it the directory. `lint-agent-files` flags a SKILL.md that refers to its own directory through the fallback form. The substitution happens only when the skill is invoked, so keep the fallback form in a skill's supporting files and in any SKILL.md another skill reads with Read (`mine-commit-push`, `mine-create-pr`, `mine-prior-art`).
- **In shell scripts** (`scripts/hooks/`, `bin/`) that resolve or check their own path into the config dir: use `${CLAUDE_CONFIG_DIR:-$HOME/.claude}` — `$HOME`, not `~`, since tilde expansion isn't reliable inside quoted contexts. Match against the *resolved* value, not a literal `.claude/projects` substring.
- **In a hook that pattern-matches a Bash command's *text*** (a different case from the one above — the hook isn't resolving its own path, it's recognizing that a command a user typed touches the config dir, e.g. detecting `grep -r ~/.claude/projects`): match the resolved path as above, and also match the literal env-var name `CLAUDE_CONFIG_DIR`, since the typed command may reference it unexpanded (`"$CLAUDE_CONFIG_DIR/projects"`) rather than a literal path.

`bin/lint-agent-files` catches the common shape of the first case (a bare `~/.claude`/`$HOME/.claude` outside the `${CLAUDE_CONFIG_DIR:-...}` fallback) as a pre-commit lint; see its docstring for what it doesn't catch.

## Temp File Convention

Skills and agents that write temp files create a per-run directory with `mktemp -d <scratchpad>/<skill-name>-XXXXXX` and use fixed filenames inside it (e.g., `<dir>/message.md`). `<scratchpad>` is the harness's scratchpad directory (see `rules/common/command-output.md`).

**Do NOT use `$CLAUDE_SESSION_ID`** — it doesn't propagate to subagents or Bash tool calls.

## Settings

Edit `settings.json` in this repo — **never** write directly to `$CLAUDE_CONFIG_DIR/settings.json`. Run `claude-merge-settings` to merge three layers:

1. `~/Claudefiles/settings.json`
2. `~/Dotfiles/config/claude/settings.json`
3. `$CLAUDE_CONFIG_DIR/settings.machine.json`

## Hook State File Paths

Hook scripts under `scripts/hooks/` that persist state keyed on "this project" (defer/suppress files, escalating-deferral timestamps, etc.) must key on the repo's **stable, main-clone identity** — not on whatever path the session happened to reach it through. A worktree's own path (e.g. `.claude/worktrees/<branch>`) is deleted once the worktree's task is done; a state file keyed on it is written once and never read again.

The naive approach — compare `git rev-parse --show-toplevel`'s output against a `pwd -P`'d directory, then string-strip a prefix — is fragile: the two can disagree textually on the same physical directory (symlinks, mount aliasing, or any other canonicalization mismatch between an uncanonicalized git output and a canonicalized shell path), and the failure mode is silent — it falls through to the worktree-local path instead of erroring.

**Correct pattern** (see `project-meta-prompt.sh` and `project-docs-check.sh`):
- Resolve the stable root via `git rev-parse --git-common-dir`, then `dirname` + `cd` + `pwd -P` on the result — this always resolves to the main clone's root, worktree or not.
- If the state key needs to preserve an offset below the repo root (e.g. a monorepo subproject), get that offset from `git rev-parse --show-prefix` run at the subproject directory — **not** by string-stripping one path against another. `--show-prefix` is git's own authoritative answer to "where am I relative to the toplevel," so it can't disagree with itself.
- Guard the fallback: if the stable-root computation fails or returns empty, fall back explicitly rather than silently using a partially-computed value.

## Making Changes

- **This repo has no changelog.** Don't create a root `CHANGELOG.md` or add changelog entries for repo-level changes, including in `mine-create-pr`'s changelog step; git history and PR descriptions record what changed.

- After adding directories under `agents/`, `skills/`, `commands/`, or `scripts/hooks/` — re-run `uv run install.py`
- **Always update `REFERENCE.md`** when adding, removing, or renaming skills, commands, agents, or bin/ scripts — it holds the full component tables
- **Always update `ONBOARDING.md`** when adding a capability a new adopter should know about (significant new skill, workflow change)
- **Always put trigger phrases for new skills** in the skill's `description` frontmatter
- **When bundling a third-party plugin:** add its marketplace to `extraKnownMarketplaces` and enable it in `enabledPlugins` in `settings.json`, then document it in the Plugins table in `REFERENCE.md` and the relevant path in `ONBOARDING.md`
- **Mods this repo ships** live under `claude-plugins/<name>/` and are listed in `.claude-plugin/marketplace.json`, so the repo is a local-folder marketplace read in place. `install.py` adds that marketplace and installs them (see `ensure_teams_copy_plugin`); they are not wired through `settings.json`. Document each in the Plugins table in `REFERENCE.md`
- CLI tools referenced in skills/commands/agents must exist in `bin/`, be a standard system tool, or be a well-known dev tool. No private tools outside this repo.

## CodeRabbit Reviews

CodeRabbit doesn't review PRs here on its own (`.coderabbit.yaml`): its rate limit is shared with every other repo. After opening a PR, comment `@coderabbitai review` on it when the change is worth a second reviewer:

- a hook that can block a tool call or a session (`scripts/hooks/`)
- `install.py` or the settings merge, which change every machine's setup
- redaction, secrets or permission handling
- a diff over about 200 lines of non-test code

Skip it for skill, rule and agent wording, docs, test-only changes, and a small fix with a test that pins it. A request reviews the current push only, so ask again after pushing fixes if they need a second look.
