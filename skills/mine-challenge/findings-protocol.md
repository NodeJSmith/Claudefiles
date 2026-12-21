# Findings Protocol

Defines the findings file format used by challenge and other tools that
produce, consume, or reference findings.

## Findings File Format

The per-finding format below (sections, fields, status values) is the shared
contract. The file path, title, and header fields are producer-specific — e.g.,
challenge writes `<tmpdir>/challenge-results.md` with `# Challenge Findings`,
while mine-audit writes `<tmpdir>/audit-results.md` with `# Audit Findings`.

The canonical challenge header block:

```markdown
# Challenge Findings

**Target:** <file path or description>
**Critics:** <comma-separated critic names>
**Likely-invalid:** <count>
```

Each finding is a top-level section:

```markdown
## Finding N: <title>

**Severity:** CRITICAL | HIGH | MEDIUM | TENSION
**Type:** <type>
**Design-level:** Yes | No
**Likelihood:** routine | plausible | rare
**Classification:** Auto-apply | User-directed
**Raised-by:** <critic-name>
**visibility:** presented | likely-invalid  <!-- lowercase: runtime-written by synthesis, never changes -->
**disposition:** pending | applied | accepted | skipped | filed  <!-- lowercase: runtime-written by synthesis/resolution; omit this line entirely for likely-invalid findings, which are NULL -->
**Superseded-by:** Finding <M>  <!-- only on a finding a convergence's rework settled or made moot -->

**Why-it-matters:** <consequence if left unfixed>

**When-it-bites:** <the concrete trigger and how often it happens for this project; for a problem in the code's shape, who pays for it now>

**Evidence:** <file:line, section reference, quoted text, or URL>

**Design-challenge:** <what this reveals about the design's assumptions>

**Judgment:** <the intent source the fix was judged against; the alternatives considered; whether the fix tightens existing code or adds machinery; why it is applied or asked; anything found wrong in the finding itself, and how its options were corrected>

<!-- For Auto-apply findings: -->
**Better-approach:** <specific change to apply>

**Preview:** <the edit as before → after, every place it changes; this is the edit that gets applied>

<!-- For every finding; the walkthrough shows them only for User-directed ones: -->
**Deciding-factor:** <what the recommendation optimizes>

**Options:**
- **A** *(recommended)*: <first option>
- **B**: <second option>

**Criteria:**
| | A | B |
|---|---|---|
| <criterion> | <how A fares> | <how B fares> |

**Recommendation:** <which option and why>
**Pick-instead-if:** B: <condition under which B is the right call>
```

Finding IDs are sequential starting from 1. `## Finding N:` headings must
match 1:1 with findings — no gaps.

`**Likelihood:**` and `**When-it-bites:**` come from challenge synthesis
(`synthesis-procedure.md` step 3). Other producers may omit them; a finding
without `**Likelihood:**` is resolved as if it were not `rare`.

`**Judgment:**` (every finding) and `**Preview:**` (every Auto-apply finding)
are written by challenge's **classifying agent**, the one that applies Finding
Classification below with the target loaded: the synthesis subagent
(`synthesis-procedure.md` step 9). The judgment is
where the user and a later review check why a fix was applied or asked; the
preview is what the user approves in the clear-fix batch, so it shows the
actual edit, not a summary of it. Other producers may omit both. An Auto-apply
finding without `**Preview:**` has no edit to approve, so it is resolved as if it
were User-directed, everywhere the flow selects findings.

`**Deciding-factor:**`, `**Options:**`, `**Criteria:**`, and `**Pick-instead-if:**` follow
`${CLAUDE_CONFIG_DIR:-~/.claude}/references/common/presenting-decisions.md`.
They are presentation fields, like `**Evidence:**`: synthesis fills them in
before choosing the recommendation, and they are not written to the review log.

A `TENSION` finding's first two options are its two sides, and it may have a third
(`synthesis-procedure.md` step 6). Its recommendation can be either side or neither.
When the answer turns on a fact only the user has, the field reads
`**Recommendation:** No call: depends on <the fact>`, no option carries the
`*(recommended)*` marker, and `**Pick-instead-if:**` covers every option. A `rare`
finding is never `No call`, because the Rare Findings batch has to carry out a
recommendation.

## Convergence Findings

