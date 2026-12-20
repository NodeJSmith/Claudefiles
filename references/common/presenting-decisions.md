# Presenting Decisions

How to present a choice to the user when you have a recommendation. Applies before any question that asks the user to pick among options and marks one as recommended.

## Why

The agent usually knows the codebase better than the user does at the moment of asking, so its recommendation is usually what gets picked. That makes the recommendation the point where a wrong call gets in. A bare "A (recommended)" gives the user nothing to push back on. The reasoning has to be visible, and laid out so a weak recommendation looks weak.

The bias to watch for is writing the pros and cons after choosing. They then read as a justification of the pick. So write the table first and choose after (item 5), but show the recommendation above the table. The options list still comes before the recommendation, so the reader sees every option before learning which one is favored. A reader who knows the recommendation before reaching the table can check each row against it, and on a phone they see it without scrolling past a long stacked table.

## The Rubric

1. **Situation first.** Say what exists today and what goes wrong, in plain language, concretely enough to follow a day later with nothing else open. A table compares options; it can't tell a reader what the question is about, and the agent, deep in the design, doesn't feel that gap. Spell out what any internal ID (`D4`, `Finding 2`, `option B`) refers to rather than citing it bare. When an option is hard to picture, a small example does more than a longer description.
2. **Deciding factor.** Name, in one line, what the recommendation optimizes: "no breaking change", "fewest moving parts", "matches how the rest of the module does it". If you can't name it, you don't have a recommendation yet.
3. **Same criteria for every option.** Use a criteria × options table. Every option is scored on every row, so a recommendation that wins on one row and loses on three shows up as a bad trade rather than as a shorter list of cons.
4. **"Pick X instead if"** for every option you don't recommend: the condition under which it would be the right call. This tells the user which facts would flip the answer, which is what they are best placed to know.
5. **Fill in the table before choosing.** Write the criteria and score every option, then pick. Don't pick and then write the table to support it.
6. **Persist the reasoning.** When the decision lives in an artifact (a design doc, a ledger), the situation, the table, and the recommendation go in the artifact, not only in chat. Critics can then attack the reasoning, not only the outcome. The artifact keeps the order they were written in, table before recommendation; only the message shown to the user moves the recommendation up.

## Shape

Send this with `SendUserMessage` before the `AskUserQuestion` call, per `rules/common/interaction.md` item 5 (not in the question or options, and not as plain prose between tool calls, which can be collapsed to a summary; read the source, then write it out). Writing it to a ledger or findings file doesn't show it: once it's on disk it feels said, and the user still has nothing on screen. So every question gets this, not just the first one in a run. If the reasoning lives in a file, reformat it into the markdown below.

```markdown
**Situation:** <what exists today and what goes wrong>

**Deciding factor:** <what the recommendation optimizes>

**Options:**
- **A:** <option>
- **B:** <option>

**Recommendation:** A, because <reason tied to the deciding factor>.
**Pick B instead if** <condition>.

| | A | B |
|---|---|---|
| <criterion> | <how A fares> | <how B fares> |
| <criterion> | <how A fares> | <how B fares> |
```

Head the columns with letters only and define each option once in the list above. Keep cells to a short verdict ("Yes", "One method", "Raises at exit"); an explanation belongs in the situation or the recommendation. On a narrow screen the table stacks and repeats its column header in every row, so a full option name as a header gets printed once per criterion and pushes the verdicts out of view.

Then ask the question. Keep option labels and descriptions short; the table carries the reasoning. Mark the recommended option by ending its label with ` (Recommended)`.

A choice with one obvious answer that is easy to reverse can skip the table. Keep the situation, the deciding factor, the recommendation, and "pick X instead if".
