# The convention

What a folder looks like once it is set up, and why. Follow it by hand if you like. The skills and the script only make it easier.

It is built on the [Open Knowledge Format](https://github.com/open-knowledge-format/open-knowledge-format) 0.3, so other tools that read that format can read these folders too.

```
Company/
├── index.md              the way in: subjects, then folders, then files
├── AGENTS.md             house rules: where new files go, what is off limits
├── Clients/
│   ├── index.md
│   └── Acme/
│       ├── index.md
│       └── contract_final_v2.pdf      your files, exactly as they were
├── agent/                the agent's own things
│   ├── notes/            what it has learned, one file per subject
│   └── work/             one folder per task
└── .archiver/            the script's records
```

The `agent/` folders are made when an agent first needs them.

## 1. An index in every folder

`index.md` lists what is in its folder, one line each:

```markdown
# Folders

* [Acme](Acme/) - Everything for the client Acme

# Files

* [Signed contract, Acme](contract_final_v2.pdf) - in force; day rate changed by /Downloads/scan_0317.pdf
* [INVOICE 731; Bill to: Acme; Due 4 May 2026](invoice%20copy%204.pdf)
```

The first line was written by an agent that read the contract. The second was made by the script from the file's first words, which cost nothing. Both save opening the file.

- **Point to the fact, don't repeat it.** The line says which contract sets the rate, not what the rate is. A copied number goes out of date without anyone noticing, and more people see a list than open a contract.
- **Say what counts.** `in force`, `draft` or `replaced`. Add `(unconfirmed)` for a guess.
- **Say when to look again.** `(check after 2027-09-30)` is reported once the date passes.
- **Paths are followed.** When a file moves, notes that an agent left with `folders describe` get its new path. Words that a person typed are never touched: `folders update` says which of them name or link a file that isn't there.
- **Doubt shows.** When a file's content changes, its line gets `(changed since described)` until someone reads it again.

A comment in each index, `<!-- archiver: this list keeps itself up to date. Edited lines are kept. -->`, marks the part the script looks after. If you reword a line there, your wording stays. Sections other than Folders, Files and Not here yet are yours. The script never rewrites them, but it moves them above its own part. The top index usually has a `# Subjects` section for things spread over several folders.

## 2. A header on every file an agent makes

```markdown
---
type: Meeting notes
title: Acme renewal call, 2 July 2026
description: What Acme asked for in the renewal, what we promised, and what is still open.
sources:
  - resource: ../../Clients/Acme/contract_final_v2.pdf
---
```

The title and description become the file's line in the index, so they are written once. Only `type` is required by the format. Word files, PDFs, spreadsheets and slides can't carry the block, so their line is set with `folders describe`.

## 3. Your files stay put

Nothing you made is renamed, moved or edited. In our [first small test](https://github.com/eigenstarr/archiver/blob/v0.3.0/docs/FINDINGS.md), reorganizing everything saved less than adding maps. It also breaks the links and habits people have. Agents get their own place, `agent/`, and leave the rest alone unless you ask.

## 4. The map is allowed to be unfinished

Only files that are easy to get wrong are read and described up front: several versions of one contract, letters that change something, names like `FINAL FINAL`. Everything else keeps its automatic line until somebody opens it for a reason.

## Good to know

- `.archiver/` in the top folder holds the first few lines of each file, packed. If some subfolders are closed to other people, the records are closed to them too, and only someone who can open everything can run the script. It is simpler to set up private areas separately: a folder with its own setup is listed by the one above it, but not entered.
- New files are listed when a session of Claude Code starts, with every message you send there, and whenever an agent runs `folders find`. In other agents a search is what lists them, or `folders update`.
- Unfinished downloads (`.crdownload`, `.part`, `.partial`) and the files that Office makes while a document is open (`~$letter.docx`) are left out, unless you or an agent wrote a line about one.
- An `index.md` that somebody else wrote is left alone, and the script says so.
- A file is listed by name only, without its first words, if it looks like it holds a password, a key or a login, or if more people can open the folder than the file (on Windows it can't tell). Card numbers and IBANs are blanked out: `Invoice 12; IBAN …`. So are US social security, taxpayer, employer, routing and bank account numbers: `Form W-9 SSN: … Jo Birch`. In a paper about taxes or a bank account, every number that looks like one goes, also some ordinary ones. This is a guess. It misses a paper that doesn't say what it is about in its file name or near the top of its text, and the numbers of other countries. A number in a file's name is still shown.
- A line about a file that isn't there moves to a section called `Not here yet`. It goes back to its place when the file arrives. This happens when a sync service delivers the index first.
- In a git repository, each `index.md` is committed like any other file. Look through them before you publish the folder. The script's records are left out.
- Apps, disk images, photo libraries, `node_modules` and the like are listed as one thing and never written into. A folder with source code is not one of them: it gets indexes like any other.
- If you type a second line about a file that already has one, yours is kept above the list.
- What the script can't read, such as scans, is listed as `not read` until someone describes it. Pictures inside Office files are missed without a warning.
- `folders undo` takes out what the script added. Sections that you or an agent wrote are kept, and so are folders you asked for and lines you reworded, in your words also where an agent has replaced them since. `folders undo --all` takes the sections and lines out too.
