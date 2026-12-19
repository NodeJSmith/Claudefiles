#!/usr/bin/env bash
# shellcheck disable=SC2034  # STALE_BASE_STATUS/WARNING are outputs read by the sourcing hook
# Shared stale-base check for git-session-info.sh and stale-base-push-check.sh.
# Cursorfiles carries a byte-identical copy (scripts/hooks/lib/stale-base.sh);
# edit here and port it there.
#
# stale_base_check <repo-dir> sets two output variables and prints nothing:
#   STALE_BASE_STATUS   short status for a status line, e.g. "1 ahead, 44 behind origin/main"
#   STALE_BASE_WARNING  imperative warning text, empty when the branch is current
#
# It fetches the default branch (and the branch's upstream, when it has one)
# first, so the counts reflect origin now rather than the last fetch. A
# comparison against stale remote-tracking refs reports "up to date" in a clone
# that hasn't fetched in weeks, which is how an agent ends up working 44
# commits behind without being told. Each network call is capped at
# STALE_BASE_FETCH_TIMEOUT seconds when `timeout` exists, and git never prompts.
# When the default-branch fetch fails, the counts come from the last fetch and
# both outputs say so.
#
# The fetches never move origin/* refs. A `git push --force-with-lease` with no
# explicit value leases against origin/<branch>; if this check advanced that
# ref just before the push, the lease would accept remote commits the clone
# never saw and the push would overwrite them.
#
# The default branch always comes from git-default-branch (origin/HEAD), never
# from an override: Orion repos differ (Prefect-2 uses develop, the tf-* repos
# use main), and a wrong fixed default compares against a branch that doesn't
# exist, which silently drops the behind count.

STALE_BASE_FETCH_TIMEOUT="${STALE_BASE_FETCH_TIMEOUT:-4}"
STALE_BASE_STATUS=""
STALE_BASE_WARNING=""

# Run a network-touching command with the fetch cap and no prompts.
stale_base_net() {
  if command -v timeout > /dev/null 2>&1; then
    GIT_TERMINAL_PROMPT=0 timeout "$STALE_BASE_FETCH_TIMEOUT" "$@"
  else
    GIT_TERMINAL_PROMPT=0 "$@"
  fi
}

# Fetch <branch> from origin into a temporary ref and print its sha. --refmap=
# stops git from also updating origin/<branch> (see the header for why), and
# --no-tags keeps the fetch from writing anything else. The ref name carries
# the PID so hooks running at once in one clone don't delete each other's.
stale_base_fetch_sha() {
  local dir="$1" branch="$2" tmp="refs/stale-base/$$/$2" sha
  stale_base_net git -C "$dir" fetch --quiet --no-tags --refmap= origin "+refs/heads/$branch:$tmp" > /dev/null 2>&1 ||
    return 1
  sha=$(git -C "$dir" rev-parse --verify --quiet "$tmp")
  git -C "$dir" update-ref -d "$tmp" > /dev/null 2>&1
  [ -n "$sha" ] && echo "$sha"
}

# "1 commit" / "44 commits"
stale_base_commits() {
  if [ "$1" -eq 1 ]; then echo "1 commit"; else echo "$1 commits"; fi
}

stale_base_check() {
  local dir="${1:-.}"
  STALE_BASE_STATUS=""
  STALE_BASE_WARNING=""

  git -C "$dir" rev-parse --git-dir > /dev/null 2>&1 || return 0
  git -C "$dir" remote get-url origin > /dev/null 2>&1 || return 0

  # Local origin/HEAD first; only a clone without it pays for a network lookup.
  # git-default-branch has no -C, hence the subshell cd.
  local default
  default=$(cd "$dir" && git-default-branch --no-network 2> /dev/null) ||
    default=$(cd "$dir" && stale_base_net git-default-branch 2> /dev/null)
  [ -n "$default" ] || return 0

  local branch upstream_ref upstream_branch=""
  branch=$(git -C "$dir" branch --show-current 2> /dev/null)
  upstream_ref=$(git -C "$dir" rev-parse --abbrev-ref --symbolic-full-name '@{u}' 2> /dev/null) || upstream_ref=""
  # Only origin upstreams are fetched; another remote's is compared as last fetched.
  case "$upstream_ref" in origin/*) upstream_branch="${upstream_ref#origin/}" ;; esac

  # Separate fetches: a branch whose remote copy was deleted makes a combined
  # fetch fail outright, which would leave the default-branch counts stale too.
  # `base` names the branch in messages; `base_rev` is what gets compared: the
  # fresh fetch, else the last-fetched remote-tracking ref.
  local base="origin/$default" base_rev stale_note=""
  base_rev=$(stale_base_fetch_sha "$dir" "$default") || {
    base_rev="$base"
    stale_note=" (couldn't reach origin; counts are from the last fetch)"
  }
  local upstream_rev="$upstream_ref"
  if [ -n "$upstream_branch" ] && [ "$upstream_branch" != "$default" ]; then
    upstream_rev=$(stale_base_fetch_sha "$dir" "$upstream_branch") || upstream_rev="$upstream_ref"
  fi

  if ! git -C "$dir" rev-parse --verify --quiet "$base_rev" > /dev/null; then
    STALE_BASE_STATUS="couldn't compare with $base"
    return 0
  fi

  local ahead behind
  ahead=$(git -C "$dir" rev-list --count "$base_rev..HEAD" 2> /dev/null) || ahead=0
  behind=$(git -C "$dir" rev-list --count "HEAD..$base_rev" 2> /dev/null) || behind=0

  local counts=()
  [ "$ahead" -gt 0 ] && counts+=("$ahead ahead")
  [ "$behind" -gt 0 ] && counts+=("$behind behind")
  if [ "${#counts[@]}" -eq 0 ]; then
    STALE_BASE_STATUS="up to date with $base$stale_note"
  else
    local joined
    joined=$(printf '%s, ' "${counts[@]}")
    STALE_BASE_STATUS="${joined%, } $base$stale_note"
  fi

  local who="Branch ${branch:-(detached HEAD)}"
  local msgs=()
  if [ "$behind" -gt 0 ]; then
    if [ "$branch" = "$default" ]; then
      msgs+=("This checkout of $default is $(stale_base_commits "$behind") behind $base. Run \`git pull --ff-only\` before doing anything else.")
    else
      msgs+=("$who is $(stale_base_commits "$behind") behind $base. Bring it up to date (\`git fetch origin && git rebase $base\`, or merge $base) before building on it, and branch new work from $base, not from a local $default that may be stale.")
    fi
  fi

  # A branch tracking origin/<default> was already covered above.
  if [ -n "$upstream_ref" ] && [ "$upstream_ref" != "$base" ]; then
    local up_behind
    up_behind=$(git -C "$dir" rev-list --count "HEAD..$upstream_rev" 2> /dev/null) || up_behind=0
    [ "$up_behind" -gt 0 ] &&
      msgs+=("$who is $(stale_base_commits "$up_behind") behind its own remote branch $upstream_ref. Pull or rebase onto it; a force push here would delete those remote commits.")
  fi

  [ "${#msgs[@]}" -gt 0 ] || return 0
  STALE_BASE_WARNING="⚠ STALE BRANCH: ${msgs[*]} Planning, applying or deploying from a stale branch undoes everything merged since (a Terraform plan from it destroys resources others added). If you can't update it, stop and tell the user.$stale_note"
}
