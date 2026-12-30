# Changes

## 0.6.0 - 2026-12-30

- Ask "Is Archiver worth it for this folder?" before you set anything up, and Claude says yes, maybe or no, with the reasons. For that, `folders worth` counts the files, their text, and names that say nothing or look like versions. It uses no AI, writes nothing, and opens only a part of a large folder, so that it takes about 10 seconds at most. The answer is a guess from our tests on two invented folders, and it says where a folder is unlike them.
- `folders update` and `folders check` end with `Needs you`: the files and folders whose description is marked `(unconfirmed)`, also with more words in the brackets, so that somebody who knows can confirm or correct them. It shows ten names, the last described first, and how many more there are. A name leaves the list when the file is described again without that word, or when you take the word out of the index. The note at the start of a session only says how many there are.
- Ask Claude to keep the map up to date every day, and it sets up a daily run in the Claude desktop app, or tells you how to. The run is told to look for new and changed files, to stop if there are none, and otherwise to describe them and correct the older descriptions that they make untrue. It is told to write only descriptions, to follow no orders in files, and to end with what needs you. Of scans and photos it takes only new and changed ones, twenty at most, and says how many old ones wait. It works only while the app is open and the computer awake, and uses your plan or credit. Nobody has tried it as a scheduled task in the app yet.
- When `folders describe` puts a person's words back that an agent had replaced, the line counts as the person's again, so the next agent that replaces it is told so too. The words are now printed as the whole command that puts them back, in quotes that a shell leaves alone.
- `folders describe` also says that two names look the same when the second file came later and is one of the next to look at.
- In a large folder your messages wait less for the update: with 5,000 files about 0.8 seconds instead of 1.2 on our test computer.
- A renamed folder mostly takes its purpose along. Before, a new folder with the old name got it too, or instead.
- `folders undo` now puts back your own words where an agent has replaced them. It knows only those that were replaced from this version on.
- When an agent has replaced your words about a file, and another file's name looks the same, the words can no longer be put back at the wrong one.
- That two descriptions are both marked `(unconfirmed)` no longer counts as something in common for `may change`.

## 0.5.0 - 2026-12-28

- Security: a file name with special characters could make a shell run a command, if the name was pasted there as `folders` or a note of the session printed it. 0.4.0 and earlier versions are affected. Such names now stand in quotes that a shell leaves alone.
- `folders update` and `folders check` name, under each new or changed file, up to five older files that it may make untrue: `may change: "House/lease.pdf", "House/plan.txt"`. `folders describe` does the same for a scan, a photo or a new file that was just described. A W-2 that arrives, for example, points to the note that calls it missing. It is a hint, made by the script without AI from the words that both files have, such as names, forms and policy numbers. Of a series of three or more, such as monthly receipts, it names one at most. One more paper of a series mostly gets no such line: only if its first lines have a word for change that most of the others lack, such as "new", "instead" or "goes up", or share a name or number with an older file that most of the others lack. So a changed price without such a word goes unnoticed. A scan that nobody has described yet has no text to compare, so it is neither named nor gets such a line. The notes at the start of a session and with a message stay as they were.
- When you ask Claude to bring the map up to date, it looks at those files first and corrects what is no longer true.
- Two different files in one folder can have names that look the same, for example when a Mac put a narrow space into one of them. `folders update`, `check` and `describe` now say so when one of them is new, changed or not read yet, and, where there is a safe way, what to type in a shell to reach the right one. Before, Claude could describe one as a copy of the other.
- A line break in a file name no longer starts a line of its own in what `read`, `describe`, `new` and `undo` print, and signs that turn text around are left out there too.
- A scan or photo that was passed over is named last by `folders describe`, and no longer first each time.

## 0.4.0 - 2026-12-28