When one change to a mechanism would make several findings' local fixes
unnecessary, synthesis adds a convergence finding (`synthesis-procedure.md`
step 8 has the full test). It uses the standard
format with `**Raised-by:** Synthesis`, `**Type:** Structural`,
`**Design-level:** Yes`, `**Classification:** User-directed`, and one extra
field after `**Raised-by:**`:

```markdown
**Converges:** Findings 3, 5, 7
```

Convergence findings come first in the main list. They ask whether the
mechanism should be re-evaluated; they do not prescribe a replacement. The
classifying agent weighs re-evaluating against patching each member with the
target loaded, and its `**Judgment:**` says which way the target points and why.

## Severity Taxonomy

| Severity | Meaning |
|---|---|
| `CRITICAL` | Breaks a core requirement or contract; must be user-directed |
| `HIGH` | Significant gap or fragility |
| `MEDIUM` | Meaningful but not blocking |
| `TENSION` | Legitimate competing concerns, with no plain defect on either side |

## Type Taxonomy

`Structural` · `Approach-now` · `Approach-later` · `Fragility` · `Gap`

## Design-level Field

`Yes` — the finding targets the artifact itself (a missing requirement, an untestable AC, a structural inconsistency). Resolution should be applied to the target document.

`No` — the finding targets implementation concerns that should be addressed during build, not in the design artifact. Flag for implementers rather than editing the document.

When critics disagree, `Yes` wins — design-level issues are harder to fix later.

## Visibility and Disposition Fields

The synthesis subagent writes `visibility` once, before challenge returns; it
never changes after that. `disposition` starts NULL or `pending` at synthesis
and is updated by the inline resolution phase as findings are resolved.

**`visibility`** values — set once at synthesis, never changes:

| Value | Meaning |
|---|---|
| `presented` | In scope for resolution |
| `likely-invalid` | Flagged by synthesis as likely invalid |

**`disposition`** values — tracks resolution outcome; `pending` for findings
that enter the resolution flow, then transitions to one of the terminal
values below. NULL for `likely-invalid` findings, which never
enter the resolution flow:

| Value | Meaning |
|---|---|
| `pending` | In scope; awaits resolution |
| `applied` | Resolution executed (auto-apply ran, or user chose an option) |
| `accepted` | User accepted a `rare` finding as a known limitation and it was recorded (see Rare Findings below). Distinct from `skipped`: the limitation is written down, not left unaddressed. |
| `skipped` | User explicitly skipped during resolution |
| `filed` | User chose to create a tracked issue rather than fix in-place. The issue is the durable record; the finding needs no further in-session attention. Distinct from `skipped` — `skipped` means the user declined to act, `filed` means the user acted by creating an issue. |

## Finding Classification

Each finding is `Auto-apply` (a clear fix, applied once the user approves it in
the clear-fix batch) or `User-directed` (a decision, asked on its own). This
section is the test's one home; the procedures that classify cite it rather
than restate it.

The user wants clear fixes done and their attention spent only on choices that
change what the target does. So ask one question of each finding: would the
user want a say in this, or just want it fixed? Judge it against the target's
intent sources (the ledger and its Posture when there is one, the `--focus`
text, the project's CLAUDE.md frontmatter, and the target's own spec,
docstrings, and evident intent), not against the critic's framing: critics
argue for their findings.

A fix that makes the target do what it already says it should is a clear fix,
whatever its size. So is a defect with one credible fix. An option that does
less (rewords the docs to match the defect, pins it with a test, accepts it)
or the same fix at a different size is always available and doesn't by itself
make a decision. A decision is where the options lead to target behavior a
user could reasonably want either way, or where the answer turns on a fact
only the user has.

Lean toward a clear fix when unsure. The batch shows each edit before it lands,
so a wrong lean costs one rejected line, while a needless question costs a
decision the user almost always answers with the recommendation. Lean toward
asking only when unsure whether the fix changes what the target is meant to do.

`rare` findings weigh one more cost: a fix for a rare case is code every later
reader carries. A fix that only tightens existing code costs almost nothing to
carry, so judge it like any other. A fix that adds
machinery for a rare case is a decision, with accepting it as a known
limitation usually the better answer.

These findings are always asked, each because getting it wrong silently costs
more than a question:
- CRITICAL severity: a broken core requirement is the user's call.
- HIGH severity with `rare` likelihood: its consequence is large enough that
  the user should weigh the likelihood call themselves.
