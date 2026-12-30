---
name: map-folder
description: Set up an existing folder so that agents can find things in it cheaply, by putting an index.md in every folder without moving or changing any file. Use this when someone wants to index, map, organize or "make sense of" a messy folder, shared drive or Documents folder, complains that you read too many files or can't find things, wants a folder made agent-friendly, or says "undo the folder map".
compatibility: Python 3.11+. pdftotext (Poppler) to read PDFs.
---

# Map a folder

`folders` below is `python3 "${CLAUDE_SKILL_DIR}/scripts/folders.py"` (`python` on Windows). If that path still shows a `$`, use the folder this file is in.

A script lists every file by its first lines, at no cost. Your job is the small part it can't do: say which version counts when several look alike.

1. **Agree on the folder.** Say that you will add an `index.md` to every folder and a section to `AGENTS.md`, that no existing file is changed or moved, and that they can say "undo the folder map" to have it all taken out again. Give them those words rather than a command, because `folders` only works inside your session. (You would run `folders undo`. It names the indexes it keeps, because something was written in them. If that was only you, finish with `folders undo --all`. If a person wrote there, ask first.) If the user already asked for exactly this, go ahead.
2. **Run `folders init "path"`**, then work from inside that folder. It prints a worklist of documents that look like versions of each other, names that hint at changes, and files it can't read, such as scans and old Office files.
3. **Work through the worklist only.** Read enough to know what each one is: usually the first lines and the last, with signatures and status. `folders read FILES` prints the text of any document. Put pictures of pages and other working copies in the system's temporary folder and delete them afterwards. Look at all pictures and scans in rounds of up to three: run `folders describe` for them, and open the next only after it has answered. If there are more than about 20, ask first which ones matter. Go by the name that stood with each. Describe the other files in one go:

   ```bash
   folders describe <<'END'
   Clients/Acme/contract_final_v2.pdf | Signed contract, Acme | in force (check after 2027-09-30); day rate changed by /Downloads/scan_0317.pdf
   Clients/Acme/contract_final.pdf | Unsigned contract, Acme | replaced, don't use
   Downloads/scan_0317.pdf | Amendment 2, Acme | in force; changes the day rate
   END
   ```

   - Status words: `in force`, `draft`, `replaced`. Add `(unconfirmed)` when you are guessing.
   - Say what a document is or decides, never bare keywords: "Chess club letter: guests no longer pay", not "chess, guests, pay". If a letter changes an older document, say so on the older one's line too.
   - Leave out health details, and any hint that a file holds card numbers or passwords.
   - Say which document holds a fact, not the fact. A copied rate or salary goes out of date without anyone noticing, and shows up in a list that more people read.
   - `(check after YYYY-MM-DD)` is the exception: the script warns once the date passes.
4. **Add a Subjects section to the top `index.md`**, above `# Folders`, for things that are spread over several folders. One line per subject, pointing to the files that decide it. Leave out subjects that a single folder already covers.
5. **Fill in the table in `AGENTS.md`** from how the folder is already used: what goes where, and how it is named.
6. **Report** what you mapped, and ask about the few cases only a person can settle, such as two contracts that both look current.

Leave the other files alone. They already have a line, and get a better one when somebody opens them for a reason.
