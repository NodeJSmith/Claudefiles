---
topic: "Testing whether always-loaded rule files change Claude's behavior"
date: 2027-01-01
status: Draft
---

# Prior Art: Testing Whether Rule Files Earn Their Place

## The Problem

About 45 global rule files (156 KB, measured at 56.5k tokens) load into every session and most subagents. Many were written for older models. Which ones still change what Claude does?

## How We Do It Today

No rule has been tested with and without. Past passes trimmed by judgment: #366 moved domain rules to on-demand references, #368 cut text restating defaults, #650 softened rules that push toward over-caution. The six reviewer agents skip the global rules since #777, after a blind replay showed about equal catches.

Measured 2027-01-01 on Claude Code 2.1.358:
- `claudeMdExcludes` in a run's settings removes chosen user rule files for that run only. It matched both the `~/.claude/rules/**` link paths and the repo target paths. Prompt size went from 58,935 to 2,391 tokens with all rules excluded.
- One weekly usage point was worth about $62 at list price (rough: $2,352 of transcript usage over 38 points).

## Patterns Found

### P1. Whole-file or grouped ablation on task success
- **Used by**: Gloaguen et al., Khatri, Zhang et al.
- **How it works**: same tasks with and without the file (or rule sets); grade by hidden tests.
- **Strengths**: objective grading; answers cost (+20% or more for context files in Gloaguen).
- **Weaknesses**: mostly null or underpowered; tens to hundreds of tasks needed; says nothing about conventions that tests don't check, which is what most personal rules are.
- **Example**: https://arxiv.org/abs/2602.11988
- **Read**: Gloaguen `arxiv.org/pdf/2602.11988` section 4; Khatri `arxiv.org/pdf/2607.27250` sections 3-4; Zhang `arxiv.org/pdf/2604.11088` sections 5-6.

### P2. Per-rule behavioral probe, with vs without, graded by code
- **Used by**: McMillan (one target rule), Claude Code plugin eval (mechanism), rulebench (but graded on task tests)
- **How it works**: a task that creates the occasion for the rule; a deterministic check for the behavior; a no-rule arm to get the default rate; a judge only where code cannot decide.
- **Strengths**: a large behavioral gap is detectable with very few runs. My arithmetic (two-sided Fisher exact, not from a source): a 0-of-n vs n-of-n split gives p=0.10 at n=3, 0.029 at n=4, 0.008 at n=5. The no-rule arm alone is a cheap filter: if the model already does the thing unprompted, the rule is a deletion candidate.
- **Weaknesses**: small n finds only large gaps. "5 of 5 without the rule" still allows a true failure rate up to about 45% (95% upper bound, my arithmetic); 10 of 10 allows about 26%; 30 of 30 about 10%. Short probes miss in-session decay (McMillan). Writing a scenario where the rule bites is the real labor. Results are per model, so they expire on upgrade.
- **Example**: McMillan's zero-baseline annotation, https://arxiv.org/abs/2605.10039
- **Read**: McMillan `arxiv.org/pdf/2605.10039`; `code.claude.com/docs/en/plugin-evals.md`; rulebench `src/runner.ts`, `src/workspace.ts`.

### P3. Transcript backtest (mine past sessions)
- **Used by**: claude-md-doctor
- **How it works**: matchers over local transcripts count when each rule had an occasion and whether it was obeyed; violations are tagged by cause (fresh context, late in session, after compaction, echoed then broken).
- **Strengths**: free apart from authoring matchers; real tasks; shows which rules never come up (candidates for a pointer) and which are broken (candidates for a hook or rewrite).
- **Weaknesses**: observational. Compliance with the rule loaded cannot show the rule caused it; the tool's own notes call high compliance on rules the model would follow anyway "compliant-but-coincidental". Zero opportunities can be a matcher or scope bug. Only mechanically checkable rules get counts. I opened no study validating this proxy against with/without runs `[no source found]`, and I did not run the tool.
- **Example**: https://github.com/agent-clinic/claude-md-doctor
- **Read**: `README.md`, `skills/claude-md-doctor/scripts/backtest.py`, `SKILL.md` lines 150-210, `docs/RESEARCH.md` lines 408-418 at 7492065.

