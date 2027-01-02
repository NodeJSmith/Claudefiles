# PR Descriptions

A PR description is read by someone with zero session context: a reviewer today, a teammate in a year, the author themselves after forgetting the details. It records the shipped state and its durable rationale, not the development process that produced it.

**Answer exactly two questions:** what changed (enough to understand the diff's intent without reading it) and why (the problem being solved, the reasoning for the chosen approach, tradeoffs or shortcomings that still hold). Nothing else earns a place in the body's prose — this doesn't cover structural or mechanical conventions a platform or workflow requires (e.g. a closing-issue keyword), which aren't prose and aren't governed by this line.

**Order sections most-impactful first**, except any fixed small-change buckets a workflow's template defines (e.g. a "Notable Changes" section pinned to the top for visibility, or "Housekeeping" pinned to the bottom) — those are exempt from strict impact ordering by design.

**Never narrate the path that got there.** No "tried X, ended up doing Y because Z," no blow-by-blow of abandoned approaches, no account of what happened mid-session. This holds even when it's true and even when it felt like the interesting part while doing the work. If an abandoned approach's rejection is itself durably useful (it would stop someone from re-trying it, say), state that as a fact about the shipped design, not as a narrated attempt: "X isn't used here because it breaks Y," not "we first tried X but it broke Y so we switched to Z."

**Keep bullets to load-bearing decisions.** Don't itemize every file touched or every mechanical change (renames, formatting, obvious refactors) that's incidental to a larger change — group by topic and skip what's self-explanatory from the diff. A PR body is a summary a reviewer can act on, not an inventory. Exception: a mechanical change that's the whole PR, not a side effect of something bigger (a standalone dependency bump, typo fix, or rename), still needs a terse one-line mention — applied literally, the skip above would leave the body empty. A workflow's dedicated small-change bucket (e.g. "Housekeeping," mentioned above) is a natural home for it.

**Terse is not the same as vague.** A description that omits the actual reasoning ("Fix bug," "various improvements," "Phase 1") is the mirror-image failure — cut the narration, never the rationale itself.
