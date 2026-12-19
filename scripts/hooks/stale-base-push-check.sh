#!/usr/bin/env bash
# PreToolUse hook (matcher: Bash): before a `git push`, ask origin and warn the
# agent when the branch is behind the default branch or behind its own remote
# branch. git-session-info.sh checks once at session start; this catches a
# branch that went stale mid-session, or one cut from a stale local default.
#
# Warns only (additionalContext); the push goes through. In an active repo
# most feature branches trail the default by a few commits, so blocking would
# fire constantly and push the agent into rebasing on its own. A `git push`
# inside quoted text (a commit message, an echo) also triggers the check; that
# costs one `git ls-remote` and a stray warning, so it isn't worth parsing
# shell quoting.
#
# Cursorfiles carries a port that differs only in Cursor's payload and output.
#
# No set -euo pipefail — guard clauses that each exit 0; must never block.

command -v jq > /dev/null 2>&1 || exit 0

input="$(cat || true)"
cmd="$(printf '%s' "$input" | jq -r '.tool_input.command // empty' 2> /dev/null)" || exit 0

# `git push`, `git -C dir push`, `git -c k=v push`; not `git stash push`. An
# option argument may be "double quoted" or 'single quoted' (a path with spaces);
# keep this in step with path_re below, which reads the -C path itself.
opt_arg_re='("[^"]*"|'"'"'[^'"'"']*'"'"'|[^[:space:]]+)'
push_re='(^|[;&|([:space:]])git([[:space:]]+-[Cc][[:space:]]+'"$opt_arg_re"')*[[:space:]]+push([[:space:]]|$)'
[[ $cmd =~ $push_re ]] || exit 0

hook_dir="$(cd "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib/stale-base.sh
source "$hook_dir/lib/stale-base.sh" 2> /dev/null || exit 0

# The repo the push runs in: `git -C <dir>`, else a leading `cd <dir> &&` (or
# `;`), else the payload's cwd. A path is "double quoted", 'single quoted', or
# bare; exactly one of those capture groups matches. A relative path is
# relative to the command's cwd (the payload's), not this hook's.
path_re='"([^"]+)"|'"'"'([^'"'"']+)'"'"'|([^[:space:];&|]+)'
cwd="$(printf '%s' "$input" | jq -r '.cwd // empty' 2> /dev/null)"
[ -n "$cwd" ] || cwd="$PWD"
dir=""
if [[ $cmd =~ git[[:space:]]+-C[[:space:]]+($path_re) ]] ||
  [[ $cmd =~ ^[[:space:]]*cd[[:space:]]+($path_re)[[:space:]]*(\&\&|\;) ]]; then
  dir="${BASH_REMATCH[2]}${BASH_REMATCH[3]}${BASH_REMATCH[4]}"
fi
dir="${dir/#\~/$HOME}"
case "$dir" in
  "") dir="$cwd" ;;
  /*) ;;
  *) dir="$cwd/$dir" ;;
esac
[ -d "$dir" ] || exit 0

stale_base_check "$dir"
[ -n "$STALE_BASE_WARNING" ] || exit 0

jq -cn --arg msg "Before this push: $STALE_BASE_WARNING" \
  '{"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": $msg}}'
exit 0
