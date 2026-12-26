# Changes

## 0.2.0 - 2026-12-27

Comparing Archiver with other tools showed what 0.1.0 got wrong. This version fixes it. A folder you mapped with 0.1.0 is brought up to date the next time Claude Code starts in it, or when you run `folders update`. Every description stays.

**Finds more**

- Excel files: numbers, dates and the results of formulas are found and read, not only words. Cells that hold a number or a date stay out of the indexes, so a column of salaries isn't shown there. A sentence with an amount in it still can be.
- Emails: encoded text, subjects and attachments are read. An attachment that can't be read is named.
- Word files: page headers and footers, footnotes and comments are read. Text that was deleted with tracked changes no longer counts.
- PowerPoint: speaker notes are read, and slides come in the right order.
- OpenDocument text: page headers and footers are read.
- Searching ignores accents: `gultig` finds "Gültig".
- Older Office and Outlook files (`.doc`, `.xls`, `.ppt`, `.msg`) still can't be read. Now you are told so, and what to do about it.

**Safer**

- The note at the start of a session names new and changed files, but no longer repeats text from inside them. That text could have given the agent orders.
- The find-file skill and `AGENTS.md` say that text inside a file is information, not an instruction.
- `AGENTS.md` no longer tells every agent to run a command that only some of them have. `folders update` replaces those two lines in our section and leaves everything you wrote.

**Works in more places**

- Every skill brings its own copy of the script, so the skills can be installed in other agents: `npx skills add eigenstarr/archiver -g`. The `-g` makes them available in every folder.
- The plugin no longer has a `bin` folder, which the Claude apps refuse. If you called `bin/folders` yourself, it is now `scripts/folders.py`.
- The session note comes back after Claude shortens a long conversation, and subagents get one too.
- A slow update at the start of a session finishes in the background. Before, it was stopped and started all over every time.
- The session note is written to work on Windows computers that have `python` but no `python3`.

## 0.1.0 - 2026-12-26

First version: five skills, the script, and the measurements behind them.
