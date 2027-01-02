# Git Workflow

Hook setup, the pre-commit review gate, and force pushes. Commit message format and local verification live in `commit-conventions.md`; `domain-references.md` names the files that cover issues and PR descriptions.

## Pre-commit Hook Validation

Before your first commit in a repo during a session, check for a hook config. Repos may use either runner — check `prek.toml` first, since `pre-commit` cannot read prek's native TOML format:

1. **Detect config and runner** — `Read(<repo-root>/prek.toml)`. If present, runner is `prek` — stop here. Otherwise `Read(<repo-root>/.pre-commit-config.yaml)` (also check `.yml`); if present, runner is `pre-commit`, unless the top of the file is a comment stating it's managed by prek instead (prek can also read this YAML format; a repo that hasn't migrated to prek's native TOML yet may still run prek against it — rare, but the comment is an explicit, unambiguous signal when it occurs). If neither file exists, skip.
2. **Check if the runner is installed** — `prek --version` or `pre-commit --version` as appropriate. If missing, prompt user to install (`mise use prek` covers prek).
3. **Determine hook types** — scan config for `default_install_hook_types:`, `stages:`, `default_stages:` (YAML), or `stages = [...]` per-hook (prek's TOML).
4. **Check if hooks are installed** — first check `git config --get core.hooksPath`; if unset, use `git rev-parse --git-common-dir` + `/hooks`. Test for each hook type file.
5. **Install missing hooks** — `prek install -t <type>` or `pre-commit install -t <type>` for each missing type.

**Worktree note:** When `core.hooksPath` is not set, all worktrees share `.git/hooks/` via `git-common-dir`.

## Code Review Before Commit

The trio costs minutes and attention; a bug or a wrong comment that lands costs more, so running it is the default, not something saved for changes that look risky. Run `code-reviewer`, `integration-reviewer`, and `wtf-reviewer` in parallel on the final diff before committing new or changed logic, config that alters runtime behavior, or instruction files (skills, rules, agent prompts, CLAUDE.md). Instruction files steer agent behavior, so they are never docs-only. `/mine-review` routes them to the instruction reviewers automatically, including when they're mixed with code. This holds in unattended runs too: a later PR review sees the diff, but not the session's context behind it. Logic or behavior-changing config that goes live without a commit, such as a Home Assistant automation edited through its API, gets the same review before you call it done. Give the reviewers the before and after, since there's no diff. Flipping a single setting the user asked for doesn't need it.

Skip review only when it couldn't plausibly catch anything the tests and type checker wouldn't. For example: prose-only docs, a comment or whitespace tweak, a small deletion already covered by passing tests, one more parameterized test case, or a rename the type checker verifies. The user can also tell you to skip it. Small size alone doesn't qualify: reviewers earn their keep on small diffs mostly by catching inaccurate comments and docstrings, so a change that adds a comment claiming an invariant is worth the run. Neither does a one-line logic fix; ask what a reviewer would see that the tests don't. When it's borderline, run it: if you have to argue that a change qualifies, it doesn't. Making that call is yours, so don't ask the user whether to review.

### Code Reviewer Loop

Reviewers report everything, because a reviewer told to be conservative misses real bugs too. The filtering happens in step 1. Loop until no CRITICAL/HIGH issues remain after filtering:
1. Filter the findings. Set aside work that deserves its own PR, a risk with no concrete trigger you can name, or a risk the project lists under `accepted-risks` (see `${CLAUDE_CONFIG_DIR:-~/.claude}/references/common/project-context.md`). A small, real problem in or next to what you're changing doesn't deserve its own PR, even when nobody asked for it: fix it now, because leaving it costs another PR, build and review. A problem in the code's shape, such as a rule living apart from the code it protects or one value with two owners, isn't a risk waiting on a trigger: it costs something on every read, so judge it by whether it's worth fixing now. Never set aside a security finding or a bug the change itself introduced. Each set-aside finding gets one line in your report with its severity and the reason.
2. Auto-fix unambiguous issues; defer to user for judgment calls. On an instruction file, fix a finding by sharpening the goal before adding a condition or case (see `references/common/instruction-quality.md`, Fixing a Miss)
3. Re-run `code-reviewer`, unless every fix since the last run falls under the skip criteria above
4. Stop when no CRITICAL/HIGH remain after filtering

Then run `integration-reviewer` and `wtf-reviewer` in parallel on the final diff.

## Code Review vs Challenge

Code review and challenge are **orthogonal quality gates** with different scopes. One does not substitute for the other.

- **Code review** catches: correctness, style, obvious bugs, regressions
- **WTF review** catches: readability traps, confusing naming, code that works but will puzzle the next reader
- **Challenge** catches: design coherence, fragility, anti-patterns, cross-cutting concerns, missing edge cases

A green code review does not mean challenge is unnecessary. A green test suite is necessary but not sufficient — tests verify expected behavior, not unexpected behavior.

Challenge exists to catch what a design reasoned out in one session misses: decisions that don't fit together, assumptions that break under change, features peers skip, edge cases nobody named. Tests and review don't look for these. The risk builds up wherever a session reasons out a design, and `mine-sketch` is where that design gets written down as a ledger for critics to test. Once a ledger exists, the critics run on it at sketch time and again on the built change, without asking. Offering to skip them to save friction is the failure to avoid. Outside a sketch, don't start one on your own initiative: a design you reasoned out that needs critics belongs in a ledger, so route it to sketch (`sketch-before-building.md`). A user asking for critics, or a skill that calls `/mine-challenge`, is not that case.

The inline path in `sketch-before-building.md` has no challenge on purpose. Its decisions are independent and cheap to reverse, so a misjudged interaction between them costs a quick fix later, not a rewrite. In a personal-tool repo that holds for data and module reshapes too, since the user is the only consumer; that is why the rule keeps them inline there.

## Force Pushes

Whether to force-push is the user's call or the running skill's; this covers how. Use `git push --force-with-lease --force-if-includes`, never `--force` or a bare `--force-with-lease`. A bare lease only checks that the remote still matches your local `origin/<branch>`. Any fetch since your rebase (an editor's autofetch, a hook, a `git fetch` of your own) updates that ref to include commits you haven't integrated, so the lease passes and the push overwrites them. `--force-if-includes` also requires the remote tip to appear in your branch's reflog, so the push fails if you never integrated it. If it's rejected, read the new remote commits and integrate them. Don't drop the flag to get the push through.

## Before Calling a Failure Pre-existing

"It also fails on the last commit" doesn't show that a failure is old. An earlier commit on this branch, possibly yours, may have caused it. So before you tell the user that something was already broken, pre-existing or unrelated, run it on the default branch: `git log origin/<default>..HEAD` shows what the branch has changed, and a temporary worktree of `origin/<default>` runs the test without touching the working tree. Details and traps: `${CLAUDE_CONFIG_DIR:-~/.claude}/references/common/pre-existing-verification.md`. If you haven't checked there, say so.

## Changelog Timing

Changelog entries wait for the PR, or for the final push in a repo that takes direct pushes, when the whole diff is known. `mine-create-pr` writes them for a PR.
