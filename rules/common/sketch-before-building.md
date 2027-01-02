# Sketch Before Building

An issue, a parent design, or a research brief settles *what* to build. It rarely settles the decisions underneath: data shape, API and module boundaries, edge-case behavior, test strategy. When code gets written straight from one of those, the agent makes those decisions silently as it goes, and the user first sees them in review, after they are expensive to change.

So before writing code for a change, ask whether it leaves a decision the user would want a say in: one that is hard to reverse, would surprise them in review, or isn't dictated by the codebase's existing conventions. Choices you can make from conventions are not open decisions, and answers the user already gave in conversation count as settled.

When there are open decisions, the kind of decision picks the path:

- **Decide inline, then build** when they're independent calls: no answer changes another's options, each stays local, and each is cheap to reverse. Lay each one out in a `SendUserMessage` with its options, your recommendation, and what peers do, ask them together (one `AskUserQuestion` call holds four), then build in the same session. For what peers do, check the repo's `peers` frontmatter or do a quick prior-art lookup; if that turns up nothing, say "peers: unknown" next to the recommendation.
- **Propose `/mine-sketch`** when the decisions interact, when the change reshapes data or a module boundary, when something new has no natural home in the current structure, or when a choice is hard to reverse. More than four questions isn't a reason by itself: if they're independent and cheap to reverse, use one artifact page (`interaction.md`, Many Decisions at Once). Sketch puts each decision in a ledger, has the user ratify it, and challenges the result before any code exists.

A repo whose CLAUDE.md `audience` frontmatter names a personal tool (`personal tool`, `self-hosted personal tool`; see `${CLAUDE_CONFIG_DIR:-~/.claude}/references/common/project-context.md`) narrows the sketch triggers above. The user is its only consumer, so reshaping data or a module boundary, or adding something with no natural home, costs a quick fix later, not a rewrite, and stays on the inline path. Sketch still wins there when a decision changes something another system parses (a wire format, a stored schema, a file another tool reads), or when the questions interact.

If asking inline turns up new decisions, or the questions start depending on each other's answers, stop and offer sketch instead. Don't keep going inline into what has become a sketch without its challenge.

This needs to come to mind on its own. The failure is rarely deciding to skip the questions; it is never thinking of them while a deep dive or plan rolls into code. A skill menu offering "Build it" doesn't settle the question either: when the change has open decisions, the menu should offer the inline path or sketch too.

Build directly when the user asked for that, when the change is mechanical or a bug fix with a known cause, when the run is unattended with no one to ratify a ledger or answer inline questions, or when you are already building from a ratified ledger.
