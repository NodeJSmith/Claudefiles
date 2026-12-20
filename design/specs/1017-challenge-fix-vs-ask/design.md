# Design: Challenge fixes what's clear and asks only real decisions

**Date:** 2026-12-20
**Status:** built
**Mode:** sketch
**Prior art:** design/research/2026-12-20-challenge-fix-vs-ask/prior-art.md

## Summary

`mine-challenge` sends almost every finding to the user as a decision. Across 97 challenge runs since 2026-11-20 (`design/research/2026-12-20-challenge-fix-vs-ask/transcript-scan.md`), 82% of findings were User-directed and the user picked the recommended option on 87% of the questions they answered. In the Dotfiles spec 076 ship-time challenge, 20 of 21 findings were User-directed, the user interrupted to say "knock out the clear ones," and all five `rare` findings that recommended "Accept as a known limitation" were fixed instead. Peers don't ask per finding: linters apply fixes that preserve behavior and offer the rest (Ruff safe/unsafe, rustc applicability), and AI review tools apply fixes in bulk and let the human veto the patch (CodeRabbit, Bugbot Autofix, Claude Code `/code-review --fix`).

This change redraws the line between the findings challenge applies itself and the ones it asks about, replaces the silent "Applied N" count with an approval batch that shows each clear fix's edit before it lands, resolves convergence findings first and cleans up the rest afterward, counts only real decisions, and lets clear, cheap fixes for rare findings be applied rather than accepted as limitations.

Where each piece lives:
- The classification test (D1, D2, D5): `skills/mine-challenge/findings-protocol.md` (Finding Classification) is its one home; `skills/mine-challenge/synthesis-procedure.md` cites it instead of restating it. Synthesis's rare-finding option rules (today step 6) change with D5. `SKILL.md` Principle 5 changes with D2.
- What synthesis reads and its step order (D6, both variants): `SKILL.md` Phase 3 (required inputs) and `synthesis-procedure.md` (options written for every finding, classification after options and validity). In variant A synthesis also writes the judgment fields below; in variant B the adjudicator does.
- The per-finding judgment (D6) and the clear-fix preview (D3): `findings-protocol.md` Findings File Format gains `**Judgment:**` on every finding (intent source, alternatives considered, tightening or machinery, and why it is applied or asked) and `**Preview:**` on Auto-apply findings (the edit as a short before → after, written by the classifying agent, which has the target loaded). `**Format-version:**` goes to 5, and `SKILL.md` Phase 3's fallback header injection and the protocol's header block change to match. Auto-apply findings keep any Options and Criteria synthesis wrote; the walkthrough doesn't show them.
- The adjudicator (D6 variant B): a new `skills/mine-challenge/adjudicator-procedure.md`, dispatched from `SKILL.md` Phase 3 after synthesis. Only the replay's winner ships (D9).
- The refresh procedure (D7): a refresh section in the classifying agent's own procedure (`synthesis-procedure.md` in variant A, `adjudicator-procedure.md` in variant B), taking the reworked target and the findings file, with no critic reports.
- The resolution order (D7, D3, D8): `findings-protocol.md` Inline Resolution Flow: shape line, convergence round ("Convergence N/M"), findings refresh (restating the shape line), approval batch (replacing the Auto-apply paragraph), decisions ("Decision N/M"), rare batch. The closing report line in `SKILL.md` Phase 4 changes to match.
- How an applied edit affects a sketch ledger (D4): `findings-protocol.md` (Design-doc targets paragraph), `skills/mine-sketch/SKILL.md` Phase 4 `<post_resolution>`, and `skills/mine-challenge/challenge-gate.md`'s `<post_resolution>` parameter. mine-sketch Phase 6 is untouched.
- Review-log mapping (D3, D6): `challenge-gate.md` (`chosen`, `disposition`): an approved clear fix is logged like an Auto-apply finding today; a rejected one is `skipped`, or `filed`. A new `judgment` key carries `**Judgment:**`, so a later scan can check the classifier's reasoning.
- The replay (D9): a scratch run outside the repo, using `~/.local/share/claudefiles/challenge-replay/spec076-findings.md`; its result is recorded in `## Build`.

