# Agent Orchestration

## Agent Routing

When the user's request matches a row below, launch the Agent tool with the corresponding `subagent_type`.

<!-- llm-checker and lazy-checker can be dispatched directly for targeted checks (rows below), but their primary path is through mine-clean-code. wtf-reviewer runs pre-commit unless the skip criteria in git-workflow.md apply, and is also dispatched by mine-review / mine-clean-code. nitpicker is dispatched only by mine-clean-code, for cleanup runs and explicit nitpick requests. -->
| User needs... | Use `subagent_type` |
|---|---|
| "plan this feature", implementation planning | `planner` |
| code review, after writing code | `code-reviewer` |
| "adversarial QA", "find bugs", thin test coverage | `qa-specialist` |
| "codebase research", "feasibility analysis" | `researcher` |
| "architecture docs", "onboarding overview" | `architect` |
| "check for duplication", "convention drift" | `integration-reviewer` |
| "LLM code smells", "training-bias patterns" | `llm-checker` |
| "deferred debt", "lazy code patterns" | `lazy-checker` |
| "enrich this issue", "missing acceptance criteria" | `issue-refiner` |
| "secure code review", "security audit", "check for vulnerabilities" | `code-reviewer` |
| "SLOs", "error budgets", "observability" | `engineering-sre` |
| "React/Vue/Angular", "frontend performance" | `engineering-frontend-developer` |
| "PySpark pipeline", "Delta Lake", "medallion architecture", "dbt models" | `engineering-data-engineer` |
| "FastAPI", "REST API", "backend service", "API endpoints" | `engineering-backend-developer` |
| "developer docs", "API reference", "tutorial" | `engineering-technical-writer` |
| "pre-ship gate", "visual verification before deploy" | `testing-reality-checker` |
| "scan for secrets", "check for credentials", "credential scan" | `secrets-auditor` |

## Immediate Agent Usage

No user prompt needed:
1. Complex feature requests — use **planner** agent
2. Code just written/modified — run **code-reviewer**, **integration-reviewer**, AND **wtf-reviewer** in parallel before committing, unless the skip criteria apply (see Code Review Before Commit in `rules/common/git-workflow.md`)

## Agent Patterns

### Parallel Execution

Multiple `Agent` tool calls in a **single message** = parallel execution. Only sequentialize when one agent's output feeds another's input.

### Subagent Types

A dispatch names an agent — nothing else. Don't dispatch the harness's built-in `general-purpose` or `Explore` types, and add no separate `model:` tier clause at the call site: every agent's model, effort, and tools are declared once, in that agent's own frontmatter (`agents/*.md`).

| Need | `subagent_type` |
|------|----------------|
| A role a named specialist already covers (review, research, planning, etc.) | That specialist (e.g., `code-reviewer`, `researcher`, `planner`) |
| A generic dispatch with no fixed methodology, low-complexity/high-volume | `light-worker` (haiku) |
| A generic dispatch with no fixed methodology, everything else | `standard-worker` (sonnet) |

Check the agent roster in `agents/` for a specialist whose role matches the work first. Only when none fits, pick the worker matching the tier the work needs — the caller supplies the full task methodology in its prompt either way. `tools:` grants broad access fleet-wide, so whether the work writes files, runs commands, or searches the web doesn't affect the choice.

### Choosing a Model and Effort

When writing or retuning an agent, set `model:` and `effort:` in its frontmatter:

- **Haiku** (`effort: high`): lightweight, frequently invoked workers. Use Sonnet instead when the agent reads images or screenshots, when filtering false positives from ambiguous output is its main job, or when it does the same interactive work as a Sonnet agent.
- **Sonnet** (`effort: medium`): main development work, orchestration, complex coding.
- **Opus** (`effort: high`): deep reasoning, architecture decisions, research.

A `do not downgrade` comment on a `model:` line protects that agent's tier. `lint-agent-models` checks that the field is present, not that its value fits the tier.

### Context & Output

- Subagents start with a **fresh context** — pass file paths or embed excerpts explicitly
- Small results (<2K tokens): return inline (default)
- Large/structured results: write to temp file via `mktemp -d <scratchpad>/<skill-name>-XXXXXX`

### Foreground vs Background

- **Foreground** (default): blocks until complete; parallel foreground agents run concurrently
- **Background** (`run_in_background: true`): cannot ask user questions or get new permissions; use for fire-and-forget tasks

### Parallel Executor Isolation (CRITICAL)

Reviewers and critics only read — they can safely share a working tree. **Executors that write files cannot.** When multiple executor subagents edit the same working directory simultaneously, their changes collide, pre-commit hooks destroy each other's work via stash/restore cycles, and git operations race on the shared index. This is a documented failure mode (pre-commit/pre-commit#176), not a theoretical risk.

**The rule:** When launching 2+ subagents that **write files** in parallel, each must use `isolation: "worktree"`:

```
Agent({
  prompt: "Implement issue #822...",
  isolation: "worktree",
})
```

Each agent gets its own git worktree — private HEAD, private index, private working directory. Changes from each agent land on separate branches. Conflicts defer to merge time, where standard git tooling handles them. Worktrees with no changes are automatically cleaned up; after a parallel run, audit with `git worktree list` and remove completed ones with `git worktree remove <path>`. For worktrees that have piled up across sessions, use `/mine-worktree-cleanup`. Git hooks are shared across worktrees via `git-common-dir` — hooks that write to shared paths outside the working tree (coverage databases, caches) are not isolated by this mechanism.

**After parallel execution**, merge each executor's branch into the orchestrator's branch. Review each branch before merging. Merge smallest-diff-first to minimize conflict surface. If an agent failed mid-task, remove its worktree with `git worktree remove <path>` then discard the branch with `git branch -D <branch>`, or salvage and complete manually.

**When isolation is NOT needed:**
- Read-only subagents (reviewers, critics, triagers, analyzers) — they don't write to the git working directory
- A single executor running alone — no contention
- Sequential executors (one finishes before the next starts)

**Before parallelizing executors**, check file domain overlap — scan affected files per issue (grep/glob for relevant symbols) rather than relying on file counts alone. If two tasks modify the same files, they'll conflict at merge time even with isolation — serialize them instead, or accept the merge cost. The decomposition questions in `decomposition-discipline.md` (especially Q2: independent workstreams and Q3: shared mutable state) apply here.

**Practical cap:** 3-5 parallel executor agents — the constraint is review burden, not throughput. Each parallel task adds one branch to review and one merge. Single-file trivial patches can go higher; large cross-cutting changes should stay at 2-3.
