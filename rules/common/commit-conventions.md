# Commit Conventions

Commit message format and local verification. Hook setup, the review gate, and PR workflow live in `git-workflow.md`.

## Git Command Style

Prefer `git -C <path>` over `cd <path> && git`.

## Local Verification Before Commit

**See also:** `verification.md` covers all completion claims, not just pre-commit.

Run tests + linter/type checker after code review passes. Fix failures before committing.

Find the test command and handle failures as described under Tests below. For the linter and type checker, use what CI runs, then task-runner scripts, then conventions (Python: `ruff check` + `pyright`; TypeScript: `tsc --noEmit` + `eslint`), and ask if unclear.

## Tests

- **Ship tests with the code.** In a repo with test infrastructure, a change to functional code includes its unit tests in the same commit, or in the failing-test commit just before it (`sequence-verifiable-units.md`). Exempt: generated code, type definitions, config, constants, `__init__.py`, docs, and migrations with no business logic.
- **Run them the way the project does.** Use the command in CLAUDE.md, then CI's, then task-runner scripts, then the README. Fall back to the framework's default (`pytest` or equivalent).
- **Fix failures, including pre-existing ones,** instead of skipping them. After three attempts, or right away if the cause is outside the repo (infrastructure, a service that's down), take it to the user.

## Commit Message Format

Follow [Conventional Commits](https://www.conventionalcommits.org/). Every commit message must use this format:

```
<type>[optional scope][!]: <description>
```

**Types**: `feat`, `fix`, `refactor`, `docs`, `test`, `chore`, `perf`, `ci`

**Breaking changes**: Append `!` after the type/scope to flag breaking changes: `feat!: remove legacy auth endpoint`, `fix(api)!: change response format`. Optionally include a `BREAKING CHANGE:` footer in the commit body with details.

**Rules**:
- Type is **mandatory** — never commit without a type prefix
- Description is lowercase, imperative mood, no trailing period, first line under 72 characters; optional body separated by a blank line
- Scope is optional: `feat(challenge): add orphan detection`

**House nuance**: `docs` covers rules, SKILL.md, and agent prompt changes — in this setup, instruction files are documentation, not `feat`/`refactor`.
