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
# It asks origin for the current tips with `git ls-remote`, so the answer
# reflects origin now rather than the last fetch. A comparison against stale
# remote-tracking refs reports "up to date" in a clone that hasn't fetched in
# weeks, which is how an agent ends up working 44 commits behind without being
# told. The network call is capped at STALE_BASE_NET_TIMEOUT seconds when
# `timeout` exists, and git never prompts. When origin can't be reached, the
# comparison uses the last-fetched origin/* refs and both outputs say so.
#
# It never writes to the repo: no fetch, so origin/* refs, FETCH_HEAD, tags and
# the object store stay as they were. The push hook runs just before the
# agent's own git command, and any write there changes what that command does
# (a moved origin/<branch> defeats a bare --force-with-lease; a rewritten
# FETCH_HEAD changes what `git merge FETCH_HEAD` merges). The cost: when origin
# has commits this clone doesn't hold, it knows the branch is behind but not
# by how many, and says so.
#
# The default branch always comes from git-default-branch (origin/HEAD), never
# from an override: Orion repos differ (Prefect-2 uses develop, the tf-* repos
# use main), and a wrong fixed default compares against a branch that doesn't
# exist, which silently drops the behind count.

STALE_BASE_NET_TIMEOUT="${STALE_BASE_NET_TIMEOUT:-4}"
STALE_BASE_STATUS=""
STALE_BASE_WARNING=""

# Run a network-touching command with the cap and no prompts.
stale_base_net() {
  if command -v timeout > /dev/null 2>&1; then
    GIT_TERMINAL_PROMPT=0 timeout "$STALE_BASE_NET_TIMEOUT" "$@"
  else
    GIT_TERMINAL_PROMPT=0 "$@"
  fi
}

# Local object lookups. GIT_NO_LAZY_FETCH stops a partial clone from
# downloading a missing commit, which would be a write and an uncapped network
# call.
stale_base_local_git() {
  GIT_NO_LAZY_FETCH=1 git "$@"
}

# stale_base_behind <dir> <sha> prints how far HEAD is behind <sha>: a count,
# or "?" when <sha> isn't in this clone. A tip we don't hold can't be in HEAD's
# history (full clones only; see the shallow check in stale_base_check), so
# HEAD is behind it (or has diverged); only the count is unknown.
stale_base_behind() {
  if stale_base_local_git -C "$1" cat-file -e "$2^{commit}" 2> /dev/null; then
    stale_base_local_git -C "$1" rev-list --count "HEAD..$2" 2> /dev/null || echo 0
  else
    echo "?"
  fi
}

# "3 commits behind origin/main", or for "?" "behind origin/main by commits this
# clone hasn't fetched"
stale_base_behind_text() {
  case "$1" in
    "?") echo "behind $2 by commits this clone hasn't fetched" ;;
    1) echo "1 commit behind $2" ;;
    *) echo "$1 commits behind $2" ;;
  esac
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

  # A shallow clone is missing the history below its boundary, so neither
  # "missing tip means behind" nor rev-list counts hold; say so and stop.
  if [ "$(git -C "$dir" rev-parse --is-shallow-repository 2> /dev/null)" = true ]; then
    STALE_BASE_STATUS="can't compare with origin/$default in a shallow clone"
    return 0
  fi

  local branch upstream_ref upstream_branch=""
  branch=$(git -C "$dir" branch --show-current 2> /dev/null)
  upstream_ref=$(git -C "$dir" rev-parse --abbrev-ref --symbolic-full-name '@{u}' 2> /dev/null) || upstream_ref=""
  # Only origin upstreams are looked up; another remote's is compared as last fetched.
  case "$upstream_ref" in origin/*) upstream_branch="${upstream_ref#origin/}" ;; esac

  # One read-only round trip for both tips.
  local heads=("refs/heads/$default") listing reachable=1 stale_note=""
  [ -n "$upstream_branch" ] && [ "$upstream_branch" != "$default" ] && heads+=("refs/heads/$upstream_branch")
  listing=$(stale_base_net git -C "$dir" ls-remote origin "${heads[@]}" 2> /dev/null) || {
    reachable=0
    stale_note=" (couldn't reach origin; compared with the last fetch)"
  }

  local base="origin/$default" base_sha=""
  if [ "$reachable" -eq 1 ]; then
    base_sha=$(awk -v r="refs/heads/$default" '$2 == r { print $1 }' <<< "$listing")
  else
    base_sha=$(git -C "$dir" rev-parse --verify --quiet "$base")
  fi
  # No default tip (say origin renamed it and the cached origin/HEAD is stale)
  # leaves behind at 0; the upstream check below still runs.
  local behind=0 ahead=""
  if [ -n "$base_sha" ]; then
    behind=$(stale_base_behind "$dir" "$base_sha")
    [ "$behind" != "?" ] &&
      ahead=$(stale_base_local_git -C "$dir" rev-list --count "$base_sha..HEAD" 2> /dev/null)
  fi

  if [ -z "$base_sha" ]; then
    STALE_BASE_STATUS="couldn't compare with $base$stale_note"
  elif [ "$behind" = "?" ]; then
    STALE_BASE_STATUS="$(stale_base_behind_text "?" "$base")$stale_note"
  else
    local counts=()
    [ "${ahead:-0}" -gt 0 ] && counts+=("$ahead ahead")
    [ "$behind" -gt 0 ] && counts+=("$behind behind")
    if [ "${#counts[@]}" -eq 0 ]; then
      STALE_BASE_STATUS="up to date with $base$stale_note"
    else
      local joined
      joined=$(printf '%s, ' "${counts[@]}")
      STALE_BASE_STATUS="${joined%, } $base$stale_note"
    fi
  fi

  local who="Branch ${branch:-(detached HEAD)}"
  local msgs=()
  if [ "$behind" != 0 ]; then
    if [ "$branch" = "$default" ]; then
      msgs+=("This checkout of $default is $(stale_base_behind_text "$behind" "$base"). Run \`git pull --ff-only\` before doing anything else.")
    else
      msgs+=("$who is $(stale_base_behind_text "$behind" "$base"). Bring it up to date (\`git fetch origin && git rebase $base\`, or merge $base) before building on it, and branch new work from $base, not from a local $default that may be stale.")
    fi
  fi

  # A branch tracking origin/<default> was already covered above. An origin
  # upstream missing from the listing was deleted remotely: nothing to be behind.
  if [ -n "$upstream_ref" ] && [ "$upstream_ref" != "$base" ]; then
    local up_sha=""
    if [ -n "$upstream_branch" ] && [ "$reachable" -eq 1 ]; then
      up_sha=$(awk -v r="refs/heads/$upstream_branch" '$2 == r { print $1 }' <<< "$listing")
    else
      up_sha=$(git -C "$dir" rev-parse --verify --quiet "$upstream_ref")
    fi
    if [ -n "$up_sha" ]; then
      local up_behind
      up_behind=$(stale_base_behind "$dir" "$up_sha")
      [ "$up_behind" != 0 ] &&
        msgs+=("$who is $(stale_base_behind_text "$up_behind" "its own remote branch $upstream_ref"). Pull or rebase onto it; a force push here would delete those remote commits.")
    fi
  fi

  [ "${#msgs[@]}" -gt 0 ] || return 0
  STALE_BASE_WARNING="⚠ STALE BRANCH: ${msgs[*]} Planning, applying or deploying from a stale branch undoes everything merged since (a Terraform plan from it destroys resources others added). If you can't update it, stop and tell the user.$stale_note"
}
