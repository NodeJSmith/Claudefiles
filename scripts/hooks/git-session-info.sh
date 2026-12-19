#!/usr/bin/env bash
# SessionStart hook: display git repository context (worktree, branch,
# ahead/behind against origin's current default branch, read without
# fetching), plus an imperative warning when the branch is behind
# (lib/stale-base.sh).
# No set -euo pipefail — failure should not block session start.

git rev-parse --git-dir > /dev/null 2>&1 || exit 0

parts=()

# Linked worktrees have a .git file (gitdir pointer), not a directory
toplevel=$(git rev-parse --show-toplevel 2> /dev/null) || exit 0
if [ -f "$toplevel/.git" ]; then
  parts+=("worktree: $(basename "$toplevel")")
fi

branch=$(git branch --show-current 2> /dev/null) || branch=""
[ -z "$branch" ] && branch="(detached)"
parts+=("branch: $branch")

hook_dir="$(cd "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib/stale-base.sh
source "$hook_dir/lib/stale-base.sh" 2> /dev/null && stale_base_check "$toplevel"
[ -n "${STALE_BASE_STATUS:-}" ] && parts+=("$STALE_BASE_STATUS")

printf '%s' "${parts[0]}"
for ((i = 1; i < ${#parts[@]}; i++)); do
  printf ' · %s' "${parts[$i]}"
done
printf '\n'
[ -n "${STALE_BASE_WARNING:-}" ] && printf '\n%s\n' "$STALE_BASE_WARNING"
exit 0
