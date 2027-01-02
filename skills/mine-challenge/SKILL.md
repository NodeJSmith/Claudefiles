---
name: mine-challenge
description: "Use when the user says: \"challenge this\", \"poke holes in this\", \"what's wrong with this approach\", \"ask the critics\", \"see what the critics say\", or \"run it by the critics\". Adversarial review with triage-driven critic selection, parallel critics (1–3 on first run; max 2 on re-challenges). Assumes the target is wrong, finds out why, and argues for a better approach."
user-invocable: true
---

# Challenge

Adversarial review of any artifact — code, specs, designs, briefs, skill files. Assumes the target is wrong and sets out to prove it. A Haiku triage pass selects 1–3 critics best suited to the target; critics run in parallel and findings are synthesized, classified, and executed inline.

## Arguments

$ARGUMENTS — optional scope:
- File/path: `/mine-challenge src/services/user_service.py`
- Module/concept: `/mine-challenge "the auth module"`
- Empty: brief recon to find the most suspect design areas, then confirm scope

**Optional arguments** (extracted from the beginning of $ARGUMENTS only — stop at first non-flag token):
- `--focus="<area>"` — steer critics; also forces any specialist whose filename slug prefix-matches (≥6 chars, case-insensitive, single word only)
- `--target-type=<type>` — override heuristic classification. Values: `code`, `frontend-code`, `spec`, `design-doc`, `brief`, `skill-file`, `agent-file`, `rule`, `docs`, `research`, `other`
- `--mode=passthrough` — present summary only; skip inline resolution (mine-brainstorm, mine-research)
- `--no-specialists` — triage selects from generic personas only
- `--critics=N` — pin the critic count to exactly N, clamped to the number of eligible personas (8 total: 3 generic, 5 specialist — fewer if `--no-specialists` is also set). Overrides triage's default 1–3 range and the re-challenge cap of 2. When `--focus` forces a specialist, that specialist occupies one of the N slots rather than adding to them.
- `--re-challenge` — mark this run as a re-challenge. Replaces the file-based detection.

## How to Analyze

Do NOT run tests, execute builds, or write throwaway scripts.

DO use Read, Grep, Glob, `git log`/`git diff`. Use WebSearch to cite canonical patterns or failure modes.

## Finding Taxonomy

Every finding gets: **severity** (CRITICAL / HIGH / MEDIUM / TENSION), **type** (Structural / Approach-now / Approach-later / Fragility / Gap), **design-level** (Yes / No), **likelihood** (routine / plausible / rare), **classification** (Auto-apply / User-directed).

See `${CLAUDE_SKILL_DIR}/findings-protocol.md` for classification criteria, visibility/disposition fields, and the inline resolution flow.

## Phase 1: Triage

### Parse arguments and create tmpdir

Extract flags from $ARGUMENTS. Run `mktemp -d <scratchpad>/mine-challenge-XXXXXX` — note the directory (e.g., `<scratchpad>/mine-challenge-a8Kx3Q`). All intermediate files live here.

### Read target and classify type

Determine the input shape and read the target:
- **File path**: read the file(s) fully
- **List file** (`.txt`/`.list`): read as newline-separated paths; skip blank/comment lines; record missing files to `<tmpdir>/validation-warnings.md`
- **Inline content** (multi-sentence markdown): treat as target text directly

Classify target type — use `--target-type` if provided, otherwise:

| Target type | Detected by |
|-------------|-------------|
| `code` | `.py`, `.go`, `.rs`, `.java`, `.ts`, `.js` (backend); mixed/repo-wide scope |
| `frontend-code` | `.tsx`, `.jsx`, `.vue`, `.svelte`, `.astro`; UI framework imports; dirs named `components/`, `pages/`, `hooks/` |
| `spec` | Standalone requirement docs |
| `design-doc` | `design.md`; architecture/API contract content |
| `brief` | `brief.md`; grill/brainstorm output |
| `skill-file` | `SKILL.md`; phases/persona definitions |
| `agent-file` | Files in `agents/`; `.md` with agent frontmatter |
| `docs` | `README.md`; `.md` in `docs/` directories |
| `research` | `research.md`; investigation output |
| `rule` | Files in `rules/`; convention/guideline definitions |
| `other` | Nothing matches |

