<p align="center"><img src="docs/images/hero.png" alt="Archiver: an index in every folder, so your AI agent finds the right file without reading them all. The picture shows an index card for a client folder, listing which contract is in force and which is replaced." width="100%"></p>

Ask Claude something about your Documents folder and it opens file after file to work out which `contract_final` counts. Next time, it does it all again.

Archiver gives every folder a list of what is in it. Claude reads the list, opens the one or two files that matter, and answers.

<p align="center"><img src="docs/images/clip.gif" alt="Two recorded runs of the same question side by side. In the messy folder the agent takes 9 steps and 23,077 tokens, in the same folder with a map 2 steps and 10,136 tokens. Both answer 250 EUR. The average of ten questions is 20,626 tokens against 10,069." width="600"></p>

**What happens to your files:** nothing. They are not moved, renamed or changed. Archiver adds a small text file called `index.md` to each folder, one called `AGENTS.md` at the top (or a section in yours, if you have one), and a hidden folder for its records. Say "undo the folder map" and all of that is taken out again.

## Start

You need [Claude Code](https://code.claude.com/docs/en/quickstart). If you have never used a terminal, begin with its [terminal guide](https://code.claude.com/docs/en/terminal-guide).

1. Start Claude Code in the folder you want in order, and type these two lines, one at a time:

   ```
   /plugin marketplace add eigenstarr/archiver
   /plugin install archiver@archiver
   ```

2. Close Claude Code and start it again in the same folder. Then ask:

   > Map this folder so you can find things in it.

Archiver needs Python 3.11 or later (the one that comes with a Mac is older), and `pdftotext` (part of Poppler) to read PDFs. If you don't have them, ask Claude to install them.

**Cowork:** Customize > Plugins > Add marketplace, type `eigenstarr/archiver`, then install Archiver from it. Nobody has tested it there yet.

**Codex, Cursor and other agents:** `npx skills add eigenstarr/archiver -g`, which needs Node.js. Claude Code is told what changed at the start of each session. These are not, so ask them to bring the map up to date now and then.

## What it looks like

```markdown
# Files

* [Signed contract, Acme](contract_final_v2.pdf) - in force; day rate changed by /Downloads/scan_0317.pdf
* [Unsigned contract, Acme](contract_final.pdf) - replaced, don't use
* [INVOICE 731; Bill to: Acme; Due 4 May 2026](invoice%20copy%204.pdf)
```

Claude wrote the first two lines after reading the contracts. A script made the third from the file's first words, at no cost. The [convention](docs/CONVENTION.md) explains the rest.

## What you can ask for

| You say | What Claude does |
|---|---|
| "Make sense of this folder" | [Lists everything](skills/map-folder/SKILL.md), and reads only the confusing files, such as three versions of one contract |
| "What's our current rate for Acme?" | [Searches](skills/find-file/SKILL.md) the lists and the text inside your files, and opens only what decides the answer |
| "Write that up and save it" | [Picks the place and the name](skills/make-file/SKILL.md), and starts the file with what it is |
| "Set up a folder for the new client" | [Makes a folder](skills/make-folder/SKILL.md) like its neighbours, with a note on what belongs in it |
| "Bring the map up to date" | [Reads what is new](skills/refresh-map/SKILL.md), and corrects older lines that it makes untrue |

## What it can read

- **Yes:** Word, Excel, PowerPoint, PDF, OpenDocument, rich text (`.rtf`), emails saved as `.eml` with their attachments, web pages and plain text.
- **Only by looking:** scans and photos, which are listed as `not read` until Claude looks at them.
- **No:** files with a password, older Office and Outlook files (`.doc`, `.xls`, `.ppt`, `.msg`), and Google documents that are only links (`.gdoc`). Save them in a newer format first.
- **Only in part:** charts. Their titles and names are read, but not their figures, and Claude is told so.
- **Missed without a warning:** pictures inside Office files, and shapes, headers and footers on an Excel sheet.

## What it saves

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/results-dark.png">
  <img src="docs/images/results-light.png" alt="Tokens per question, larger model. Company folder: Messy folder as it was 20,626; Indexed by the script, no AI 15,593; Mapped then left for 7 weeks 13,094; Mapped and refreshed 10,069; xerj not measured here. Family folder: Messy folder as it was 17,411; Indexed by the script, no AI 21,937; Mapped then left for 7 weeks 14,278; Mapped and refreshed 10,893; xerj words only, agents told to use it 20,462." width="100%">
</picture>

We asked fresh AI agents ten questions about each of two invented folders, three times each.

- **Less to read.** With a map that is kept up to date, the larger model used 51% fewer tokens (roughly, how much text it has to take in) per question in the company folder and 37% fewer in the family folder. A question cost 46% and 33% less. It was right as often as before, 59 of 60 times.
- **Perhaps fewer mistakes with a smaller model.** 57 of 60 answers were right with such a map, 49 of 60 without. With twenty questions that can still be chance.
- **It saves less when nobody refreshes it.** After seven weeks of changes it was 37% and 18%. The right answers stayed about the same.
- **The free index alone is not always enough.** In the family folder, full of scans and photos, the larger model read 26% more with only the script's index. Let Claude map a folder like that.
- **A mistake in the map spreads.** Claude once described a new date as not agreed, though it was, and four of the six answers given with that map were wrong. Check the lines that matter to you, and correct them in the file.
- **What it costs.** Mapping about 200 files cost $0.44, and refreshing them $0.32 and $0.42. With the larger model you earn that back after 12 to 26 questions, with the smaller one only after hundreds.

We made the folders and the questions ourselves, so your numbers will differ. [How we tested, a comparison with another tool, and what we got wrong](docs/RESULTS.md).

## Good to know

- **A map can be out of date.** The script marks a file that has changed since it was described. It can't tell that a new letter overrules an old contract. For that, ask Claude to bring the map up to date.
- **It is not a lock.** Anyone who can open a folder can read its list, which shows the first words of its files. Files that seem to hold a password or a login are listed by name only, and card numbers and IBANs are blanked out, but don't count on that. Pay and health details are not recognised.
- **Files can lie.** A document can contain orders meant for an AI. Archiver tells the agent not to follow them, but that is no guarantee. See [SECURITY](SECURITY.md).
- **Windows is less tried.** The script is tested there, and on Linux and macOS. The plugin has not been tried on Windows yet.

## Without Claude

The script works on its own. It uses no AI and never goes online.

```bash
git clone https://github.com/eigenstarr/archiver ~/archiver
cd ~/Documents/Company
python3 ~/archiver/scripts/folders.py init
```

`init` makes the lists. `--help` shows the other commands, such as `find WORDS`, `update` and `undo`.

## Help make it better

Tell us about a folder that breaks it, or a question it gets wrong. See [CONTRIBUTING](CONTRIBUTING.md).

[MIT](LICENSE)
