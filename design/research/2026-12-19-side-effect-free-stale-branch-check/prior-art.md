---
topic: "Checking whether a branch is behind its remote without side effects on the user's repo"
date: 2026-12-19
status: Draft
---

# Prior Art: Side-effect-free stale-branch check

## The Problem

PR #742 adds two hooks that warn the agent when its branch is behind `origin/<default>` or behind its own upstream: one runs at session start, the other just before `git push`. To get fresh counts they run `git fetch`, which writes into the user's repo just before the user's own git command runs. Each write has turned into a bug that a review round caught:

1. A plain fetch moved `origin/<branch>`, which defeats a bare `git push --force-with-lease`, so the push can overwrite remote commits the clone never saw. Patched by fetching into `refs/stale-base/<pid>/<branch>` with `--refmap=`.
2. The fetch overwrites `FETCH_HEAD`, so a pending `git merge FETCH_HEAD && git push` merges the wrong thing.
3. The fetch auto-followed tags. Patched with `--no-tags`.

The question is whether comparable tools guard against these at all, and how much machinery they use.

## How We Do It Today

Before this brief (the Recommendation below shipped in PR #742): `scripts/hooks/lib/stale-base.sh` (`stale_base_check`) fetches the default branch, and the upstream when it's on origin, into a temporary private ref, reads the sha, deletes the ref, and counts with `rev-list` against it. If the fetch fails it falls back to the last-fetched `origin/*`. Both `git-session-info.sh` and `stale-base-push-check.sh` source it. The file is copied byte for byte into Cursorfiles.

## Patterns Found

### Pattern 1: Never fetch; compare local remote-tracking refs (staleness accepted)
- **Used by**: gitstatus, starship, `git status` itself (`Your branch is behind`), the nk hook's no-`--fetch` replay mode.
- **How it works**: `rev-list --left-right --count HEAD...@{u}` (or libgit2/gix equivalents). Freshness is whoever last ran `git fetch`.
- **Strengths**: zero writes, zero network, instant; no force-with-lease or FETCH_HEAD side effects.
- **Weaknesses**: stale by construction. For the user's case "behind" is only as fresh as the last fetch, so it can say "up to date" when it isn't.
- **Example**: https://github.com/starship/starship/blob/master/src/modules/git_status.rs
- **Read**: gitstatus: `src/` grep (no fetch call), README symbol table. starship: `src/modules/git_status.rs` l.560-600 doc comment and `ahead_behind`.

### Pattern 2: Plain `git fetch`, accept the side effects
- **Used by**: VS Code `git.autofetch` (periodic), git-town (`--prune --tags|--no-tags`), drama_llama pre-push, the Medium pre-push tutorial, the SO accepted-style answers.
- **How it works**: `git fetch [remote [ref]]`, then compare `origin/<branch>`.
- **Strengths**: exact counts, objects present locally for the follow-up merge.
- **Weaknesses**: moves `origin/*`, overwrites FETCH_HEAD, and (for a bare `--force-with-lease`) defeats the lease, as git's docs warn. VS Code gates it behind a user opt-in prompt for this reason. Sync tools (git-town) fetch because fetching is their job.
- **Example**: https://github.com/microsoft/vscode/blob/main/extensions/git/src/autofetch.ts
- **Read**: VS Code `autofetch.ts` l.95-135 and `git.ts` fetch() l.2569-2590. git-town `internal/git/commands.go` l.552-558. drama_llama `.githooks/pre-push` l.50-94.

### Pattern 3: Narrow fetch with partial mitigations (what the user did before)
- **Used by**: nk-git-guardrail-hook (`--no-tags --no-recurse-submodules`, explicit ref, then `cat-file -e`).
- **How it works**: fetch only the compared branch without tags, verify the object arrived.
- **Strengths**: small and quiet, with exact count.
- **Weaknesses**: still moves `origin/<branch>` via the default refmap and writes FETCH_HEAD. The project documents this as a known limit ("updates its local record of that branch, as a fetch always does"). It is the same whack-a-mole as in the brief.
- **Example**: https://github.com/NickkkLian/nk-git-guardrail-hook
- **Read**: `scripts/guardrail.py` `fetch_destination` l.253-263; README "Limits" and "Privacy".

### Pattern 4: Git's own prefetch, private namespace and no FETCH_HEAD
- **Used by**: `git maintenance run --task=prefetch` (built into git).
- **How it works**: `git fetch <remote> --prefetch --prune --no-tags --no-write-fetch-head --recurse-submodules=no`. `--prefetch` rewrites the refspec destination to `refs/prefetch/`, so `origin/*` doesn't move. Objects land in the object store. The docs state the reason: the remote-tracking refs "stay unmoved unless they initiate a fetch".
- **Strengths**: git-blessed; one command closes all three of the user's bugs (refs, FETCH_HEAD, tags). Real objects are fetched, so `rev-list --count HEAD..refs/prefetch/<remote>/<branch>` gives exact counts, and a later real fetch is cheaper.
- **Weaknesses**: still writes: new objects, `refs/prefetch/*`, and `--prune` removes stale `refs/prefetch/*` entries. Writes to the object store can trigger `gc.auto`. Needs a git version with `--prefetch` (2.30+, from my recollection; `[no source found]` for the exact version in what I read). It fetches all branches of the remote unless you give an explicit refspec. Not tested whether `--prefetch` combines with an explicit `+refs/heads/X:...` refspec; `filter_prefetch_refspec` in `builtin/fetch.c` l.464 rewrites configured refspecs, and I did not read it closely. Only git itself uses it; no third-party hook was found.
- **Example**: https://github.com/git/git/blob/master/builtin/gc.c (`fetch_remote`)
- **Read**: `builtin/gc.c` l.895-916; `Documentation/git-maintenance.adoc` prefetch section; `Documentation/fetch-options.adoc` `--prefetch`, `--no-write-fetch-head`.

### Pattern 5: `ls-remote` plus local ancestry check (zero writes, yes/no)
- **Used by**: quirq-ai look.mjs (a Claude Code mod); the SO accepted answer; citypaul install-claude.sh (reverse direction).
- **How it works**: `git ls-remote origin refs/heads/<b>` gives the sha. `git merge-base --is-ancestor <sha> HEAD` exit 0 means not behind (we have all their work). Non-zero means behind or diverged, or the object is unknown locally. `git cat-file -e <sha>^{commit}` tells "known and behind" (count available via `rev-list --count HEAD..<sha>`) from "unknown object" (count unavailable).
- **Strengths**: no ref, FETCH_HEAD, tag, or object-store writes; freshness is exact; one cheap network round trip.
- **Weaknesses**: no count when the remote commits aren't local. Needs auth and network for each call. Doesn't distinguish "behind" from "diverged (we have unpushed work too)" without the extra `rev-list` when the object is present. `ls-remote` for the default branch needs `symbolic-ref` resolution via `ls-remote --symref origin HEAD`.
- **Example**: https://github.com/quirq-ai/project-films/blob/main/claude-code-mods/lab/mods/look.mjs
- **Read**: look.mjs head and the full search-result copy (8 lines of logic); citypaul `install-claude.sh` l.316-330 (checks sha-on-remote, not behind).

### Pattern 6: Isolate the writes from the lease's reference (git docs' own mitigations)
- **Used by**: git documentation for `git push`.
- **How it works**: (a) a separate `origin-push` remote that background fetches don't touch; (b) explicit `--force-with-lease=<ref>:<expect>`, e.g. a `base` tag; (c) `--force-if-includes`, which checks that the remote-tracking tip is reachable from a reflog entry of the local branch. Docs: "ensures that any updates from the remote have been incorporated locally before allowing a forced update."
- **Strengths**: fixes the push side, which the hook doesn't own. `--force-if-includes` needs no change to the fetching code.
- **Weaknesses**: it's a property of the user's push command. A hook that only warns before the agent's push can't change what flags the user typed; the docs call (a) "entirely defeated" by `fetch --all`. Note (c) is a no-op when combined with `--force-with-lease=<ref>:<expect>`, and the docs say it only checks reflog-recorded updates (hooks that don't write to the reflog are fine).
- **Example**: https://github.com/git/git/blob/master/Documentation/git-push.adoc
- **Read**: `Documentation/git-push.adoc` l.280-370 (read in full for those lines).

## Anti-Patterns

- **Fetching and trusting the update as harmless** (drama_llama pre-push, Medium tutorial, nk hook): each of those hooks runs a plain `git fetch origin <branch>` before a push. git's own docs name this combination (background fetch + bare `--force-with-lease`) as defeating the lease.
- **Per-bug patching of fetch flags** (the nk hook's `--no-tags --no-recurse-submodules` while FETCH_HEAD and `origin/<b>` still move): the project's README states the remaining side effect as a limit, so even a careful peer ended up with the whack-a-mole the brief fears.

## Emerging Trends

- Agent-written hooks (drama_llama PR #81, nk guardrail, quirq look.mjs) are the only place "fetch before the user's command" shows up in AI-agent tooling; none of them name side effects except nk (in a README limit). The zero-write variant is rare (one example).
- git itself added `--no-write-fetch-head` and `--prefetch` for background tasks, so "fetch that doesn't disturb the user" is a supported feature, not a hack.

## Gaps

- oh-my-zsh / zsh-async auto-fetch plugins: no specific plugin found or read. Search of `ohmyzsh/ohmyzsh` for `git fetch` in `*.zsh` returned nothing, and GitHub's rate limit hit before further search.
- JetBrains: not looked up (no docs read).
- git-town: only the fetch commands were read, not its sync-check logic.
- Whether `git fetch --dry-run` downloads objects: docs say only "Show what would be done, without making any changes", so I could not confirm it as a count source. I did not run it against a real remote.
- `--prefetch` with an explicit refspec (for one branch only) and the minimum git version: not tested or sourced.
- git's `git status` "behind" message uses only local refs: stated from knowledge and agreed by the SO answers; I did not read `remote.c` for it.

## Relevance to Us

- No comparable tool does what the current code does. Prompt engines never fetch (gitstatus, starship). Sync tools and VS Code do a plain fetch and accept the side effects, with VS Code asking the user to opt in first. git itself, when it fetches in the background, uses `--prefetch --no-tags --no-write-fetch-head`. Our temp-ref-plus-`--refmap=` approach is a hand-rolled, partial copy of that prefetch design. It is one flag (`--no-write-fetch-head`) short today, and it still writes objects and refs.
- The closest peer, nk-git-guardrail-hook, hit the same whack-a-mole and stopped at documenting the remaining side effect as a limit.
- Our hooks only need to warn. The action the warning prescribes is to fetch and then rebase or merge, so the exact count is decoration, and what has to be right is "behind: yes or no". Pattern 5 gets that with zero writes. Probed locally on 2026-12-19: `ls-remote` plus `cat-file -e` changed nothing in refs, `FETCH_HEAD` or `.git/objects`. When the remote tip is a commit we don't have, we are behind (or diverged) by definition. When we do have it, `rev-list --count` still gives the exact count.
- Pattern 6 (`--force-if-includes`) is the push side's own fix, but the hook doesn't own the agent's push flags. It's worth considering separately as a rule ("use `--force-with-lease --force-if-includes`") whatever the hook does.

## Recommendation

Replace the fetch with **Pattern 5, zero writes**: `git ls-remote origin refs/heads/<default> refs/heads/<upstream>`, then for each sha `cat-file -e <sha>^{commit}`. A known sha gives an exact `rev-list --count HEAD..<sha>`. An unknown one means "behind origin/<x>, count unknown until you fetch". If `ls-remote` fails, fall back to the local `origin/*` comparison (Pattern 1) with the existing "couldn't reach origin" note. This removes the whole class of bugs rather than the next one: nothing in the repo changes, so there's no lease, `FETCH_HEAD`, tag, gc or ref-namespace interaction left to find. It also drops `stale_base_fetch_sha` and its temp-ref handling.

The cost is that a clone that hasn't fetched loses the exact count ("44 behind" becomes "behind, count unknown"). The warning's instruction doesn't change, since it already says to fetch and rebase first.

If an exact count turns out to matter, use git's own prefetch (Pattern 4, `--prefetch --no-tags --no-write-fetch-head`) rather than extending the hand-rolled refmap. Its interaction with an explicit single-branch refspec is untested.

Coverage is thin in places. zsh auto-fetch plugins and JetBrains weren't read, and the peer Claude frameworks have nothing comparable. The core claims (starship, gitstatus, VS Code, git's prefetch code and push docs, nk and the quirq hooks) were read in source.

## Sources

**Reference implementations**
- https://github.com/starship/starship/blob/master/src/modules/git_status.rs: local refs only, "without fetching"
- https://github.com/romkatv/gitstatus: no network calls; behind counts from local refs
- https://github.com/microsoft/vscode/blob/main/extensions/git/src/autofetch.ts: plain periodic fetch, opt-in
- https://github.com/git-town/git-town/blob/main/internal/git/commands.go: plain fetch (sync tool)
- https://github.com/git/git/blob/master/builtin/gc.c: maintenance prefetch flags
- https://github.com/NickkkLian/nk-git-guardrail-hook: Claude hook that narrows its fetch and documents the leftover side effect
- https://github.com/mdegans/drama_llama/pull/81: agent-written pre-push hook, plain fetch
- https://github.com/quirq-ai/project-films/blob/main/claude-code-mods/lab/mods/look.mjs: zero-write `ls-remote` plus `is-ancestor`
- https://github.com/citypaul/.dotfiles: `ls-remote` plus `is-ancestor` in an installer (reverse direction)
- https://github.com/obra/superpowers: fetch only in its own plugin clone (search results only, not opened)

**Documentation and standards**
- https://github.com/git/git/blob/master/Documentation/git-push.adoc: `--force-with-lease` and background-fetch warning, `--force-if-includes`
- https://github.com/git/git/blob/master/Documentation/fetch-options.adoc: `--no-write-fetch-head`, `--prefetch`
- https://github.com/git/git/blob/master/Documentation/git-maintenance.adoc: prefetch rationale

**Q&A**
- https://stackoverflow.com/questions/3994252/: `ls-remote` versus fetch for a "HEAD is up to date" hook (search highlights only, not opened)
