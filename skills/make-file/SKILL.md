---
name: make-file
description: Create a new file in the right place, with a clear name and a short header saying what it is, so it can be found later. Use this whenever you are about to write a document, note, summary, report, list, plan, letter or any other file into a folder someone keeps, even if they only say "write that up", "save this" or "make me a doc". Not for source code.
compatibility: Python 3.11+. pdftotext (Poppler) to read PDFs.
---

# Make a file

`folders` below is `python3 "${CLAUDE_SKILL_DIR}/scripts/folders.py"` (`python` on Windows). If that path still shows a `$`, use the folder this file is in.

A file is only useful later if someone can tell what it is without opening it. That takes a good place, a good name, and one honest sentence at the top.

## 1. Check that it should be a new file

Look in the likely folder's `index.md`. If a file on this subject already exists and it is yours, update it. Two files that disagree are worse than none. If it belongs to someone else, make a new one and link to theirs.

## 2. Choose the place

Go by the table in `AGENTS.md`, if there is one. Otherwise:

- Where the user said, always.
- Beside its closest relatives, if the user asked for the document.
- In `agent/notes/` or `agent/work/YYYY-MM-DD-subject/`, if it is your own working material.

Use a folder that exists. If none fits, use the make-folder skill.

## 3. Name it

Copy the pattern of the files around it. If there is none: what it is, whose it is, and the date if it belongs to a moment, as in `acme-renewal-summary-2026-07-02.md`. Words like "final", "new" and "v2" stop being true, so leave them out.

## 4. Start with a header

For Markdown, begin with this block. The description becomes the file's line in the index, so write what a stranger needs to decide whether to open it.

```markdown
---
type: Meeting notes
title: Acme renewal call, 2 July 2026
description: What Acme asked for in the renewal, what we promised, and what is still open.
sources:
  - resource: ../../Clients/Acme/contract_final_v2.pdf
---
```

- `type`: a plain word or two, such as Note, Letter, Report, List, Plan.
- `description`: one sentence on what is inside. Leave out amounts, salaries, health details and other facts that will change or that not everyone should see in a list.
- `sources`: the files it was made from, relative to this file, with spaces as `%20`. Leave it out if there are none.

Other formats can't carry this block. If you make a Word file or PDF for the user, keep one file, not its drafts and exports too, and give it its line with `folders describe "path" "title" "one sentence"`.

Leave passwords and full card numbers out of the file itself, and tell the user that you did.

## 5. Update the index

Run `folders describe "path"`, unless you already gave it its line: it takes the line from the header. If it says that there is no setup here, leave it at that. Don't run `folders update` for this. That clears the list of changes that still have to be looked at. If this file changes what an older one means, say so on the older one's line with `folders describe`, for example "replaced by the July letter". Leave the older file itself alone.

Tell the user where the file is.
