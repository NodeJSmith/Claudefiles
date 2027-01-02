# Domain References

**BLOCKING REQUIREMENT**: Before starting work that matches a row below, Read the reference file under `${CLAUDE_CONFIG_DIR:-~/.claude}/references/common/`. Do NOT proceed with domain work without loading the relevant guidance first.

| When working with... | Read |
|----------------------|------|
| Frontend components, CSS, UI | `frontend.md` |
| Backend services, async code, retries | `reliability.md`, `dependency-injection.md` |
| Prose: docs, skills, rules | `writing-quality.md` |
| A PR description | `pr-descriptions.md`, `writing-quality.md` |
| Creating an issue | `issue-creation.md` |
| Designing or reviewing, to judge how much rigor fits the project's audience and scale; editing the frontmatter of a project's CLAUDE.md | `project-context.md` |
| Testing how a prompt, rule or skill changes agent behavior | `eval-discipline.md` |
| Subagent orchestration, parallel executors | `agents.md` |
| Processing code review findings | `receiving-code-review.md` |
| Writing rules or skill files | `instruction-quality.md` |
| Asking the user to pick among options with a recommendation | `presenting-decisions.md` |
| API endpoints, auth handlers, user input | `security.md` |
| User-facing CLI tools: commands with flags, subcommands, help text, output design | `cli-ux.md` |
| Authoring `REVIEW.md` review-question files | `review-questions.md` |
