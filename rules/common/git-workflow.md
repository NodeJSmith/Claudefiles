# Git Workflow

Hook setup, the pre-commit review gate, force pushes, issue creation, and PR content. Commit message format and local verification live in `commit-conventions.md`.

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
1. Filter the findings. Set aside work that deserves its own PR, a risk with no concrete trigger you can name, or a risk the project lists under `accepted-risks` (see `project-context.md`). A small, real problem in or next to what you're changing doesn't deserve its own PR, even when nobody asked for it: fix it now, because leaving it costs another PR, build and review. A problem in the code's shape, such as a rule living apart from the code it protects or one value with two owners, isn't a risk waiting on a trigger: it costs something on every read, so judge it by whether it's worth fixing now. Never set aside a security finding or a bug the change itself introduced. Each set-aside finding gets one line in your report with its severity and the reason.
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

## Issue Creation Conventions

When creating issues, match the conventions already in use in the repo:

1. **Check the repo's milestones, labels, and usage patterns** before creating issues. Check once per session or when switching repos; no need to re-check for each issue in a batch.
2. **Assign a milestone** if >50% of recent issues have milestones — pick the milestone that fits the work's scope or timeline.
3. **Apply labels** if >50% of recent issues have labels — use existing labels consistent with the repo's patterns. Don't invent new labels without asking.
4. **Pass the body as a file, never as a shell argument.** Write the body to a temp file and hand that file to the tracker's `--body-file`/`--description-file` flag, or its stdin equivalent. Issue bodies are multi-line Markdown; interpolating one into a shell argument mangles quotes, backticks, and other metacharacters. This holds on every tracker — the flag's name changes, the requirement doesn't.
5. **Record dependencies as the tracker's own links, not only as text.** When an issue can't start until another lands, in this repo or any other, create the tracker's native dependency link once both exist. On GitHub that's `gh issue edit <issue> --add-blocked-by <number or URL>` (a URL for another repo). Boards and tools that list ready work read only the links, so a dependency written only in the body, such as an `After:` line, is invisible to them. Prose in the body is fine for people, as long as the link is also there.

When in doubt about which milestone or labels to use, ask the user.

## Worktree Baseline Testing

To compare against the default branch, follow the read-only steps in `pre-existing-verification.md`. Those steps only compare content. To run tests there when the main clone (first entry in `git worktree list`) isn't clean and on the up-to-date default branch, create a temporary worktree (`git worktree add`) or say the tests weren't run.

## Changelog Timing

Do not add changelog entries during feature work. They belong at PR creation, or just before the push in a repo that takes direct pushes, when the full diff is known and the entry can describe the shipped change coherently. `mine-create-pr` handles the PR case automatically.

Adding entries mid-feature produces noisy, granular, often-wrong entries that accumulate across multiple commits and don't reflect what actually shipped.

## PR Description Content

A PR description is read by someone with zero session context: a reviewer today, a teammate in a year, the author themselves after forgetting the details. It records the shipped state and its durable rationale, not the development process that produced it.

**Answer exactly two questions:** what changed (enough to understand the diff's intent without reading it) and why (the problem being solved, the reasoning for the chosen approach, tradeoffs or shortcomings that still hold). Nothing else earns a place in the body's prose — this doesn't cover structural or mechanical conventions a platform or workflow requires (e.g. a closing-issue keyword), which aren't prose and aren't governed by this line.

**Order sections most-impactful first**, except any fixed small-change buckets a workflow's template defines (e.g. a "Notable Changes" section pinned to the top for visibility, or "Housekeeping" pinned to the bottom) — those are exempt from strict impact ordering by design.

**Never narrate the path that got there.** No "tried X, ended up doing Y because Z," no blow-by-blow of abandoned approaches, no account of what happened mid-session. This holds even when it's true and even when it felt like the interesting part while doing the work. If an abandoned approach's rejection is itself durably useful (it would stop someone from re-trying it, say), state that as a fact about the shipped design, not as a narrated attempt: "X isn't used here because it breaks Y," not "we first tried X but it broke Y so we switched to Z."

**Keep bullets to load-bearing decisions.** Don't itemize every file touched or every mechanical change (renames, formatting, obvious refactors) that's incidental to a larger change — group by topic and skip what's self-explanatory from the diff. A PR body is a summary a reviewer can act on, not an inventory. Exception: a mechanical change that's the whole PR, not a side effect of something bigger (a standalone dependency bump, typo fix, or rename), still needs a terse one-line mention — applied literally, the skip above would leave the body empty. A workflow's dedicated small-change bucket (e.g. "Housekeeping," mentioned above) is a natural home for it.

**Terse is not the same as vague.** A description that omits the actual reasoning ("Fix bug," "various improvements," "Phase 1") is the mirror-image failure — cut the narration, never the rationale itself.

This governs PR body prose specifically. `commit-conventions.md` covers commit messages; `writing-discipline.md` covers general prose discipline that this section specializes for PR bodies. `mine-create-pr` applies this rule in its Draft PR Body step (`skills/mine-create-pr/SKILL.md`).
