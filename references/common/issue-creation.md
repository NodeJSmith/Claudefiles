# Issue Creation Conventions

When creating issues, match the conventions already in use in the repo:

1. **Check the repo's milestones, labels, and usage patterns** before creating issues. Check once per session or when switching repos; no need to re-check for each issue in a batch.
2. **Assign a milestone** if >50% of recent issues have milestones — pick the milestone that fits the work's scope or timeline.
3. **Apply labels** if >50% of recent issues have labels — use existing labels consistent with the repo's patterns. Don't invent new labels without asking.
4. **Pass the body as a file, never as a shell argument.** Write the body to a temp file and hand that file to the tracker's `--body-file`/`--description-file` flag, or its stdin equivalent. Issue bodies are multi-line Markdown; interpolating one into a shell argument mangles quotes, backticks, and other metacharacters. This holds on every tracker — the flag's name changes, the requirement doesn't.
5. **Record dependencies as the tracker's own links, not only as text.** When an issue can't start until another lands, in this repo or any other, create the tracker's native dependency link once both exist. On GitHub that's `gh issue edit <issue> --add-blocked-by <number or URL>` (a URL for another repo). Boards and tools that list ready work read only the links, so a dependency written only in the body, such as an `After:` line, is invisible to them. Prose in the body is fine for people, as long as the link is also there.

When in doubt about which milestone or labels to use, ask the user.