- A critic's Pushback against the fix, which means a reviewer already wanted it
  the other way.
- A fix that adds a guard, reset, or heuristic by which one component guesses
  at another's state: a fix like that can become the next root cause.
- A finding that disputes the intent source itself (the ledger, spec, or
  docstring is what it says is wrong), so "do what it says" has nothing to
  stand on.
- A finding whose premise or fix the classifying agent had to correct. The
  critic got it wrong once, so the user answers the corrected version rather
  than vetoing an edit whose correction they never saw.
- A convergence finding, in its own round: it asks whether to rethink the
  mechanism several findings share.

## Validity Assessment

After synthesizing findings, assess whether each finding holds up. Findings
are valid by default. To flag a finding as likely invalid, the synthesizer
must provide concrete evidence: what the finding claims, what the code
actually does, and why they conflict. If the evidence trail cannot be
articulated, the finding remains in the main findings list.

Likely-invalid findings are removed from the main `## Finding N:` sequence
and placed in a `## Likely Invalid` section at the end of the findings file.
They do not consume finding numbers — the main sequence renumbers to stay
contiguous.

### Likely Invalid section format

Each likely-invalid entry uses a `LI-N` identifier (sequential, separate from
the main finding numbers):

    ## Likely Invalid

    ### LI-1: <original finding title>
    **Original-severity:** <severity from the critic>
    **Raised-by:** <critic or reviewer name>
    **Claimed:** <what the finding asserts>
    **Actually:** <what the code actually does, with file:line references>
    **Why-invalid:** <the specific conflict — trace the code path, show the contradiction>

The three evidence fields (`Claimed`, `Actually`, `Why-invalid`) are
mandatory — if any are missing, the synthesizer has not met the evidence bar
and the finding must stay in the main list.

## Inline Resolution Flow

After synthesis completes and the findings file is written, challenge resolves
findings in this order: the shape line, the convergence round, a findings
refresh if a convergence was re-evaluated, the clear-fix batch, the decisions,
and the rare batch. Rework lands before anything else is resolved, so every
later answer is about the target as it now is.