Out of scope (follow-up issues): a pass that tries to refute each finding before it reaches the user (the adjudicator in D6 only reclassifies and weighs convergence; it drops nothing except in the D7 refresh); a check of fixtures and scenario data against real sources; a critic that questions the design's overall shape. `mine-audit` keeps asking about every finding.

## Posture

- **Failure handling:** none to add; these are instruction files. A misclassified finding is the failure mode, and the approval batch (D3) is where the user catches it.
- **Compatibility:** break freely. Every reader of `classification`, `disposition` and the review-log fields is a skill in this repo, updated in the same change.
- **Scope:** minimal: the classification test, where it runs, the resolution order (convergence round, approval batch, decision count), rare-finding handling, and a replay check. Refute pass, reality check and design-shape critic are follow-up issues; mine-audit is unchanged.
- **Rollout:** ships outright; the next challenge run uses the new rules.
- **Hardening:** project defaults. The review log already records classification, recommendation and choice, so a later transcript scan can measure the effect.
- **Altitude:** `build`; one session edits the files named in the Summary.

## Decisions

### D1: What decides whether challenge applies a fix without asking?

**Situation:** Today a finding is Auto-apply only when all six hold: the fix is localized (one section, field or line), critics agree, severity isn't CRITICAL, it doesn't change the design's intent, likelihood isn't `rare`, and it adds no state, setting, validator, mechanism or state-guessing guard (`findings-protocol.md`, Finding Classification). Most findings come from one critic, so "critics agree" can't be confirmed; any fix touching two places fails "localized"; making a field required counts as adding a validator. Synthesis must also write options for every User-directed finding, and it can always offer a do-less option ("reword the docstring to match"), which makes almost everything look like a judgment call. In spec 076, finding 13's own write-up said its fix "reads a list that already exists, adds no new state" and it was still asked.

**Deciding factor:** ask only when the user's answer could change what the target does.

**Options:**
- **A:** Behavior test. Apply without asking when the fix makes the target do what it already says it should (its ledger, spec, docstring or evident intent), or fixes a defect with one credible fix, whatever its size. Ask when the options lead to different behavior a user could reasonably want, when the answer depends on a fact only the user has, when severity is CRITICAL, or when the fix adds a guard or heuristic by which one component guesses at another's state (#597's lesson), or when the finding disputes the intent source itself (the ledger, spec or docstring is what it says is wrong). A do-less option (reword the docs to match the defect, accept it) doesn't make a finding a judgment call. Single-critic findings qualify; a critic's Pushback against the fix makes it a judgment call.
- **B:** Keep the six conditions, but relax two: one critic with no Pushback against it counts as agreement, and "localized" allows several places as long as it's one coherent change.
- **C:** Add a third class, "Clear fix" (multi-place, applied then listed), between Auto-apply (tiny, silent) and User-directed.

