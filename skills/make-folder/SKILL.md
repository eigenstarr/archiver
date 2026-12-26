---
name: make-folder
description: Create a folder, or a small folder structure, with an index and a stated purpose, matching how the rest is organized. Use this whenever someone wants a new folder, a place for a new client, project, year or topic, asks how to organize new material, or when a file you are making has no fitting home.
compatibility: Python 3.11+. pdftotext (Poppler) to read PDFs.
---

# Make a folder

`folders` below is `python3 "${CLAUDE_SKILL_DIR}/scripts/folders.py"` (`python` on Windows). If that path still shows a `$`, use the folder this file is in.

Every folder is one more place to look, for people and for agents. A good one has an obvious purpose and enough in it to be worth opening.

1. **Look at what exists.** Read the top `index.md` and the index where the folder would go. If a folder for this already exists under another name, use it and say so.
2. **Copy the pattern.** If clients live in `Clients/Name/`, a new client goes there with the same kind of name. If siblings share the same subfolders, look at two of them and create only the ones this folder will use now. Empty folders "for later" are clutter.
3. **Make it with its purpose:**
   `folders new "Clients/Acme" "Everything for the client Acme"`
   This creates the folder and its `index.md`, and adds the purpose to the folder above. Write the purpose so that two people would file the same document the same way. If it could be confused with a neighbour, say what doesn't belong: "Signed contracts only; drafts stay with the project".
4. **Add a filing rule if it needs one.** When files of this kind will keep arriving, add a row to the table in `AGENTS.md`: what, where, and how it is named.

Don't move existing files into the new folder unless you were asked to. Links and habits point at where they are now. Offer it instead, and name the files.

If `folders` says there is no setup here, make the folder as usual and mention that map-folder can index the whole place.