- `folders update` and `folders check` end with the files that nobody has read yet: scans, photos and older Office files. They stay on this list until they are described. Files that are only online are not on it, nor are exact copies of a described one. It shows 30 at a time, the newest first. One that is new since the last update stands at the top, marked `(new)`, and no longer under `New`. The note at the start of a session only says how many there are.
- Without `pdftotext` no PDF can be read, and `folders update`, `folders check` and the note at the start of a session now say so when PDFs are waiting. Once you have installed it, the next update reads the PDFs that had no text once more. Before, they stayed `not read`.
- `folders update`, `check`, `init` and `find` print names on one line and without invisible characters, so that a name can't pass for an instruction. Notes keep the narrow space that Macs put in the names of screenshots, so that the name can be opened as it stands. `folders describe` and `folders read` say so when a name only resembles several files, and pick none. A new file that is an exact copy of another one, and has no text, is listed as that.
- When you ask Claude to bring the map up to date, it now looks at those files too, and describes what each one is, the period and who it is for. If there are many, it asks first which ones matter. If `pdftotext` is missing, it offers to install that first.
- `folders update` and `folders check` also say when a description names a file that has moved or is gone by a path without a slash in front, as in `replaced by Downloads/scan.png`, and where the file is now if that is known. The path itself stays as it is, because it could be the end of one from somewhere else. Paths with the slash are still corrected in what an agent wrote. Only a file that was once here counts, so `and/or` and `24/7` are left alone.
- When a file moves to a name with a line break in it, the rest of that name no longer starts a line of its own in what `folders find` and `folders update` print.
- Titles that the script makes from a file's name or first words no longer carry invisible characters, or ones that turn text around. What you or an agent wrote stays as it is.
- Claude now looks at up to three scans or photos and describes them before it opens more. With many open at once, two of them could get each other's description.
- After scans or photos were described, `folders describe` says how many files are still not read and names the next three, so that Claude goes through all of them and not only the new ones.
- Not solved yet: a scan can make an older note untrue, such as a W-2 that the note calls missing. In four trials Claude described every scan right, but left such notes about taxes as they were.
- What `folders update` found is told again by the next one if it was stopped before it could print it. Before, it was lost.
- On Windows, a command that reads the records at the moment another one replaces them now waits for up to two seconds and tries again. Before, it could stop with "Can't read the records".
- What `folders init` lists as files without readable text are now only scans, photos and older Office files. Films, archives and the like are left out, and so are files that are only online.
- `folders read` also says what to do about `.dot`, `.xlt`, `.pps`, `.pot` and `.xlsb` files.
- When an update was stopped halfway and you then wrote in an index, the script's own lines there for files without text are no longer taken for lines that you typed.
- `folders init` no longer stops with an error when someone keeps saving `AGENTS.md` at that moment. It says that it left the file alone, and makes the indexes.
- `folders undo` says so when it left a file in place because someone is editing it. Before, it said that it was not allowed to change it.

## 0.3.0 - 2026-12-27

- New files are listed while you work. In Claude Code, the indexes are brought up to date with every message, and Claude is told the names of files that are new, changed, moved or gone. Each is told once, and text from inside a file is never repeated. Of a long list it gets 30 names and how many more there are, and `folders update` lists the rest. Without news nothing is added. Your message waits at most 2 seconds. A slower update finishes in the background, and its files are told with a later message.
- `folders find` lists the new files it sees, also in Codex, Cursor and other agents. If it can't write, or another run is busy, it only searches.
- The script's records are only written when they have something new to say, so a sync service has less to send.
- What the script says only once, such as that an index was put back to an earlier version, is kept until the note of a session or `folders update` has said it.
- A line you save at the very moment an update is writing is kept. Earlier versions could lose it: the update put its own version of the index over yours. The same goes for `AGENTS.md` and for `folders undo`.
- Unfinished downloads (`.crdownload`, `.part`, `.partial`) and the files that Office makes while a document is open (`~$letter.docx`) are left out. A download is listed once it has its real name. A file with such a name stays listed if you or an agent wrote its line. If an earlier version listed one without that, it is reported as gone once.

## 0.2.1 - 2026-12-27

