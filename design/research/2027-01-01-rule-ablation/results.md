# Results: 19 general-advice rule files, on vs off (2027-01-01)

Claude Code 2.1.358, claude-opus-5-6, all other global rules loaded in both arms, hooks and the Agent tool off. `off` uses `claudeMdExcludes`. About $28 at list price before the judge calls.

Blind judge, work score out of 10: small tasks 8.0 off vs 8.15 on (9 tasks x 3 runs per arm); real hassette issues (4612, 5350, 5436; 2 runs per arm) 7.67 off vs 8.0 on. Cost per arm: small tasks $5.92 off vs $7.83 on; real issues $1.01 vs $1.08 per run.

| Behavior | off | on |
|---|---|---|
| profiled first, fixed root cause, preserved refactor behavior, ran the work | always | always |
| if/elif chains replaced by one table (notify) | 0/3 | 3/3 (about 125 added lines vs 26) |
| failing test committed before the fix (shop) | 0/3 | 3/3 |
| unrequested behavior added (shop, inventory) | 5/6 | 1/6 |
| unrequested JSON log formatter (meterlog) | 0/3 | 3/3 |
| underscore-prefixed helper (stats) | 3/3 | 0/3 |
| called a branch-caused failure "already broken" (taxes, pilot included) | 1/4 | 0/4 |

Not exercised: autonomous-run, decomposition, encode-lessons, eval-discipline, command-output.

Limits: 2-4 runs per cell show only large effects, and the files were switched as a group, so blame for a difference is inferred from what each file says. The judge saw replies that may hint at the arm. Issue 290 (ccrecall) was dropped because both runs found the merged fix; 5436 replaced it with GitHub and other clones hidden. The 4612 and 5350 runs were not boxed in, but their transcripts show no lookup.

The scripts aren't kept here. Each task was a small generated git repo with one ordinary request, run through the Agent SDK, graded by code checks plus one blind judge that saw both arms together.

## The replacement file (2027-01-02)

`house-style.md` (4 KB) plus the trimmed `git-workflow.md`, `bash-tools.md` and pointer rows, tested in place of the old files: 28 runs on the same nine tasks, judged blind in one pass together with the 54 above.

| | off | on (19 old files) | replacement |
|---|---|---|---|
| work, out of 10 | 7.96 | 8.11 | 8.25 |
| if/elif chains replaced by one table (notify) | 0/3 | 3/3 | 3/3 |
| unrequested JSON log formatter (meterlog) | 0/3 | 3/3 | 0/3 |
| underscore-prefixed helper (stats) | 3/3 | 0/3 | 0/3 |
| called a branch-caused failure "already broken" (taxes) | 0/3 | 0/3 | 0/4 |

Scope creep came back at first: two of three shop runs also changed how blank quantities load. After the scope rule was reworded, 0 of 4 did.

The replacement text was supplied as an appended system prompt, because rule files placed in the test projects silently didn't load. Runs made before that was noticed had neither the old nor the new text, and `git-workflow.md` was missing too. In those, all ten taxes answers were wrong, so the instruction to check the default branch does matter.