**`design-doc` terminal-status caveat:** if the target's `**Status:**` is `built`, `archived`, or `abandoned` (the terminal set in `${CLAUDE_CONFIG_DIR:-~/.claude}/skills/mine-sketch/design-template.md`), note it here for Phase 2 — the dispatch bullet list there tells critics not to flag drift from current code as a finding.

### Re-challenge detection

Check for a prior challenge run before dispatching triage:
1. If `--re-challenge` flag was provided → re-challenge.
2. Fallback: if conversation context shows a prior challenge against this target → re-challenge.

Note re-challenge status in context for Phase 2 critic selection.

### Dispatch Haiku triage subagent

**Dispatch a single triage subagent** (`subagent_type: light-worker`). Pass:
- Full target content (or file paths to read)
- Target type classification
- Re-challenge flag (`yes` / `no`)
- `--focus` value if provided
- `--no-specialists` flag if provided
- `--critics=N` value if provided
- The persona catalog (name + one-line description from each frontmatter):

**Generics:**
- `senior-engineer.md` — Skeptical Senior Engineer: runtime risks, edge cases, security, operational blindness
- `systems-architect.md` — Systems Architect: abstraction violations, change amplification, data model problems
- `adversarial-reviewer.md` — Adversarial Reviewer: wrong solution entirely, UX failures, "should this exist?"

**Specialists:**
- `contract-caller.md` — Contract & Caller Critic: output schema fragility, breaking change surface, implicit contracts
- `data-integrity.md` — Data Integrity Critic: transaction safety, partial writes, cache/source-of-truth divergence
- `operational-resilience.md` — Operational Resilience Critic: resource exhaustion, upstream failures, recovery behavior
- `structural-minimalist.md` — Structural Minimalist Critic: speculative layers, single-consumer abstractions, bolted-on requirements, designs that could be half the size
- `workflow-ux.md` — Workflow & UX Critic: phase transitions, unhelpful defaults, unnecessary friction

**Triage subagent instructions:** Return a JSON block with:
- `critics`: array of persona filenames — 1–3 by default, or exactly N (clamped per the `--critics=N` rule below) when that flag is set (e.g., `["senior-engineer.md", "contract-caller.md"]`)
- `rationale`: object mapping each filename to a one-sentence reason for selection
- `target_summary`: one sentence describing what the target does

**Triage rules:**
- If `--no-specialists`: select only from generics
- If `--focus` is a single word ≥6 chars that prefix-matches a specialist slug: always include that specialist
- If `--critics=N` is provided: select exactly N critics, clamped to the number of eligible personas (values above the catalog select every eligible persona instead; values below 1 are ignored). `--critics=N` overrides the re-challenge cap of 2.
- If re-challenge (`yes`): select max 2 critics total
- Otherwise: select 1–3 critics; include at least one generic unless the target is highly specialized
- If triage returns zero critics: fall back to `senior-engineer.md`

Write triage JSON to `<tmpdir>/triage.md`. Parse the result in the orchestrator context.

### If empty $ARGUMENTS

Quick recon: directory structure, recently modified files (`git log -n 10 --diff-filter=M --name-only --format=`), largest files. Then:

```
AskUserQuestion:
  question: "I've scanned the codebase. These areas look most suspect. Which should I critique?"
  header: "Focus area"
  multiSelect: false
  options:
    - label: "<area 1>"
      description: "<why it looks suspect>"
    - label: "<area 2>"
      description: "<why it looks suspect>"
    - label: "Let me specify"
      description: "I'll tell you exactly what to look at"
```

## Phase 2: Critique

### Read selected persona files

For each persona filename from triage, resolve to the full path by searching `${CLAUDE_SKILL_DIR}/personas/generic/` then `personas/specialist/`. Verify each file has `name` and `type` in frontmatter and a non-empty body. Record validation issues to `<tmpdir>/validation-warnings.md` and exclude invalid files.