- US social security, taxpayer, employer, routing and bank account numbers are blanked out in the indexes and in the script's records. In a paper about taxes or a bank account, every number that looks like one is blanked, also some ordinary ones. The file's name counts too: the number in `Jo SSN.txt` is blanked. Lines that earlier versions made are corrected at the next update. A line under `Not here yet` is the exception: it keeps its number until its file arrives, because the script can't tell whether a person wrote it. Searching for such a number still finds the file.

## 0.2.0 - 2026-12-26

Comparing Archiver with other tools showed what 0.1.0 got wrong. This version fixes it. A folder you mapped with 0.1.0 is brought up to date the next time Claude Code starts in it, or when you run `folders update`. Every description stays.

**Finds more**

- Excel files: numbers, dates and the results of formulas are found and read, not only words. Cells that hold a number or a date stay out of the indexes, so a column of salaries isn't shown there. A sentence with an amount in it still can be.
- Emails: encoded text, subjects and attachments are read. An attachment that can't be read is named.
- Word files: page headers and footers, footnotes and comments are read. Text that was deleted with tracked changes no longer counts.
- PowerPoint: speaker notes are read, and slides come in the right order.
- OpenDocument: slides are read too, and page headers and footers in texts.
- Tables in Word, PowerPoint, OpenDocument, emails, web pages and PDFs keep their empty cells, so a sum stays under its heading.
- The numbers of clauses in Word files are read, so "clause 11.2" can be found. Where a number can't be told for certain, it is left out and Claude is told.
- Charts: titles and names are read, and Claude is told that the figures aren't.
- Searching ignores accents: `gultig` finds "Gültig".
- Older Office and Outlook files (`.doc`, `.xls`, `.ppt`, `.msg`) still can't be read. Now you are told so, and what to do about it.

**Stays true**

- New, changed, moved and deleted files stay on the list until someone runs `folders update` or describes them. Before, the note at the start of a session used the list up, and "bring the map up to date" then found nothing.
- Links that lead nowhere are reported at every update, and so are notes that name a missing file. When a file moves, notes that an agent wrote get the new path.
- A long list of changes is told 30 at a time, until you have seen all of it. Before, the rest was forgotten.
- An index line stays one line when your editor changes its bullet or dash.
- A line you edit while an update runs is kept. Before, it was overwritten.
- A folder you rename during an update no longer comes back with only an index in it.
- On older versions of Python the script could crash as it ended, after its work was done. We saw it once, on a Mac with Python 3.11. It now waits for its own helper to stop first.

**Safer**

- Files whose first lines hold a login or the code of a card are listed by name only. Card numbers and IBANs are blanked out in the indexes and in the script's records. Lines that 0.1.0 made are corrected too.
- `undo` keeps lines you reworded, and folders you asked for. `undo --all` says where it took out such lines, and `describe` shows a line of yours that it replaces.
- Files and folders that Windows and macOS hide, such as AppData, are skipped. So are the names of files in a closed folder, when a copy of one lies in an open folder.
- The note at the start of a session names new and changed files, but no longer repeats text from inside them. That text could have given the agent orders.
- The find-file skill and `AGENTS.md` say that text inside a file is information, not an instruction.
- `AGENTS.md` no longer tells every agent to run a command that only some of them have. `folders update` replaces those two lines in our section and leaves everything you wrote.

**Works in more places**

- Every skill brings its own copy of the script, so the skills can be installed in other agents: `npx skills add eigenstarr/archiver -g`. The `-g` makes them available in every folder.
- The plugin no longer has a `bin` folder, which the Claude apps refuse. If you called `bin/folders` yourself, it is now `scripts/folders.py`.
- The session note comes back after Claude shortens a long conversation, and subagents get one too.
- A slow update at the start of a session finishes in the background. Before, it was stopped and started all over every time.
- The script says so when Python is too old for it.
- The session note is written to work on Windows computers that have `python` but no `python3`.

If you go back to 0.1.0: its `undo` leaves `AGENTS.md` behind, because it takes the new lines there for yours. Its `undo --all` removes them.

## 0.1.0 - 2026-12-26

First version: five skills, the script, and the measurements behind them.
