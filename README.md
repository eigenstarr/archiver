<p align="center"><img src="docs/images/hero.png" alt="Archiver: an index in every folder, so your AI agent finds the right file without reading them all. The picture shows an index card for a client folder, listing which contract is in force and which is replaced." width="100%"></p>

Point an AI agent at a real folder and it opens file after file to work out which `contract_final` counts. Next session, it does it all again.

Archiver is a set of skills that teaches Claude to keep an `index.md` in every folder and a short header on every file it makes. Your own files are never moved, renamed or edited.

## What it saves

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/results-dark.png">
  <img src="docs/images/results-light.png" alt="Two bar charts. Tokens read per question: messy folder 19,734; indexed by the script 14,425; mapped then left for seven weeks 14,017; mapped and refreshed 10,209. Right answers from a smaller model, out of 54: 40, 51, 50 and 53." width="100%">
</picture>

- **About half the reading.** 48% fewer tokens per question in a mapped folder that is kept up to date. The larger model got every answer right with or without a map.
- **A smaller model gets it right.** 53 of 54 answers with a map, 40 of 54 without.
- **It pays for itself quickly.** Mapping 216 files cost $0.40, and refreshing after seven weeks of changes cost $0.27. That is earned back after about 13 questions.

The test folder is invented and there is only one of it, so your numbers will differ. [How we tested, and what we got wrong](docs/RESULTS.md).

## Install

**Claude Code:**

```
/plugin marketplace add eigenstarr/archiver
/plugin install archiver@archiver
```

**Cowork:** Customize > Plugins > Add marketplace, then type `eigenstarr/archiver`. It is built to work there, but nobody has tested it there yet.

**Codex, Cursor and other agents:** `npx skills add eigenstarr/archiver -g`, which needs Node.js. `-g` makes the five skills available in every folder. Only the Claude plugin also gets a note at the start of each session saying what changed, so without it, ask for the map to be refreshed now and then.

Then open a folder and ask:

> Map this folder so you can find things in it.

Changed your mind? Say "undo the folder map" and it is all taken out again.

You need Python 3.11 or later. To read inside PDFs you also need `pdftotext`, which is part of Poppler (`brew install poppler` or `apt install poppler-utils`).

## The skills

| Skill | When Claude uses it | What it does |
|---|---|---|
| [map-folder](skills/map-folder/SKILL.md) | "Make sense of this folder" | Indexes everything with a script, then reads only the confusing files, such as three versions of one contract |
| [find-file](skills/find-file/SKILL.md) | "What's our current rate for Acme?" | Searches the indexes and the text inside Word, Excel, PowerPoint, PDF and email files, then opens only what decides the answer |
| [make-file](skills/make-file/SKILL.md) | "Write that up and save it" | Picks the place and the name, and starts the file with a header saying what it is |
| [make-folder](skills/make-folder/SKILL.md) | "Set up a folder for the new client" | Matches how its neighbours are organized, and says what belongs in it |
| [refresh-map](skills/refresh-map/SKILL.md) | Files were added or changed | Reads what is new, and corrects older lines that it makes untrue |

## What it looks like

Every folder has an `index.md`:

```markdown
# Files

* [Signed contract, Acme](contract_final_v2.pdf) - in force; day rate changed by /Downloads/scan_0317.pdf
* [Unsigned contract, Acme](contract_final.pdf) - replaced, don't use
* [INVOICE 731; Bill to: Acme; Due 4 May 2026](invoice%20copy%204.pdf)
```

Claude wrote the first two lines after reading the contracts. The script made the third from the file's first words, at no cost.

Every file Claude makes opens with its name and what it is about, and that becomes its line in the index:

```markdown
---
type: Meeting notes
title: Acme renewal call, 2 July 2026
description: What Acme asked for in the renewal, what we promised, and what is still open.
---
```

The [convention](docs/CONVENTION.md) is one page. It follows the [Open Knowledge Format](https://github.com/open-knowledge-format/open-knowledge-format), so other tools can read it too.

## Without any skills

The script works on its own, and any agent that can read files can use the indexes. `folders` below is `python3 ~/archiver/scripts/folders.py`.

```bash
git clone https://github.com/eigenstarr/archiver ~/archiver
python3 ~/archiver/scripts/folders.py init ~/Documents/Company
```

Run the others from inside the folder you mapped, here `cd ~/Documents/Company`.

| Command | What it does |
|---|---|
| `folders init` | Puts an index in every folder and lists the confusing files |
| `folders find WORDS` | Lists the files about something |
| `folders read FILES` | Prints their text, also from Word, Excel, PowerPoint, PDF and email |
| `folders update` | Brings the indexes up to date and says what changed |
| `folders describe FILE "title" "note"` | Says what a file is |
| `folders new FOLDER "purpose"` | Makes a folder with its index |
| `folders undo` | Takes out what it added. With `--all`, also the parts an agent wrote |

It uses no AI and never goes online.

## Good to know

- **A map can be out of date.** The script marks a file that has changed since it was described. It can't tell that a new letter overrules an old contract. That takes `refresh-map`.
- **Scans need a look.** Photos and scanned pages have no text to search. They are listed as `not read` until an agent looks at them. Older Office files (`.doc`, `.xls`, `.ppt`) have to be converted first.
- **It is not a lock.** Anyone who can open a folder can read its index, which shows the first words of its files. Text that looks like a password or key is left out, but don't count on that. Set up private areas separately.
- **The script is tested on Linux, macOS and Windows.** The agents were only measured on Linux, and nobody has tried the plugin on Windows yet.
- **Files can lie.** A document can contain orders meant for an AI. Archiver tells the agent not to follow them, but that is no guarantee. See [SECURITY](SECURITY.md).

## Help make it better

The most useful thing you can bring is a folder that breaks it: a kind of mess we haven't seen, or a question it gets wrong. See [CONTRIBUTING](CONTRIBUTING.md).

[MIT](LICENSE)