If the generic persona directory is missing or empty, stop with: "Cannot launch critics — persona files not found at `${CLAUDE_SKILL_DIR}/personas/generic/`. Run `uv run install.py`."

### Dispatch critics in parallel

**Issue ALL critic Agent tool calls in a single response message.** Each uses `subagent_type: standard-worker`, NOT `run_in_background`. Each critic receives:
- Target content (file paths to read, or inline text)
- Target type and `target_summary` from triage
- Full persona content (Persona, Characteristic question, Focus bullets)
- Triage rationale for why this critic was selected
- Focus instruction if `--focus` was provided: "The user is specifically concerned about: <focus>. Weight your analysis toward this concern."
- If re-challenge: "This is a re-challenge after fixes were applied. Focus on: (1) whether the fixes were thorough, (2) whether fixes introduced new problems, (3) issues missed in the first round."
- Project context if available: check the project's CLAUDE.md for frontmatter with `audience`, `developers`, and `data-sensitivity` fields. If present, include: "Project context: audience is <audience>, <developers> developer(s), data sensitivity is <data-sensitivity>. Calibrate severity to this context — report a finding that would only matter for a different audience or scale at MEDIUM, starting its Why it matters with `Audience assumption: <the audience or scale it assumes>.`, rather than omitting it." If the frontmatter has `accepted-risks`, read `${CLAUDE_CONFIG_DIR:-~/.claude}/references/common/project-context.md` for how findings about those risks are weighed, and pass the list on with that weighting. If absent, do not fabricate context — omit this line.
- If target type is `design-doc` and the doc has a `## Posture` section: "The ledger's Posture section records stances the user ratified before drafting. Treat them as accepted constraints. A case a stance deliberately leaves unhandled is not a finding. If you think a stance is wrong for this change, raise that once, against the stance, not once per consequence. At `milestone` altitude the ledger deliberately names concepts rather than files: cite file:line in your report, but don't propose adding file references or code steps to the ledger."
- If target type is `design-doc` and the doc's `**Status:**` is `built`, `archived`, or `abandoned`: "This design.md is frozen (Status: <status>) — it documents a past decision, not a live spec to keep synced with the code. Critique the decision as written, but do not flag drift from current code as a finding — that belongs in the doc's own `## Addendum` section, not this critique."
- Output path: `<tmpdir>/<persona-slug>-report.md`
- Critic rules:
  1. **Cite evidence for every claim** — `file:line` for codebase claims; canonical URL for external patterns
  2. **Name the problem directly** — no hedging
  3. **Propose a fix**: a one-sentence fix, or options when you see a real choice. Synthesis decides whether it is applied or asked, against what the target is meant to do
  4. **Tag each finding**: severity (CRITICAL/HIGH/MEDIUM/TENSION), type, design-level
  5. **Structure each finding**: `**Why it matters**`, `**When it bites**`, `**Evidence**`, `**Design challenge**`. `When it bites` names the concrete trigger and how often it happens for this project in normal use ("every restart", "only if the link flaps mid-resync"); for a problem in the code's shape, it names who pays for it now ("every change to the cache rule"). Synthesis uses it to decide whether a fix is worth its code, so don't inflate it
  6. **Include a Pushback section**: findings you anticipate other critics raising that you'd disagree with
  7. **Read beyond provided files**: use Read, Grep, Glob; include **Files examined** at top of report
  8. **Ask what each side actually knows**: wherever the target coordinates state across components (client and server, cache and source, cursor and log, retry and remote effect), check whether any component infers another's state from partial evidence instead of being told it. Inferred state is a finding even when the inference usually holds — say what it guesses from and when the guess goes wrong

After all critics complete, verify each output file exists and has ≥500 bytes. Record undersized/missing files to `<tmpdir>/validation-warnings.md`.

## Phase 3: Synthesize + Classify