**Design-doc targets.** When the target type is `design-doc` (see
`skills/mine-challenge/SKILL.md`'s target-type table), every edit below —
clear fixes and decisions alike — follows the Content Rules in
`${CLAUDE_CONFIG_DIR:-~/.claude}/skills/mine-sketch/design-template.md`. In
particular, don't restate a fact that already lives elsewhere in the doc —
cite its existing home instead. In a sketch ledger, a finding that adds or
changes a decision edits that decision's `### D<n>` block. When the user chose
the option (a User-directed answer), that choice is the ratification:
write the `**Ratified:**` sentence ("Chose X over Y, to achieve Q, accepting D.")
in the same edit, and add or update that option's Options entry and its column in the decision's criteria table, so the sketch doesn't ask again and the comb finds the table consistent. An applied clear fix leaves the decision's
`**Ratified:**` as it is: it makes the ledger say what the decision already
chose, and mine-sketch's ledger gate shows the whole ledger whenever a clear fix
was applied, which is where a misclassified edit gets caught.

**Show the finding before every question.** The findings file is never on the
user's screen, and a finding's title rarely says enough on its own. Before each
User-directed `AskUserQuestion` below, send this with `SendUserMessage`
(see `interaction.md`, item 5):

- The situation, from `**Why-it-matters:**` and `**When-it-bites:**`, in plain
  language a reader could follow a day later, with `**Evidence:**` where it helps.
  Spell out what any `D<n>` or finding number refers to.
- `**Judgment:**`: why it is asked, and anything the classifying agent found
  wrong in the finding itself (a false premise, a fix that doesn't work as
  written). The user is answering the finding as corrected, so the correction
  goes in front of them.
- `**Deciding-factor:**`, the `**Options:**` list, `**Recommendation:**`,
  `**Pick-instead-if:**`, and the `**Criteria:**` table, copied from the findings
  file as markdown in the order `presenting-decisions.md` shows them, which is
  not the order the findings file stores them in.

Synthesis wrote the table before it chose the recommendation, so it is the
reasoning behind it, not a justification written afterwards.
When a finding lacks these fields (an older findings file, or a producer that
doesn't write them), show what it has. Don't build a table at this point: one
written after the recommendation exists only argues for it. The recommendation
is taken as-is more often than any other answer here, so the user needs the
trade-offs in view to push back on it.

**A recommendation can change here.** The findings file is a starting point, and
this session may know more than synthesis did: an earlier answer, or a code check
made while presenting the finding. When that changes the answer, update the
affected table rows, then the recommendation, and say what changed. Synthesis
writes `unknown` for peers it had no source for. Before putting a finding to
the user, look up the `unknown` peer cells that could change its recommendation.

**Shape line.** Before the first question, send the run's shape with
`SendUserMessage`: how many convergence findings, clear fixes (Auto-apply),
decisions (the other User-directed findings, HIGH `rare` ones included), and
rare cases (the Rare Findings batch) there are, e.g. "1 convergence, 5 clear
fixes, 6 decisions, 2 rare cases". This is the user's first read of what the
run will ask of them, so it counts only what they will actually be asked.

**Convergence round.** Ask each convergence finding first, with the
decision prompt below and the question
`Convergence N/{convergences}: Finding K: <title> (<severity>)`. Its
`**Judgment:**` is the classifying agent's read of whether the target points to
re-evaluating or to patching each member. If the user picks
**A** (re-evaluate the mechanism), first check prior art when it applies, per
`${CLAUDE_CONFIG_DIR:-~/.claude}/skills/mine-prior-art/SKILL.md` (Invoking From
a Convergence Gate): invoke `/mine-prior-art` with the topic it describes, and
open the discussion with the brief's recommendation. Then work through the
re-evaluation with the user and apply what they settle on to the target.
Accepting the limitation and documenting it is a valid outcome. Then set `disposition: applied`
on the convergence finding and `disposition: skipped` on every finding in its
`**Converges:**` list without prompting, adding `**Superseded-by:** Finding <M>`
naming the convergence finding — the re-evaluation supersedes their
individual fixes. This includes CRITICAL converging findings: the user decided
them through the convergence prompt. A converging finding already resolved as
part of an earlier convergence finding keeps that resolution. After the flow,
recommend a re-challenge (`--re-challenge`) of the reworked target as a line in
the final report, not a prompt. If the user picks **B**, set
`disposition: applied`; the converging findings are resolved later by their own
classification. Skip and File as issue behave as for any other finding, and the
converging findings are still resolved later.

**Findings refresh.** If any convergence was re-evaluated and pending findings
remain, the remaining findings were written against a target that has since
changed. Dispatch the classifying agent's refresh (`synthesis-procedure.md`,
Refresh) with the findings file, the target, its intent sources, and what this
session knows about the rework: which convergence findings were re-evaluated,
a few sentences on what was settled, and the rework's diff (or the edited
sections of a doc). The refresh shouldn't have to infer what changed. It edits
the findings file in place and never renumbers: a pending finding the rework
settled or made moot gets `disposition: skipped` and `**Superseded-by:**`, and
the rest are re-checked and reclassified; no critics rerun. Then re-read the
findings file and send the shape line again with the new counts, naming each
finding the refresh superseded and why in a line, so no finding drops out
unseen.

**Clear-fix batch.** When pending Auto-apply findings remain, send one
`SendUserMessage` listing each: its number and title, what it fixes in a
sentence of plain language, why it is a clear fix in a line from its
`**Judgment:**`, and its `**Preview:**` edit. The preview is what
the user approves, so copy it rather than summarizing it. Then ask once:

```
AskUserQuestion:
  question: "{count} clear fixes: apply them?"
  header: "Clear fixes"
  options:
    - label: "Apply all (Recommended)"
      description: "Apply every listed edit"
    - label: "Let me pick"
      description: "Name the numbers to leave out; apply the rest"
```

On "Let me pick", ask which numbers to leave out (free text). Apply each
approved fix's `**Preview:**` edit exactly as shown, via the Edit tool, and set
`disposition: applied`. A fix goes in whole or not at all: if any of its
before-texts is no longer in the file, leave all of that fix's places as they
were, don't write a different edit, tell the user which fix it was, and set
`disposition: skipped`. A fix left out is never applied and not asked again:
set `disposition: skipped`, or `filed` and create an issue in the project's
issue tracker if the user asks for one. With no Auto-apply findings, there is
no batch.

**Decisions** (`Classification: User-directed`, `disposition: pending`, not a
convergence finding). Emit one AskUserQuestion per finding — do not batch. When the clear-fix batch edited a place a finding's `**Evidence:**` cites, re-read it before showing the finding, and show the evidence as the file now reads.
MEDIUM and TENSION `rare` findings wait for the Rare Findings batch below; a
HIGH `rare` finding is asked here like any other. Ask:

