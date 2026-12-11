# Claudefiles

My personal [Claude Code](https://docs.anthropic.com/en/docs/claude-code) configuration — skills, commands, agents, rules, and hooks that make Claude Code better at planning, reviewing, and shipping code. Built up and refined over daily use. The core takes an idea to a merged PR: a ratified sketch ledger, a one-session build, then ship. Engineering specialists and extra planning agents are there when you need them.

Read [ONBOARDING.md](ONBOARDING.md) to understand what's here and decide what to try first.

## Install

Requires [uv](https://docs.astral.sh/uv/getting-started/installation/).

```bash
git clone https://github.com/NodeJSmith/Claudefiles.git ~/Claudefiles
cd ~/Claudefiles
uv run install.py
```

Everything installs, and re-running is safe. Use `--uninstall` to remove everything.

## Requirements

- [Claude Code](https://docs.anthropic.com/en/docs/claude-code) CLI
- [uv](https://docs.astral.sh/uv/getting-started/installation/) — used by the installer and for package management
- **Run Claude Code in auto mode or bypass permissions mode.** The skills dispatch many parallel subagents and shell commands; in the default permission mode you'll be prompted constantly. Switch with Shift+Tab, or start with `--permission-mode auto` / `--permission-mode bypassPermissions` (bypass only in an environment you trust).
- [pandoc](https://pandoc.org/installing.html), only for `/teams-copy` and `mdclip` (see below)
- The skills reference tools like `gh` (GitHub CLI), `git`, `pytest`, `ruff`, `pyright` — install what's relevant to your workflow

## `/teams-copy`

On WSL and macOS the installer also adds the `/teams-copy` command (a Claude Code mod in `claude-plugins/teams-copy/`). `/teams-copy` copies Claude's last response, or `/teams-copy N` the Nth-latest, to the clipboard as rich HTML, so headings, lists, tables and code paste formatted into Teams or Outlook. A response with code blocks, quotes or tables opens a picker to copy one section alone. It needs [pandoc](https://pandoc.org/installing.html) (`brew install pandoc` on macOS). Outside Claude, `mdclip` does the same for markdown on the clipboard, in a file, or on stdin (`mdclip --help`).

## Local Development

For contributing to this repo, install the shell linting tools and [`mise`](https://mise.jdx.dev/):

- [`shellcheck`](https://github.com/koalaman/shellcheck) — shell script static analysis
- [`shfmt`](https://github.com/mvdan/sh) — shell script formatter
- [`mise`](https://mise.jdx.dev/getting-started.html) — installs [`prek`](https://github.com/j178/prek), the git hook runner, and runs the per-package test tasks

Then install the hooks:

```bash
mise install
mise exec -- prek install -t pre-commit -t pre-push
```

Run everything manually with `prek run --all-files`, or just the test suites with `mise run 'test:*'`.

## License

MIT
