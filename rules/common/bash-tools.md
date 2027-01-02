# Bash Tool

## Scripting Opportunities

- **Same command written twice** — flag it, offer to wrap in a script (repo `bin/`, symlinked to `~/.local/bin/`)
- **Same tool called 3+ times in one block** — suggest batch mode
- **3+ pipe stages** — suggests a missing flag on the upstream tool

## Temp Files

Where a skill, agent or rule writes `<scratchpad>`, use the scratchpad directory your environment names, or `/tmp` if it names none. The session and all its subagents share it, so each run works in its own directory (`mktemp -d <scratchpad>/<name>-XXXXXX`), and when you dispatch subagents in parallel, give each one its own path in its prompt.

## Sudo

Local `sudo` cannot authenticate: there is no TTY for the password prompt. Give the user the exact command to run (`! sudo <cmd>` in the CLI runs it in-session), or for multi-step work write a script to the scratchpad that logs through `tee -a` to a file created with `install -m 600` and confirms (default-N) between destructive phases. Remote `ssh host 'sudo ...'` runs normally.