| | A | B | C |
|---|---|---|---|
| Spec 076's clear fixes (10, 11, 12, 13, 15; and rare 16, 17, 19, 20, 21 via D5) applied without asking | Yes | 13, 15 only; 17, 19 still blocked as validators | Yes |
| Values readers of `classification` must handle | Same two | Same two | Three |
| State-guessing guards still asked (#597) | Yes | Yes | Yes |
| Rules the classifier weighs | The ask-triggers in A | Six conditions | Six plus a tier boundary |
| What peers do | Matches Ruff/rustc: the test is whether behavior changes, not size | No peer gates on size and critic count | rustc has tiers, but they split by certainty, not size |

**Recommendation:** A, because it asks exactly when the user's answer changes behavior, which is what peers gate on, and it keeps #597's protection against state-guessing guards. B leaves the validator exclusion that blocked 17 and 19. C keeps a size line that no longer separates anything once both tiers are applied and listed.
**Pick B instead if** you want the smallest wording change and accept that cheap validator-shaped fixes keep coming to you. **Pick C instead if** you want one-line fixes to stay silent while bigger ones are listed.
**Reversibility:** easy (instruction text; the next run uses whatever the file says)
**Ratified:** Chose the behavior test (A) over relaxing two conditions (B) or a third tier (C), to ask only when the user's answer changes what the target does, accepting that synthesis must judge "one credible fix" itself; the sketch-time challenge's Finding 8 added the disputed-intent ask-trigger.

### D2: When synthesis can't tell whether a finding is a real choice, which way does it lean?

**Situation:** Today "when ambiguous, default User-directed" (synthesis step 3 and Principle 5, "Err toward user input"). That made sense when applied fixes were silent. With D1's test and an approval batch (D3) that shows each clear fix's edit before it lands, a wrongly classified fix costs one rejected line, while a wrongly asked question costs a decision the user, per the scan, almost always answers with the recommendation.

**Deciding factor:** the cheaper mistake.

**Options:**
- **A:** Lean toward classifying as a clear fix when unsure whether a real alternative exists, since the approval batch shows it before it lands; still ask when unsure whether the fix changes intended behavior, and always for CRITICAL.
- **B:** Keep leaning toward asking in every ambiguous case.

| | A | B |
|---|---|---|
| Cost of a wrong call | One line rejected in the approval batch | One extra question |
| Fits the 87% recommendation-pick rate | Yes | No |
| Risk of a behavior change slipping past | Low; behavior doubt still asks, and the edit is shown before it lands | Lowest |
| What peers do | Bulk-fix tools let the human veto the patch | No peer asks per finding |

**Recommendation:** A, because the approval batch makes a wrong lean cost one rejected line, and behavior doubt still goes to the user.
**Pick B instead if** you'd rather answer extra questions than ever reject a listed fix.
**Reversibility:** easy
**Ratified:** Chose leaning toward applying when unsure about alternatives (A) over always asking (B), to make the cheaper mistake, accepting that an occasional clear fix gets rejected in the approval batch (restated after the sketch-time challenge moved D3 to approve-then-apply; the answer is unchanged).

### D3: How are clear fixes shown and approved?

**Situation:** Today Auto-apply fixes are applied silently as they come up in order, and only a count appears at the end ("Applied N findings…", `SKILL.md` Phase 4). With D1 more findings are clear fixes, so the user needs to see each one and be able to reject it. The rare-findings batch already lists items, asks once, then carries out the recommendations, and the scan shows the user accepts it (72% of batches accepted outright). The sketch-time challenge (Findings 1-4) showed that applying first needs a revert path, that a one-line summary hides the behavior change the checkpoint exists to catch, and that re-asking a rejected fix offers it back as option A.

**Deciding factor:** the user sees each clear fix's actual edit and rejects any before it lands, for one tap.

**Options:**
- **A:** Apply first, list, ask "Keep all" / "Let me pick", revert and re-ask the picked ones (the originally ratified version).
- **B:** List first with no question; the user types "revert N" at the next prompt.
- **C:** Apply in order and itemize in the final report.
- **D:** Approve then apply. After the convergence round and refresh (D7), one message lists every clear fix with its `**Preview:**` edit (a short before → after) and a one-line summary; ask once, "Apply all" / "Let me pick"; on "Let me pick" the user names the numbers to leave out in free text, as the rare batch does. Only approved fixes are applied. A rejected fix is never applied and is recorded `skipped`, or `filed` if the user asks for an issue; no re-ask. With no clear fixes, there is no batch. Then the User-directed findings are walked.

| | A | B | C | D |
|---|---|---|---|---|
| Edit visible before it lands | No | No | No | Yes |
| Revert path needed | Yes | Yes | Yes | No |
| Guaranteed point to reject | Yes | Only if a question follows | After the fact | Yes |
| Extra taps per run | One | None | None | One |
| Later questions see applied state | Yes | Yes | Partly | Yes |
| What peers do | Peers apply and veto a reviewable patch | Like CodeRabbit's patch review | Like `/code-review --fix`'s list | Like the rare batch; the edit is the veto surface, as a patch is for peers |

**Recommendation:** D, because the user sees the edits themselves and rejects before anything lands, with no revert or re-ask path, at the same one tap.
**Pick A instead if** you'd inspect the working-tree diff before tapping. **Pick B instead if** a run with no questions afterward can rely on you reading the list. **Pick C instead if** you'd rather review only at the end.
**Reversibility:** easy
**Ratified:** Chose approve-then-apply with before → after edits (D) over the originally ratified apply-then-veto (A), list-only (B) or end-of-run report (C), via the sketch-time challenge's Finding 1 re-evaluation, to let the user reject a fix before it lands without a revert path, accepting a longer list message.

### D4: In a sketch ledger, what does an applied fix do to a decision's ratification?

**Situation:** When the target is a `mine-sketch` ledger, an Auto-apply edit to a decision sets its `**Ratified:**` back to `pending` (`findings-protocol.md`, Design-doc targets), so sketch asks about it again in Phase 3. Under D1 an applied fix doesn't change a decision's chosen answer, so the reset re-asks a settled question. But D2 loosens classification, so a misclassified edit is possible, and Phase 6's ledger gate (`skills/mine-sketch/SKILL.md`, shown when "Auto-apply edits" exist) is the one whole-ledger look that would catch it. The reset is also described in sketch Phase 4's `<post_resolution>` and `challenge-gate.md`'s `<post_resolution>` parameter.

**Deciding factor:** stop re-asking ratified decisions while keeping one whole-ledger look that would catch a misclassified edit.

**Options:**
- **A:** Approving a fix at the D3 batch counts as ratification; the decision keeps its `**Ratified:**` and Phase 6 skips the gate (the originally ratified version).
- **B:** Applied edits leave `**Ratified:**` untouched (no reset, no Phase 3 re-ask), stated once in `findings-protocol.md` and mirrored in sketch Phase 4's `<post_resolution>` and `challenge-gate.md`; Phase 6 is unchanged, so the ledger gate still shows when an applied edit exists.
- **C:** Reset to `pending` only for applied edits that touch a decision's Options, table or chosen answer.

| | A | B | C |
|---|---|---|---|
| Per-decision re-ask after an approved fix | No | No | Only for edits to options/table |
| Whole-ledger look before build when fixes were applied | No | Yes | Yes when any decision reset |
| New rule to judge | Batch = ratification | None | Which part an edit touched |
| Files touched | findings-protocol, sketch Phase 4 and 6, challenge-gate | findings-protocol, sketch Phase 4, challenge-gate | findings-protocol, sketch Phase 4 |
| What peers do | No peer has ratification | No peer has ratification | No peer has ratification |

**Recommendation:** B, because it removes the re-ask without a new rule and keeps the gate as the one look that catches a misclassified edit in context.
**Pick A instead if** you trust the batch tap as the only look. **Pick C instead if** you want edits to options re-ratified decision by decision.
**Reversibility:** easy
**Ratified:** Chose leaving `**Ratified:**` untouched with Phase 6 unchanged (B) over the originally ratified batch-counts-as-ratification (A) or partial resets (C), via the sketch-time challenge's Finding 1 re-evaluation, to stop re-asking settled decisions while keeping one whole-ledger look, accepting one gate question on runs that applied fixes.

### D5: How are `rare` findings handled?

**Situation:** Today a `rare` finding is always User-directed, its last option is always "Accept as a known limitation", and Accept is recommended unless the consequence is silent data loss, a security hole, or an unrecoverable state (#636; synthesis step 6). The reason holds for real machinery: "a fix for a rare case is permanent code every later reader carries." But it also covers fixes that add no machinery. In spec 076 all five rare findings (16, 17, 19, 20, 21) recommended Accept; finding 19 (make a field required) was "a one-word change" by synthesis's own account; findings 16 (also list the forbidden calls), 17 (make an argument required), 20 (forward a method, record every prompt) and 21 (one more assertion) also tighten existing code, and the user fixed all five. Finding 18 (stop a run whose date differs) adds a check, which is machinery, and the user accepted it as a limitation. Across the scan, 78% of rare findings recommended Accept and most batches were accepted, so the rule usually fits.

**Deciding factor:** carry the code only when it costs less than the written-down limitation.

**Options:**
- **A:** Rare no longer forces User-directed. A rare finding whose fix tightens existing code (a corrected verdict, a required field, an assertion, a forwarded call) and adds no new branch, setting or mechanism goes through D1's test like any finding, and goes in the D3 approval batch. A rare finding whose fix adds machinery stays User-directed in the rare batch, with Accept recommended as today. A rare tightening fix that D1 still sends to the user (real alternatives, a Pushback) also goes to the rare batch, with whichever option synthesis recommends. HIGH rare findings are still asked individually, as today.
- **B:** Rare stays always User-directed, but the recommendation becomes the fix when it tightens existing code, and Accept otherwise.
- **C:** No change.

| | A | B | C |
|---|---|---|---|
| Spec 076's 16, 17, 19, 20, 21 | In the approval batch | Asked in the rare batch, fix recommended | Asked, Accept recommended |
| Machinery for rare cases still gated | Yes | Yes | Yes |
| Questions per run | Fewer | Same | Same |
| What peers do | superpowers fixes simple items without asking | — | Claude Code hides low-value findings; nobody records limitations |

**Recommendation:** A, because cheap tightening fixes are exactly what D1 applies elsewhere, and #636's concern (guards piling up) is about machinery, which still goes to the batch.
**Pick B instead if** you want to see every rare finding, even ones with a trivial fix. **Pick C instead if** spec 076 looks like an outlier to you; the batch is accepted 72% of the time.
**Reversibility:** easy
**Ratified:** Chose routing tightening fixes for rare findings through D1 (A) over always asking with the fix recommended (B) or no change (C), to stop recording limitations that cost more than their fix, accepting that synthesis must judge "tightens existing code" versus "adds machinery".

### D6: Where does the fix-or-ask judgment happen, and what does it see?

**Situation:** One synthesis subagent (`deep-worker`) does every judgment step: merge, tag, likelihood, classification, options and criteria table, validity, convergence (`synthesis-procedure.md`). Its inputs per `SKILL.md` Phase 3 are the critic reports, triage's one-sentence `target_summary`, and the target type: not the target, the ledger, its Posture, or the `--focus` text. The spec 076 run's orchestrator happened to pass the target and ledger, but nothing requires it. Classification is step 3, before step 6 writes the alternatives and step 7 checks validity, so "is there a real alternative?" is answered before the alternatives exist, and nothing asks "tightening or machinery?" D1 and D5 both turn on judging a fix against the target's stated intent, which this setup can't reliably do. Synthesis's context is also full of critic arguments, and critics argue for their findings.

**Deciding factor:** the D1/D5 judgment is made against the target's stated intent, with the reasoning written down where the user and the review can check it.

**Options:**
- **A:** Improve synthesis in place. Its required inputs gain the target, the intent sources (ledger and its Posture, `--focus` text, project CLAUDE.md frontmatter), and classification moves to the last step, after options and validity: synthesis writes options for every finding first, and a finding then classified Auto-apply takes its recommended option as `**Better-approach:**`. For each finding it writes a short judgment into the findings file: the intent source, the alternatives considered, and tightening versus machinery.
- **B:** Add an adjudicator pass after synthesis: a fresh `deep-worker` that reads the target, its intent sources and the findings file. Synthesis stays complete (it still classifies, writes options, checks validity, and finds convergence, with A's new inputs). The adjudicator moves User-directed findings to Auto-apply where D1 and D5 say so (taking the recommended option as `**Better-approach:**`), writes its per-finding judgment, and weighs each convergence finding's re-evaluate versus patch-each against the target (D7). It writes `**Judgment:**` on every finding and `**Preview:**` on every Auto-apply finding, including ones synthesis already classified. Its first pass never renumbers. The D7 refresh is run by whichever agent classifies: in A a second synthesis dispatch, in B a second adjudicator dispatch, which drops moot findings, renumbers, and reclassifies as the file's sole writer.
- **C:** A now, with B filed as a follow-up to try if the review log still shows most findings sent to the user.
- **D:** Build both A and B and run each on the spec 076 replay (D9); keep the one with fewer findings routed differently from the user's answer key among those that pass D9's criterion, leaning B on a tie because of D7's convergence and refresh work. If neither passes, revise the classification text and rerun the replay before shipping.

| | A | B | C | D |
|---|---|---|---|---|
| Judge reads the target and its intent | Yes | Yes | Yes | Yes |
| Judge's context free of critic arguments | No | Yes | No | Whichever wins |
| Agents per challenge | Same (+1 synthesis dispatch on a D7 refresh) | One more (+1 adjudicator dispatch on a D7 refresh) | Same | Whichever wins |
| Judgment written down per finding | Yes | Yes | Yes | Yes |
| Evidence for the choice | None | User's report that sessions overturn synthesis's convergence call | Deferred | Measured on the replay (same inputs to both, so it tests classification quality, not critic-context isolation) |
| Build cost | One version | One version | One version | Two variants |
| What peers do | MMAR's synthesizer applies ordered rules | Bugbot validator, citypaul refuter run as separate passes | — | — |

**Recommendation:** D, because whether a clean context classifies better is empirical, and the spec 076 answer key can settle it; B on a tie, since D7 gives the pass its own work.
**Pick A instead if** you want the smallest change. **Pick B instead if** D7's jobs settle it without a test. **Pick C instead if** you want to defer the pass with a measure.
**Reversibility:** easy (instruction files; the extra pass can be removed)
**Ratified:** Chose building both variants and keeping the replay's winner (D) over the originally ratified adjudicator alone (B), synthesis in place (A) or deferring (C), via the sketch-time challenge's Findings 6 and 7, to settle the extra pass on evidence, accepting a second variant during the build; in the adjudicator variant synthesis stays complete and the adjudicator only reclassifies, judges, and weighs convergence.

### D7: How are convergence findings resolved, and what happens to the other findings afterward?

**Situation:** Convergence findings come first in the walkthrough, but nothing else is ordered around them: the clear fixes under D3 could already be applied to a convergence's members, and when the user picks "re-evaluate", the members are skipped without prompting while the remaining findings keep their numbers and classifications against a target that has since changed (`findings-protocol.md`, Convergence findings). The user reports that after a re-evaluation "the findings are all a mess anyway because some fall off and the order changes", and that sessions often say "synthesis recommended A (re-evaluate) but after reviewing I think it's B (patch each)", which the user usually agrees with.

**Deciding factor:** a convergence's rework lands before anything else is resolved, and the findings the user sees afterward describe the target as it now is.

**Options:**
- **A:** Convergence round first, as its own unit of work: each convergence finding is asked before the clear-fix batch and the decisions, with the classifying agent (D6: synthesis in variant A, the adjudicator in variant B) having weighed re-evaluate against patch-each against the target and written its reasoning. If any convergence was re-evaluated, a findings refresh runs next: the classifying agent runs again on the changed target and the remaining findings, dropping findings the rework settled or made moot (recorded `skipped`, `chosen: "Superseded by Finding <M>"`, as today), renumbering the rest, and reclassifying them. No critics rerun. Then D3's batch, the decisions, and the rare batch.
- **B:** Keep today's order; convergence findings are asked first, members are skipped on re-evaluate, and the rest keep their numbers and classifications.
- **C:** After a re-evaluation, rerun the whole challenge (critics included) on the reworked target.

| | A | B | C |
|---|---|---|---|
| Clear fixes applied before their convergence is decided | No | Possible | No |
| Remaining findings match the reworked target | Yes | No | Yes |
| Re-evaluate vs patch-each judged against the target | Yes | Synthesis only | Yes |
| Extra cost per re-evaluation | One classifying pass | None | A full challenge |
| What peers do | No peer has convergence findings; superpowers clarifies unclear items before implementing any | — | Bugbot dedupes against earlier runs |

**Recommendation:** A, because it keeps every later answer about the target as it now is, at the cost of one pass, and puts the re-evaluate-or-patch judgment where the target is loaded.
**Pick B instead if** re-evaluations are rare enough that the mess isn't worth a pass. **Pick C instead if** you want fresh critics on every reworked target.
**Reversibility:** easy
**Ratified:** Chose a convergence round followed by a findings refresh (A) over today's order (B) or a full re-challenge (C), from the user's own proposal during the sketch-time challenge's Finding 1 re-evaluation, to resolve rework before anything else and present findings that match the reworked target, accepting one more classifying pass when a convergence is re-evaluated.

### D8: What does the walkthrough count and number?

**Situation:** Questions are numbered "Finding N/{total}" (`findings-protocol.md`, User-directed prompt), where the total includes every finding, clear fixes and rare cases too. The user sees "Finding 1/18", braces for 18 questions, and finds only about 6 are real decisions.

**Deciding factor:** the first thing the user sees says how much of their attention the run needs.

**Options:**
- **A:** Open the walkthrough with the run's shape ("1 convergence, 5 clear fixes, 6 decisions, 2 rare cases"), number convergence questions on their own ("Convergence 1/1") and the other User-directed questions against the decisions only ("Decision 1/6"). Clear fixes and rare cases appear in the shape line but never in the question numbering. After a refresh (D7), the counts are restated.
- **B:** Keep "Finding N/{total}" over all findings.

| | A | B |
|---|---|---|
| Count matches the questions the user will answer | Yes | No |
| Shape of the run visible up front | Yes | No |
| Finding numbers still traceable to the findings file | Yes, the title carries the finding number | Yes |
| What peers do | Claude Code's `/code-review` reports by severity tier | — |

**Recommendation:** A, because the count is the user's first read of the run's cost, and it should be the real one.
**Pick B instead if** you want question numbers to match finding numbers exactly.
**Reversibility:** easy
**Ratified:** Chose an opening shape line and numbering against decisions only (A) over numbering against all findings (B), from the user's own proposal during the sketch-time challenge's Finding 1 re-evaluation, so the count matches the questions the user will answer, accepting that question numbers and finding numbers differ.

### D9: What proves the change works before it ships?

**Situation:** These are instruction files, so unit tests can't show whether a classifier now sends the right findings to the user. One past run has a full answer key: the Dotfiles spec 076 ship-time challenge (target at Dotfiles commit `38f3bc8e`; its findings file recovered from the session transcript and kept outside this public repo at `~/.local/share/claudefiles/challenge-replay/spec076-findings.md`). The user's outcomes there: clear fixes 10, 11, 12, 13, 15, 16, 17, 19, 20, 21 (and 14, already Auto-apply); real decisions 1 (convergence; re-evaluated), 2 and 9; 18 accepted as a limitation; 3-8 superseded by 1. The original critic reports are gone, so synthesis can't be replayed exactly. D6 also needs a measured comparison of its two variants.

**Deciding factor:** evidence against a known answer before shipping.

**Options:**
- **A:** Two checks, both required before ship. (1) Replay: run each D6 variant's classifying step on the spec 076 findings file plus the target at `38f3bc8e`, and grade its apply/ask split against the answer key. Pass: none of 1, 2 or 9 is applied without asking, and at most two of the clear fixes are asked. (2) Full rerun: one fresh `/mine-challenge` with the changed skill files on Dotfiles `38f3bc8e` in a throwaway worktree, with the winning variant; the user reviews the walkthrough (convergence round, batch, decision count). Prompts follow `eval-discipline.md` blinding: nothing tells an agent it is being evaluated.
- **B:** Replay only: check (1) of A, with the same pass criterion and blinding; no full rerun is part of this ledger.
- **C:** Full rerun only.

| | A | B | C |
|---|---|---|---|
| Graded against a known answer | Yes | Yes | No |
| Settles D6's variant | Yes | Yes | No |
| Exercises the whole new flow (D3, D7, D8) | Yes | No | Yes |
| Cost | Replay plus one challenge run | Replay | One challenge run |
| What peers do | Bugbot measures resolution rate on real PRs | — | — |

**Recommendation:** A, because the replay grades the classification against your real answers and picks D6's variant, and only a real run shows whether the new walkthrough feels right.
**Pick B instead if** the replay passing is enough for you. **Pick C instead if** you'd rather judge by feel on one real run.
**Reversibility:** easy
**Ratified:** Chose the replay as the required check (B) over requiring both (A) or a full rerun alone (C), to see the graded result first, accepting that the whole flow is first exercised on a real run, either a rerun the user asks for after seeing the replay or the first challenge after merge, iterating from there.

## Assumed

- `classification` keeps exactly two values, `Auto-apply` and `User-directed`; the review log (`challenge-gate.md`) and mine-sketch read them. Evidence: `findings-protocol.md` Findings File Format; `challenge-gate.md` key table.
- Today `findings-protocol.md` Finding Classification and `synthesis-procedure.md` step 3 restate the same criteria and are kept in step by hand. Evidence: the note at the top of Finding Classification. After this change Finding Classification is the test's one home and synthesis (and the adjudicator) cite it.
- The review log's existing values cover the approval batch: an approved clear fix is logged as an Auto-apply finding is today (`chosen` is the better-approach text, `disposition: applied`), and a rejected one as `skipped`, or `filed`. Evidence: `challenge-gate.md` (`chosen`, `disposition` rules).
- mine-audit doesn't use the Auto-apply class; its findings are always asked. Evidence: `skills/mine-audit/SKILL.md` line 52.
- `tests/test_design_doc_contracts.py` pins parts of the Inline Resolution Flow and synthesis step order (the `**Criteria:**` table, the design-template Content Rules reference, table before recommendation); the edits keep those passing. Evidence: `tests/test_design_doc_contracts.py` (`test_challenge_questions_cite_the_rubric`, `test_challenge_synthesis_fills_the_table_before_recommending`, `test_challenge_inline_resolution_references_design_template_content_rules`).
- Convergence findings stay User-directed and come first. Evidence: `findings-protocol.md` Convergence Findings.

## Build

- [x] Implementation and tests committed
- [x] Docs (REFERENCE.md's mine-challenge row; the protocol and procedures are their own docs)
- [x] Ship-time challenge (run with the new flow from this branch)

**Replay result (D6, D9):** three rounds, two blind runs per variant per round, on the spec 076 findings file and Dotfiles `38f3bc8e`, graded by an answer-key script. Every run asked Findings 1, 2 and 9. Round 1 (the ratified test as first written) left the rare tightening fixes stuck on their Accept recommendation, so no run passed. Round 2 patched three rules onto the test, and two runs applied Finding 12 with its D7-breaking part. Round 3 replaced the rules with the goal-first Finding Classification that shipped: A passed both runs (2 misroutes each, both asking a clear fix), B passed one of two (4 and 2). Variant A ships: B failed one of its two runs, so A is the only variant that passed D9's criterion on every run (misroutes among passing runs tied, 2 and 2 against 2). Every classifier also found that Findings 12, 15 and 20 rested on errors (12 misreads D7, 15's fix contradicts the ledger's report line, 20's premise is false), so the user corrected the answer key to count them as asks; D9's pass criterion is applied with that correction.

**Calls made during the build:**
- Finding Classification is written goal-first (the question, its reason, the costs behind the lean, and three always-ask cases with their reasons) rather than as a list of conditions: the user's direction after round 2, confirmed by round 3. D1's ask-triggers and D5's rare handling all survive as reasons.
- A TENSION finding goes through the test like any other instead of always being asked: D1's test never made TENSION an ask-trigger, and two real sides already make it a decision.
- The findings refresh edits the findings file in place and never renumbers, departing from D7's "renumbering the rest": the ship-time challenge's convergence Finding 1, re-evaluated with the user, found renumbering produced numbers no question or list shows, plus a `## Settled` section and `**Was:**` line that existed only to undo it. The refresh is told what the rework changed instead of inferring it, and the restated shape line names each finding it superseded. D7's deciding factor (findings match the reworked target) is unchanged.
- A clear fix the user leaves out of the batch is logged with `chosen: "Left out of the clear-fix batch"`, so a query can tell it from a skipped decision.
- `Format-version` is deleted from the findings format and every producer (the Summary's version bump doesn't happen): the ship-time challenge found nothing reads or compares it, and the user chose removal over bumping it.