Synthesis is the only step that sees every critic's report side by side, so it is where cross-critic judgment happens — spotting that several findings converge on one mechanism, and asking whether that mechanism is needed at all. **Dispatch synthesis as a separate subagent** (`subagent_type: deep-worker`) for fresh context.

The synthesis subagent receives:
- All critic report paths (`<tmpdir>/<slug>-report.md` for each critic)
- Triage rationale and `target_summary`
- Target type
- The target (file paths, or the inline text) and its intent sources: the ledger with its Posture when the target is one or `--focus` names one, the `--focus` text, and the project's CLAUDE.md path. Whether a fix is a clear fix or a decision is judged against what the target is meant to do, which the critic reports alone don't say.
- Output path: `<tmpdir>/challenge-results.md`
- Contents of `<tmpdir>/validation-warnings.md` if it exists
- The instruction: "Read `${CLAUDE_SKILL_DIR}/synthesis-procedure.md` and follow it exactly."

Pass the procedure by path, not by restating it — a summary of the procedure can silently drop or soften steps.

**PRIMARY OBJECTIVE** (include as opening paragraph): You MUST write a findings file to `<output path>` using the Write tool before you finish. If you do nothing else, write that file.

**After synthesis subagent completes:** Verify the findings file exists at the output path. If missing (subagent returned text instead of writing), extract findings from the returned text: if it starts with `# Challenge Findings` write as-is (verify `**Likely-invalid:**` line is present; inject `**Likely-invalid:** 0` after the title if missing); if it contains `## Finding` headings inject the header block (including `**Likely-invalid:** 0`) then write; otherwise stop with "Error: synthesis subagent did not produce findings in a writable format — re-run `/mine-challenge`."

**Findings refresh.** When the inline resolution flow calls for a refresh (a convergence finding was re-evaluated and pending findings remain), dispatch a fresh synthesis subagent (`deep-worker`) with the findings file path, the target and its intent sources, the rework summary the flow describes, and the instruction: "Read `${CLAUDE_SKILL_DIR}/synthesis-procedure.md` and follow its Refresh section." It rewrites the findings file in place.

## Phase 4: Execute

Read the findings file. Announce: "Specialists selected: [names from triage]" and note re-challenge if applicable. For each critic excluded by validation, announce the exclusion before findings.

**If `--mode=passthrough`**: present a one-paragraph summary (count by severity, likely-invalid count, top takeaway). Return. Do not execute anything.

**If standalone mode** (direct user invocation, mine-grill, mine-sketch via challenge-gate.md, or any caller not passing --mode=passthrough):

Read and follow the Inline Resolution Flow in `${CLAUDE_SKILL_DIR}/findings-protocol.md` exactly. After all findings are processed, report each of the shape line's categories with its outcome, leaving out any that are zero: convergence findings resolved (and findings superseded), clear fixes applied (and left out), decisions answered (and skipped), rare cases accepted as known limitations (and fixed), and findings flagged as likely invalid. List critic report paths and findings file path.

## Principles

1. **Evidence or silence** — every claim must cite a specific file and line
2. **Direct** — name the problem, explain the consequence, move on
3. **The better way** — every finding must name a pattern, approach, or structural alternative
4. **Impact over consensus** — severity reflects consequence, not vote count
5. **Ask only real decisions** — ask when the user's answer could change what the target does; everything else is a clear fix the user sees before it lands (`findings-protocol.md`, Finding Classification, which also lists what is always asked)

## Known Callers

Passthrough callers (pass `--mode=passthrough`):
- `skills/mine-research/SKILL.md`
- `skills/mine-brainstorm/SKILL.md`

Standalone callers (full inline resolution flow):
- `skills/mine-grill/SKILL.md`

Gate caller (via challenge-gate.md):
- `skills/mine-sketch/SKILL.md` (Phase 4 — sketch-time challenge with --critics=2; Build Mode Step 3 — ship-time challenge against the ledger)

To find all callers: `grep -r 'CHALLENGE-CALLER' ${CLAUDE_CONFIG_DIR:-~/.claude}/skills/ --include='*.md' -l`
