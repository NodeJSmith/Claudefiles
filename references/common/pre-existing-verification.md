# "Pre-existing" Means Verified Against the Default Branch

Before saying a failure or issue is "pre-existing", "baseline", "already broken" or "predates this change", check it against the repo's actual default branch. The state before your last edit, a run's starting commit, or an earlier commit on this branch doesn't count: the failure can come from an earlier commit on the same branch, including yours, and calling it pre-existing waves off a regression you introduced. Check again each time you're about to make the claim. A "baseline" that only means a captured measurement isn't this claim.

An unchanged test or source file can still fail because of a change elsewhere on the branch. To show that a test already failed, run it on the default branch (see Running Tests on the Default Branch, below).

**Never change the working tree or index to check.** No `git stash`, `git reset`, `git checkout <default-branch>` or branch switch: a stash made to peek at main can lose uncommitted work. These only read:

```bash
git fetch origin "$(git-default-branch)"               # not git-branch-base, which can return a parent feature branch
git diff "origin/$(git-default-branch)" -- <path>    # empty = same as the default branch, if <path> is tracked
git show "origin/$(git-default-branch)":<path>       # the file there; <path> is from the repo root
```

Where these mislead:

- If the fetch fails, the ref may be stale. Say you checked against the last-fetched default branch. With no `origin`, `git-default-branch` fails too: find the local default branch with `git branch` and compare against that.
- `git diff` prints nothing for an untracked file. It's new, not unchanged.

If you haven't checked, say what you did verify, such as "not touched by my uncommitted edit".

## Running Tests on the Default Branch

The steps above only compare content. To run tests there when the main clone (first entry in `git worktree list`) isn't clean and on the up-to-date default branch, create a temporary worktree (`git worktree add`) or say the tests weren't run.
