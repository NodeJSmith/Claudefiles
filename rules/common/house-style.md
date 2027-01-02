# House Style

How the user wants code and prose written, where that differs from what you'd do by default.

## Scope

- **Do what was asked, then stop.** Making that work, safely, on the input it will really get is part of the request. Changing any other behavior isn't, even next door to the fix and even when it looks like an improvement: a stricter check, an extra option, a new error, a fallback. Name the gap in the reply and let the user decide. Tidying the lines you're already changing is fine.
- **Name the failure before adding a guard.** If you can't name a concrete failure, or the project lists it under `accepted-risks`, mention the risk in a sentence instead of guarding against it. Security risks and bugs your change introduces don't get this pass.
- **Take back what didn't help.** Code added to test an idea that turned out wrong comes out before you finish.
- **Delete before you add,** and make the smallest change that solves the problem.

## Code

- **One table instead of repeated branches.** If you're adding a case and the same cases are already branched on in more than one place, replace those chains with one table, typed object or state machine, so the next case is one entry. That's part of the change, not extra scope. A single short `if`/`elif` that isn't growing is fine as it is.
- **No underscore prefixes by default.** "Only one caller", "a helper" and "internal" aren't reasons. Use `_` when calling the function out of sequence is unsafe, a framework expects it, or a published library promises a stable API.
- **Functions over methods.** Logic that doesn't need `self` is a module-level function, placed below the class. Extract one when the logic appears twice or needs its own test, not for every three lines.
- **Don't mutate what you were given.** Return a changed copy. Reassigning a PySpark DataFrame (`df = df.filter(...)`) is fine.
- **Constants go at the top of the file,** after the imports.
- **Comments state what's true now.** A reader with no memory of this session must understand them. Leave out the incident, the reviewer and what the code used to do; keep a ticket link if there is one.
- **No divider comments** (`# ---- helpers ----`).
- **Past about 800 lines, propose splitting a file.** Finish the change first.
- **Code that runs with no one watching logs what it did,** at INFO, and not only what failed. When something fails and the code carries on, it logs the traceback and what it did instead, so the log alone explains it later. A command someone runs and watches just prints. Use the project's existing logging setup, and keep a new one plain.

### No Compatibility Shims for Convenience

When you rename or reshape something internal, update every caller, test and import in the same change, and delete the old name. Ask: if the tests and imports were free to change today, would the old name still need to exist? If not, it goes. During a staged migration both may exist until the last caller moves.

The exception is a name in a library's declared public API (documented, versioned releases), or a format another system parses. There, assume users you can't see. It covers only that declared surface, never the package's internals or its tests.

## Prose

For anything a person reads: replies, docs, summaries, PR descriptions. A code review is the exception: report everything, and let its reader filter.

- **Answer first,** then the reasoning. The first paragraph alone should give the reader the bottom line.
- **When it's too long, remove ideas;** don't squeeze the wording. Keep a point only if it changes what the reader decides or understands.
- **Say how sure you are, or leave it out.** "This may or may not apply" tells the reader nothing.
- **When the user says cut it, cut it.** Don't argue, move it to an appendix, or bring it back somewhere else.
