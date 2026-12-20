---
topic: "Deciding which review findings to fix vs ask about, and multi-critic challenge steps"
date: 2026-12-20
status: Draft
---

# Prior Art: Fix vs Ask for Review Findings, and Multi-Critic Challenge

## The Problem

`mine-challenge` sends almost every finding to the user as a decision. In the Dotfiles spec 076 ship-time challenge, 20 of 21 findings were User-directed; the user interrupted at finding 10 to say "just do the clear ones," and the five `rare` findings that recommended "Accept as a known limitation" were all fixed instead. Separately, a whole class of problem (scenario fixtures that don't match the user's real email) was found by no critic. The questions: how do other tools decide fix-vs-ask, how do they treat low-likelihood findings, and does anyone else run a multi-critic challenge with a one-at-a-time walkthrough?

## How We Do It Today

- **Auto-apply** needs all six: localized (one section, field or line), critics agree, not CRITICAL, no change to the design's intent, likelihood not `rare`, adds no state/setting/validator/mechanism/guard. "When ambiguous, default User-directed." Auto-applied findings are applied silently and appear only as a count at the end.
- **User-directed** findings are asked one `AskUserQuestion` at a time, each with options, a criteria table and a recommendation.
- **`rare`** findings are always User-directed; the last option is always "Accept as a known limitation" and is the recommendation unless the consequence is silent data loss, a security hole or an unrecoverable state. MEDIUM/TENSION rare findings are resolved at the end as one batch.
- Rationale (#597, 2026-09-27; #636, 2026-10-16): a state-guessing fix "can become the next root cause"; "a pile of individually reasonable guards for unlikely cases is how a design bloats"; "a fix for a rare case is permanent code that every later reader carries."
- Critics: 1–3 picked by triage from generic (senior-engineer, systems-architect, adversarial-reviewer) and specialist personas. None is tasked with checking fixtures or assumptions against real data.

## Patterns Found

### 1. Label each fix by whether it preserves behavior, not by its size
**Used by:** Ruff (safe/unsafe), rustc/clippy (`MachineApplicable` / `MaybeIncorrect` / `HasPlaceholders`), ESLint (fix vs suggestion), Semgrep rule `fix:`.
**How it works:** The top tier (meaning-preserving) is applied in bulk by default; rustc says if several apply, apply all. The middle tier is shown and applied only on opt-in or a human's pick among alternatives. The bottom tier needs human input to complete.
**Strengths:** The test is "could this change intended behavior?", so size is irrelevant: a multi-site rename can be top tier, a one-line change can be middle tier.
**Weaknesses:** Labels are assigned per rule by humans who know the rule; an LLM finding has no pre-assigned label.
**Example:** https://docs.astral.sh/ruff/linter/ ; https://doc.rust-lang.org/stable/nightly-rustc/rustc_errors/enum.Applicability.html
**Read:** Ruff fix-safety docs and rustc Applicability enum (opened). ESLint, Semgrep: `secondary:` search snippets.

### 2. Hide low-value findings by default instead of asking or fixing
**Used by:** Claude Code `/code-review`, Cursor Bugbot (category filter), Semgrep Multimodal (auto-analyzes only Critical/High).
**How it works:** Nits and pre-existing bugs are hidden below max effort, with flags to show them; security and REVIEW.md violations always show. Effort is an explicit coverage-vs-confidence dial.
**Strengths:** Low-likelihood items cost the user nothing by default.
**Weaknesses:** Hidden items are invisible unless you know the flag; no persistent "accepted limitation" record.
**Example:** https://code.claude.com/docs/en/code-review-local
**Read:** Claude Code docs (opened); Bugbot blog (opened); Semgrep `secondary:`.

### 3. Apply in bulk; the human vetoes the patch, not each finding
**Used by:** CodeRabbit (`fix comments` → commit or stacked PR), Cursor Bugbot Autofix, Copilot Autofix (draft PR), Semgrep Autofix, Claude Code `/code-review --fix` (reports each finding fixed / skipped / no change needed).
**How it works:** Fixes land as a reviewable diff; the veto surface is the patch. Copilot's agentic autofix says in the PR when it couldn't validate or suspects a false positive.
**Strengths:** One review pass instead of N dialogs; outcome is measurable (Bugbot: >35% of autofixes merged).
**Weaknesses:** Diff reading also fatigues; most Bugbot autofixes are not merged. No tool opened asks per finding before fixing.
**Example:** https://docs.coderabbit.ai/finishing-touches/autofix ; https://cursor.com/blog/bugbot-autofix
**Read:** CodeRabbit (opened, partial), Bugbot (opened), Claude Code (opened); Copilot via docs highlight; Semgrep `secondary:`.

### 4. Act on what you understand; stop only on what's unclear
**Used by:** obra/superpowers `receiving-code-review` and `requesting-code-review`.
**How it works:** If any item is unclear, stop and clarify before implementing anything. Otherwise verify each finding against the codebase (push back with evidence), then implement blockers, then simple fixes, then complex ones. The reviewer lists every behavior it set aside, one line each, so nothing is dropped silently.
**Strengths:** No per-item approval for items the agent understands; the set-aside list keeps the filter auditable.
**Weaknesses:** "Unclear" is the agent's judgment; no stated rule for multi-site fixes.
**Example:** https://github.com/obra/superpowers/blob/main/skills/receiving-code-review/SKILL.md
**Read:** both superpowers files (opened).

### 5. Ask one at a time only for preferences; answer facts yourself
**Used by:** Ouroboros `interview`.
**How it works:** The session answers anything code or research can answer and routes only goals, acceptance criteria, business logic and preferences to the user ("auto-confirm is for facts only"). Silent contrarian/simplifier lanes pre-digest each question into a recommended draft; a lateral review surfaces only if it changes the recommendation.
**Strengths:** The closest peer to a one-at-a-time walkthrough, with an explicit fact-vs-preference line.
**Weaknesses:** Requirements elicitation, not review of a built change.
**Example:** https://github.com/Q00/ouroboros/blob/main/skills/interview/SKILL.md
**Read:** opened via grep context, not end to end.

### 6. Parallel critics, then a mechanical synthesis that prunes
**Used by:** Cursor Bugbot (8 shuffled passes, majority vote, validator model), prime-radiant MMAR (cross-critique; drop findings flagged fabricated; confidence high only with ≥2 reviewers), citypaul `panel-review` (independent refuter per finding; `unverifiable` kept separate from `refuted`; "Not covered" section), mhylle adversarial-reviewer (3 isolated personas), mattpocock `code-review` (two axes kept deliberately separate), karpathy llm-council.
**How it works:** Fan out, dedupe, then cut by agreement or refutation before anything reaches the human. Output is one ranked report.
**Strengths:** Agreement and refutation are cheap confidence signals; drops stay visible.
**Weaknesses:** Same-model personas share blind spots (citypaul and mhylle both say so). **None walks the user through the survivors one at a time.**
**Example:** https://cursor.com/blog/building-bugbot ; https://github.com/citypaul/.dotfiles/blob/main/claude/.claude/skills/panel-review/SKILL.md
**Read:** Bugbot, MMAR synthesizer, panel-review, mattpocock (opened); mhylle (first 5k chars); llm-council `secondary:`.

### 7. Only executed checks can approve; model opinion is advisory
**Used by:** Ouroboros `evaluate`; Bugbot Autofix (tests the fix in a VM); arXiv 2603.00539 (run the critic's proposed fix as a counterfactual).
**How it works:** Lint/build/test are the only stage that can grant approval; "acting verification" runs the result and captures real behavior. With no executed check, the state is `unverified`.
**Strengths:** The only pattern found that checks reality rather than the spec.
**Weaknesses:** Nothing found targets fixtures or test data specifically.
**Example:** https://github.com/Q00/ouroboros/blob/main/skills/evaluate/SKILL.md
**Read:** Ouroboros evaluate (opened); paper `secondary:` (abstract).

## Anti-Patterns

- **A model as the gate.** arXiv 2611.33639: no reviewer setting was a reliable gate; Opus 5.5 at high effort accepted 41% of wrong patches, stricter model families rejected 33% of correct ones.
- **More detailed "explain and fix" critic prompts** raised misjudgment of correct code (arXiv 2603.00539, abstract).
- **Same-context personas** give mostly cosmetic perspective shifts (mhylle, citypaul).

## Emerging Trends

- Tools measure quality by "resolved/merged by the user" (Bugbot 52%→76%; Google: 7.5% of reviewer comments resolved by an ML-suggested edit), which pushes them toward fewer, higher-confidence findings.
- Approval fatigue is the stated reason Claude Code made auto mode the default.

## Gaps

- No peer (superpowers, SuperClaude, mattpocock/skills, ouroboros, citypaul) has the full shape: classify obvious vs judgment, apply the obvious with a veto list, walk the rest one at a time.
- No source checks fixtures, test data or scenario assumptions against reality during review.
- No study of decision fatigue for review findings specifically; the evidence is about permission prompts.
- Not opened: Aider, OpenHands/SWE-agent, Sourcery, Copilot code review, CriticGPT body, Google paper body.

## Relevance to Us

- **Our auto-apply test measures the wrong thing.** Peers gate on "could this change intended behavior?" Ours gates mostly on size and on "adds a validator/mechanism," so clear multi-site fixes (spec 076 findings 12, 13, 15) and cheap required-field fixes (17, 19) become questions.
- **Our per-finding walkthrough is unique, and nobody else asks about everything.** Every peer either applies and offers the patch for veto, or emits a report. Our one-question-per-finding design is the outlier; superpowers and Ouroboros both stop for the user only on what's genuinely unclear or a preference.
- **Our rare-finding default is the opposite of peers'.** Peers hide low-value items (Claude Code) or just fix the cheap ones (superpowers' "simple fixes" tier). Ours recommends recording a limitation even when the fix is one word; that's more machinery (a ledger entry and a batch question) than the fix itself.
- **Our synthesis adds findings' weight rather than pruning.** Peers use agreement and refutation to cut before the human sees anything; ours keeps every finding valid by default and pushes each to the user.
- **Reality checks are a gap for everyone**, so a fixture-vs-reality check would be new ground rather than catching up.

## Recommendation

1. **Reclassify by behavior, not size.** A finding whose fix doesn't change what the design intends (fix a wrong docstring/verdict, make a field required, add the missing test, forward a method) is applied without asking, whatever its size. Ask only when the options lead to different behavior the user would care about, or the answer depends on a fact only the user has (Ouroboros' fact-vs-preference line).
2. **Show applied fixes as a veto list, not a silent count.** One message after applying: each finding, what was changed, one line. This is the peers' "veto the patch" surface and makes a looser auto-apply bar safe.
3. **For rare findings, compare fix cost to accept cost.** When the fix is smaller than the limitation note (a required field, one assertion), fix it. Keep "accept" as the default only for fixes that add real machinery, which is what #636 was protecting against.
4. **Prune before asking.** Consider a refute/validate pass (citypaul, MMAR, Bugbot) so weak findings are dropped rather than turned into questions.
5. **Reality check as a separate, optional step.** When the target includes fixtures or scenario data drawn from real sources, have one critic (or a non-critic check) compare them with the real sources. Nobody else does this, so treat it as an experiment.

