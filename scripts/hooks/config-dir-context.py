#!/usr/bin/env python3
"""SessionStart / SubagentStart hook: tell the model where the config dir is.

Prompts point at shared files as `${CLAUDE_CONFIG_DIR:-~/.claude}/...`. Only a
shell expands that; the Read tool takes a literal path, so the model resolves
it itself and guesses `~/.claude`. On a machine whose config dir is elsewhere
that Read fails. This hook puts the resolved directory into the session's and
each subagent's context. Subagents need it most: they start without the memory
paths that usually reveal the real directory to the main session.

When CLAUDE_CONFIG_DIR is unset or points at ~/.claude, the fallback is
already right, so it prints nothing.
"""

import json
import os
import sys
from pathlib import Path


def main() -> None:
    config_dir = os.environ.get("CLAUDE_CONFIG_DIR", "").strip()
    if not config_dir:
        return
    resolved = Path(config_dir).expanduser().resolve()
    if resolved == (Path.home() / ".claude").resolve():
        return
    try:
        event = json.load(sys.stdin).get("hook_event_name", "SessionStart")
    except (json.JSONDecodeError, AttributeError):  # not JSON, or not an object
        event = "SessionStart"
    message = (
        f"Claude Code's config directory is `{resolved}` (CLAUDE_CONFIG_DIR), not `~/.claude`. "
        f"Wherever instructions say `${{CLAUDE_CONFIG_DIR:-~/.claude}}/...`, read the file under `{resolved}/`."
    )
    print(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": event,
                    "additionalContext": message,
                }
            }
        )
    )


if __name__ == "__main__":
    main()