### P4. Vendor heuristic pruning plus progressive disclosure
- **Used by**: Anthropic (Claude Code system prompt; `/doctor` for users)
- **How it works**: remove rules that compensate for older models, repeats, conflicts and the obvious; move situational material into skills or referenced files.
- **Strengths**: cheapest; vendor reports no measurable loss after removing over 80% of its own prompt.
- **Weaknesses**: their evals, their prompt; no per-rule evidence transfers to personal preferences, which a model cannot guess. No opened source measures whether rules behind a "read this when" pointer are actually read `[no source found]` (Khatri's SELECTIVE arm measured correctness only, confounded).
- **Example**: https://claude.dev/blog/the-new-rules-of-context-engineering-for-claude-5-generation-models/
- **Read**: the blog post.

### P5. No measurement: delete, then re-add on failure
- **Used by**: Boris Cherny (as reported by others); several bloggers
- **How it works**: at a model upgrade (or every few months) delete CLAUDE.md, skills and hooks; add a line back only when the model stumbles, ideally repeatedly.
- **Strengths**: no eval cost; the surviving rules each have an observed failure behind them.
- **Weaknesses**: only catches failures a person notices; silent violations (a skipped check, a wrong calendar) go unseen. One search result (Clint Johnson) recommends turning safety and domain rules into hooks or tests before deleting.
- **Example**: https://www.claudehack.com/hacks/ablate-claude-md-after-model-upgrades
- **Read**: secondary: search-result excerpts only, pages not opened. The Cherny quote is unverified at the primary source. Excerpts: claudehack.com (above), https://www.clint-johnson.com/articles/delete-claude-md-after-model-upgrade, https://guides.tenfoldmarketing.com/delete-your-claude-md


### P6. Small personal with/without tests
- **Used by**: Loop Notes, FlowHunt
- **How it works**: Loop Notes ran one-line checkable rules in a fresh repo, 57 runs on Sonnet 5.5: followed 45 of 45 with the rule, while 11 of 12 no-rule controls went the other way. FlowHunt ran one real issue 13 times on Opus 5.5 under seven setups with two blind reviews each: a 33 KB CLAUDE.md scored the same 2.0 blocker/major findings per review as no file; a 5.5 KB file scored 1.0.
- **Strengths**: closest to our situation and model family.
- **Weaknesses**: one to five runs per arm; Loop Notes rules were single-turn and arbitrary by design; FlowHunt is one issue in one repo.
- **Example**: https://loopnotes.dev/claude-code-claude-md-rules-test/ and https://www.flowhunt.io/blog/claude-md-ab-test-ai-coding-agent-instructions/
- **Read**: text of both pages as returned by exa-search.

## Anti-Patterns

- **Verdicts from a ceiling-bound metric.** In rulebench the baseline passed 146 of 150 (failures in only 2 of 30 tasks), and all four "effective" rules are 150 of 150, so each verdict rests on 4 runs. By two-sided Fisher exact that split is p about 0.12 (my computation), although the bootstrap CI excludes zero, with 19 rules tested and no correction. Read: `LEADERBOARD.md`, `results/phase2a-codex.jsonl`, `src/stats.ts`.
- **Grading something other than the rule.** rulebench's pass is the task's test command (`src/evaluate.ts`, `src/runner.ts`), so "never skip git hooks" and "run tests before commit" were not graded on hooks or commits, and `typescript-no-any` ran on JavaScript fixtures (501 `.js` files under `tasks/`, no `.ts`). Its "placebo" does not mean the rule has no effect on behavior.
- **Calling a rule "inert" or "placebo" from absence.** No effect detected at small n, or zero opportunities in transcripts, is not evidence the rule is useless.
- **Trusting one low-n run.** Three vs six trials moved a condition by up to 16.7 points (Pasha et al.).


## Emerging Trends

- With/without ablation is becoming a built-in feature (`claude plugin eval`).
- Small community tools backtest CLAUDE.md against session logs. Search also surfaced housebroken, misfire, rulenudge and rulediff (leads only, not opened).


## Gaps

- **Whether asking the model what it would do predicts what it does.** Searched; found candidate papers but did not open them within the page budget, so no claim either way: https://arxiv.org/abs/2609.09899 and https://aclanthology.org/2026.emnlp-main.522.pdf. Treat self-report as an unvalidated filter until one of these is read or it is checked against a few with/without runs.
- **Cursor and OpenAI pruning guidance.** Not retrieved: my one vendor-guidance search returned Anthropic and blog results, and I ran no separate Cursor/OpenAI search.
- **Anthropic's prompting best-practices and Claude Code best-practices pages.** Surfaced in search, not opened. claude-md-doctor `docs/RESEARCH.md:206` quotes a deletion test ("Would removing this cause Claude to make mistakes? If not, cut it.") attributed to the latter (secondary).
- **Interaction between rules** (whether leave-one-out on 45 overlapping files misses redundancy pairs): no opened source gives a method beyond Zhang et al.'s pairwise analysis, whose results I did not read in detail.

## Relevance to Us

Facts and preferences Claude can't guess (which calendar, which repos need PRs) don't need a usefulness test, only a decision on whether they must always be loaded. General engineering advice is where a rule may restate what the model already does. That is 19 files, about 49 KB.

## Recommendation

Test the general-advice files with `claudeMdExcludes`, on tasks where the advice could be missed, graded on the specific behavior and not on task success. Run without the rules first: behavior that already happens marks a deletion candidate. Only what fails goes on to a with-rule run. Follow with a few real tasks, whole group on against off, reviewed blind. Then delete, and re-add a rule when a real failure shows the need. Small samples only reveal large effects, so the result is "no visible benefit", never "proven useless".

## Sources

### 1. Gloaguen et al. (ETH), "Evaluating AGENTS.md", v3
- URL: https://arxiv.org/abs/2602.11988 | paper | **Opened** yes (full text, sections read selectively)
- Takeaway: 138 CTXBench tasks from 12 repos plus SWE-bench; none / LLM-generated / developer-written file; four agent-model pairs (incl. Claude Code with Sonnet 4.5). LLM-generated files: success -0.5% (SWE-bench, p=0.87) and -2% (CTXBench, p=0.37), cost +20% and +23%. Developer files: +2.4% vs none (p=0.21), cost up to +19%; they did not improve Claude Code. Instructions are followed: a tool named in the file is used 2.5 times per instance on average vs under 0.05 when not named.
- Relevance: a rule being followed and a rule being useful are separate questions. Whole files, not single rules.

### 2. Khatri, "Do Context Files Help Coding Agents?"
- URL: https://arxiv.org/abs/2607.27250 | paper, single independent author | **Opened** yes
- Takeaway: none / full AGENTS.md / on-demand wiki files; 17 tasks, 3 repos, 3 repeats, 288 evaluated runs; Claude Sonnet 4.6 and Codex gpt-5.5. Claude pairwise differences <=2.3pp, Codex <=5.9pp. Power analysis: at n=17 tasks and 3 repeats, even a 30pp effect is caught only 57% of the time; 10pp at 80% power needs about 120-200 tasks; "task-level variance dominates: scaling requires more tasks, not more repeats."
- Relevance: the only opened test of the "move behind a pointer" option (SELECTIVE). No difference in correctness, but confounded: for two of three repos the wiki was about 10x and 18x larger than the AGENTS.md.

### 3. Zhang et al., "Guardrails Beat Guidance", v2
- URL: https://arxiv.org/abs/2604.11088 | paper | **Opened** yes
- Takeaway: Claude Code with Opus 4.6, 58 "discriminative" SWE-bench tasks (baseline solved 1 or 2 of 3 times) screened from 500; over 5,000 runs, about $2,000. Rule files gave +6.9 to +13.8pp over no rules, but random and wrong-domain files did as well as curated ones. 0 to 50 rules: no degradation. Leave-one-out over 18 rules (35 tasks, 5pp threshold): 3 helpful (all "do not X"), 4 harmful (all "do X"), 11 inert. Only one rule reached p<0.05 (p=.016) and the authors say it would not survive multiple-comparison correction. Baseline retest reliability 88.2%.
- Relevance: the closest thing to per-rule leave-one-out on Claude. It shows how weak per-rule conclusions are even at about $2,000. The polarity result is suggestive only (threshold-free test p about 0.13).

### 4. McMillan, "Instruction Adherence in Coding Agent Configuration Files"
- URL: https://arxiv.org/abs/2605.10039 | paper | **Opened** yes (abstract, intro, results lines)
- Takeaway: 1,650 Claude Code sessions, 16,050 function-level observations, mostly Sonnet 4.6. One trivial target rule (`// @tracked` annotation), graded by AST parser; no-config baseline showed 0 emissions in 1,669 observations. File size 25-500 lines, position, split files and a contradicting instruction: no detectable effect. Compliance was about 60-68% by condition, varied from 45.1% to 84.4% by task, and each further function generated in a session lowered compliance odds about 5.6% (post-hoc finding, non-monotonic).
- Relevance: a one-shot, short probe will overstate adherence compared with long sessions. Trimming file length alone is not shown to raise compliance in this range (156 KB is likely above the tested range; no claim either way).

### 5. Jaroslawicz et al., IFScale
- URL: https://arxiv.org/abs/2507.11538 | paper | **Opened** yes
- Takeaway: 10-500 simultaneous "include this keyword" instructions, 20 models, 5 seeds per density. Best frontier models reach 68% at 500. Reasoning models hold near-perfect to about 150 then decay; others decay linearly or exponentially. Earlier-instruction bias peaks around 150-200 instructions.
- Relevance: weak for this decision. Keyword inclusion is not behavioral rules, and the models are from mid-2025.

### 6. Pasha et al., "What Makes an Agent Skill Effective?"
- URL: https://arxiv.org/abs/2612.12725 | paper | **Opened** yes
- Takeaway: leave-one-out over 4 skill sections plus a no-skill arm; Haiku 4.5 and Sonnet 5; 24 tasks, 6 trials, 1,728 runs. Removing one section moved pass rate at most 6.9 points; resolving that needs about 37 instances. Trials 1-3 vs 4-6 differed by up to 16.7 points. Trajectory measures (step of first edit to target file) did separate sections (p<0.001 for removing the procedure). Weaker model with a skill beat the stronger model without (88.9% vs 80.6%).
- Relevance: measure a behavior in the trace, not pass/fail. Results depend on model tier.

### 7. Claude Code docs, `claude plugin eval`
- URL: https://code.claude.com/docs/en/plugin-evals (`.md` fetched) | vendor docs | **Opened** yes
- Takeaway: with-vs-without arms, 3 runs per arm by default; graders `regex`, `tool_used`, `tool_order`, `file_exists` (free) and `llm`/`baseline` (judge, pass on 2 of 3 votes); `--ablation none`, `--max-cost-usd`, `--model`, `--judge-model`, `--concurrency`. Requires v2.1.269+. Runs are isolated: user `CLAUDE.md` files, memory, hooks and settings do not load, and no project `CLAUDE.md` or `.claude/` loads either. `context.history_file` resumes a recorded transcript; cases take `append_system_prompt`.
- Relevance: it cannot ablate `~/.claude/rules` as they sit. My inference, not documented: a rule would have to be packaged into a throwaway plugin (e.g. injected by a hook or skill), or supplied via `append_system_prompt` in two suites run with `--ablation none`. A rule placed that way is also not delivered the same way as a rules file.

### 8. Shihipar (Anthropic), "The new rules of context engineering for Claude 5 generation models" (2026-07-24)
- URL: https://claude.dev/blog/the-new-rules-of-context-engineering-for-claude-5-generation-models/ | vendor blog | **Opened** yes
- Takeaway: over 80% of Claude Code's system prompt removed for Opus 5 / Fable 5 "with no measurable loss on our coding evaluations". Advice: replace hard rules with judgment; remove repeats and examples; resolve conflicting instructions; keep CLAUDE.md lightweight with tokens on gotchas; don't state what the model can see in the repo; use progressive disclosure (skills, a tree of files). `/doctor` (`claude doctor`) is offered to rightsize skills and CLAUDE.md.
- Relevance: direct guidance for delete/trim/pointer. It reports no per-rule method and no numbers beyond the 80%.

### 9. rulebench (treestar84)
- URL: https://github.com/treestar84/rulebench @ 72d0201 | individual's repo | **Opened** yes (cloned)
- Takeaway: per-rule add-one-in with a length-matched filler control; 19 rules, 30 tasks, 5 reps, gpt-5.5 via Codex, 6,150 runs; bootstrap 95% CI. Published result: 4 rules "effective" (+2.7pp), 15 "placebo".
- Relevance: a good harness shape and a clear cautionary case (see Anti-Patterns).

### 10. claude-md-doctor (agent-clinic)
- URL: https://github.com/agent-clinic/claude-md-doctor @ 7492065 | small open-source skill, Python stdlib | **Opened** yes (cloned; README, `backtest.py`, SKILL.md and RESEARCH.md excerpts)
- Takeaway: splits CLAUDE.md and `.claude/rules/*.md` into rules, writes regex/ordering matchers, replays them over `~/.claude/projects` transcripts; per rule: opportunities, compliance, verdict (healthy / ignored / mixed / inert). Matcher hits must be sample-checked by a model. `inert` with zero fires needs a negative control because it can mean a wrong scope. Rules are scored only from their git-dated introduction.
- Relevance: the nearest existing tool to the user's need, at near-zero model cost.