Coverage caveat: the peer survey is solid; the research evidence is mostly abstracts, and decision-fatigue evidence comes from permission prompts, not findings.

## Sources

**Reference implementations**
- https://github.com/obra/superpowers — receiving/requesting code review: clarify-unclear-first, blocker→simple→complex order, set-aside list
- https://github.com/Q00/ouroboros — `interview` (fact vs preference, one at a time) and `evaluate` (executed checks only approve)
- https://github.com/citypaul/.dotfiles/blob/main/claude/.claude/skills/panel-review/SKILL.md — lens panel plus per-finding refuter
- https://github.com/prime-radiant-inc/parallel-adversarial-review — multi-model review, cross-critique, rule-based synthesizer
- https://github.com/mhylle/claude-skills-collection/blob/master/skills/adversarial-reviewer/SKILL.md — three isolated personas
- https://github.com/mattpocock/skills — two-axis code review, not merged
- https://github.com/SuperClaude-Org/SuperClaude_Framework — self-review checklist only
- https://github.com/karpathy/llm-council — answers, peer ranking, chairman synthesis (not opened)

**Documentation**
- https://docs.astral.sh/ruff/linter/ — safe vs unsafe fixes
- https://doc.rust-lang.org/stable/nightly-rustc/rustc_errors/enum.Applicability.html — applicability tiers
- https://eslint.org/docs/latest/use/core-concepts/glossary — fix vs suggestion (not opened)
- https://code.claude.com/docs/en/code-review-local — severity tiers, hidden nits, `--fix`
- https://docs.coderabbit.ai/finishing-touches/autofix — bulk fix as commit or stacked PR
- https://docs.github.com/en/code-security/how-tos/manage-security-alerts/manage-code-scanning-alerts/resolve-alerts — Copilot Autofix draft PRs
- https://docs.semgrep.dev/semgrep-code/triage-remediation/autofix — autofix on click (not opened)
- https://docs.pr-agent.ai/core-abilities/self_reflection/ — score-threshold gate, later removed

**Blog posts and papers**
- https://cursor.com/blog/building-bugbot — 8 passes, vote, validator
- https://cursor.com/blog/bugbot-autofix — autofix merge rates
- https://arxiv.org/html/2611.33639 — reviewer models are not reliable gates
- https://arxiv.org/abs/2603.00539 — critics over-report; counterfactual execution
- https://arxiv.org/html/2607.21997v2 — why agent review comments go unresolved
- https://arxiv.org/abs/2612.21585 — cost of auto-skipping approvals
- https://dl.acm.org/doi/10.1145/3639477.3639746 — Google ML-suggested edits (abstract only)
- https://claude.com/resources/articles/auto-mode-default-in-claude-code — approval fatigue
