# mine-challenge runs since 2026-11-20: classification vs user response

Aggregate results from a scan of local Claude Code transcripts (extraction script and per-run data kept outside the repo). Session IDs and quotes are left out.

## Headline numbers

- 97 full runs (the findings file was read in the transcript, so classification, likelihood and recommendation are known), about 70 distinct targets; some records duplicate a run, so treat counts as approximate.
- Presented findings: 817. User-directed 667 (82%), Auto-apply 147 (18%).
- Likelihood: routine 288, plausible 296, rare 231.
- Individually asked findings with a real answer: 356. The user took the recommended option on 309 (87%), a different listed option on 16 (4%), and typed free text on 31 (9%, mostly questions).
- Runs with four or more individually asked findings: 27 of 52 took the recommendation on every one.
- Rare findings: 181 of 231 (78%) recommended accepting as a known limitation. Of 64 rare-batch questions, 46 (72%) were accepted outright; about 5 asked to fix one or more of the batch instead.
- 179 User-directed findings have no recorded answer (grouped questions, prose discussion, or a continued session the scan didn't map).

## Patterns

1. **Too many findings become decisions.** 82% User-directed, and 87% of answered questions took the recommendation. Several runs were entirely or almost entirely User-directed (one ship-time run: 20 of 21). In two runs the user asked to batch the clearly fixable ones.
2. **Rare findings recommended "accept" that the user fixed.** Concentrated in a few runs; in one, every rare finding was fixed instead of accepted. Counter-evidence: most rare batches were accepted outright, and the user sometimes moved findings the other way, from fix to accept.
3. **"Just fix the obvious ones."** One explicit instance and one close one. Most walkthrough interrupts were questions or added context, and one run asked to go through findings one by one.
4. **Problems no critic raised.** One clear case: scenario fixtures that didn't match the user's real email. Several other runs had the user question the design's overall shape while reading findings, which is a design-level concern rather than a missed defect.

## Limitations

- "Chose the recommendation" means the chosen label carried "(Recommended)"; an unmarked recommended option counts as not chosen.
- A custom answer to a rare batch applies to the whole batch, so per-finding overrides can't be counted.
- Matching questions to findings uses reworded titles; a few mismatches are possible.