```
AskUserQuestion:
  question: "Decision N/{decisions}: Finding K: <title> (<severity>)"
  header: "<raised-by>"
  options:
    - label: "A: <Option A text>"
      description: "<one line: what it changes>"
    - label: "B: <Option B text>"
      description: "<one line: what it changes>"
    - label: "Skip — defer to later"
      description: "Record this finding without acting on it"
    - label: "File as issue"
      description: "Create an issue for this finding"
```

`N` counts the decisions asked so far and `{decisions}` is the decision count
from the latest shape line; `K` is the finding's number in the findings file,
which stays the same for the whole run, so every answer is traceable to it. The convergence round uses the same prompt
with its own question wording.

When the finding's Options end in `Accept as a known limitation`, that option
takes Skip's place: accepting is the recorded form of not fixing, and the menu
stays at four. A TENSION finding's third option takes Skip's place the same way.

Each option's `label` must be the letter and text exactly as they appear in the
finding's `**Options:**` list (`A: <first option>`, `B: <second option>`, ...) —
this is the same canonical string `challenge-gate.md` extracts into the
`recommended` field. End the label of whichever option carries the
`*(recommended)*` marker with ` (Recommended)`, as every other question does.
That suffix is display-only: strip it before recording `chosen`, so `chosen`
matches `recommended` when the user follows the recommendation.

For a `No call` finding, mark no option, and end the question with the fact it
depends on: `Decision N/{decisions}: Finding K: <title> (<severity>) — <the fact>`.

Apply chosen option via Edit tool. Set `disposition: applied` for options
(`accepted` for an `Accept as a known limitation` option, recorded as in Rare
Findings below), `disposition: skipped` for Skip, or `disposition: filed` + create an issue in
the project's issue tracker for File as issue. Continue to next finding.

**Rare Findings** (User-directed, `Severity: MEDIUM` or `TENSION`, likelihood
`rare`, `disposition: pending`). Resolve these after every other finding, as one
batch: a pile of individually reasonable guards for unlikely cases is how a
design bloats, and walking each one invites accepting each one. If a
convergence already superseded one, it keeps that resolution. Send a
`SendUserMessage` listing each remaining rare finding: its number, what goes wrong in a sentence of
plain language, `When-it-bites`, and its recommended option. This list is all the
user has to go on, and an unlisted batch is a blind accept. Mark any whose
recommendation is a fix rather than Accept, so the code it would add doesn't pass
unnoticed. Then ask once:

```
AskUserQuestion:
  question: "{count} rare-case findings: accept the recommendations?"
  header: "Rare cases"
  options:
    - label: "Accept recommendations (Recommended)"
      description: "Record each recommended limitation; apply the fixes that were recommended"
    - label: "Let me pick"
      description: "Walk the ones I name individually; accept the rest's recommendations"
```

For "Accept recommendations", carry out each finding's recommended option
without prompting. For "Let me pick", ask which numbers to walk (free text),
run the decision prompt for each of those with the question
`Rare case N/{walked}: Finding K: <title> (<severity>)`, and carry out the recommended
option for the rest. Carrying out `Accept as a known limitation` records the
limitation where the target keeps its trade-offs: when the target is a sketch
ledger, in the `accepting …` clause of the affected decision's `**Ratified:**`
sentence (the user chose it, so it ratifies); when it is another design doc, in
its known-limitations or assumptions section if it has one. When the target is
code and a caller records limitations (`mine-sketch`'s ship gate writes them to
`known-issues.md`), leave it to the caller. Otherwise it goes in the final
report, listed under the accepted count. Set
`disposition: accepted` for it. Other options are `disposition: applied`, as
usual.

**After all main findings are resolved**, if the findings file contains a
`## Likely Invalid` section with entries, present them:

> **Likely Invalid (N flagged)** — these findings were flagged as likely
> invalid based on code evidence. Review below; re-run with the finding
> restored if any were wrongly excluded.

List each LI entry with its title, original severity, and a one-line summary
of the `Why-invalid` field. Do not prompt for action — this is informational.

## Zero-Findings Case

If synthesis produces no findings, emit: "No findings — the target looks
clean." Do not run a resolution flow.
