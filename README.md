<p align="center"><img src="docs/images/hero.png" alt="Archiver: an index in every folder, so your AI agent finds the right file without reading them all. The picture shows an index card for a client folder, listing which contract is in force and which is replaced." width="100%"></p>

Ask Claude something about a folder of documents and it opens file after file to work out which `contract_final` counts. Next session, it does it all again.

Archiver is a Claude Code plugin that puts a list in every folder: what each file is, which one is in force, which one was replaced. Claude reads the list, opens the one or two files that matter, and answers. It is free, and made for documents, not for code.

<p align="center"><a href="docs/images/video.mp4"><img src="docs/images/video.webp" alt="A short video. Which contract_final counts? Without a list, an AI agent takes 9 steps and 23,077 tokens to answer one question about a messy folder. Archiver puts an index in every folder that says what is in force and what was replaced, and the same question takes 2 steps and 10,136 tokens, with the same right answer. In our own test on two invented folders, an up-to-date map cut the tokens per question by 51% and 37%." width="100%"></a><br><a href="docs/images/video.mp4">Watch it with sound</a> (23 seconds)</p>

## What you get

You ask Claude to map a folder. A script lists every file by its first words, at no cost. Claude then reads only the confusing ones and looks at the scans, which uses your Claude plan or credit: $0.44 for about 200 files in our test. Each folder then holds an `index.md` like this one, from an invented client folder:

```markdown
# Files

* [Corrected W-2 for 2025, Jo Birch](doc7.pdf) - in force; replaces scan_0091.pdf
* [W-2 for 2025, Jo Birch](scan_0091.pdf) - replaced, don't use
* [Engagement letter 2025; Birch household; Signed 4 March 2025](letter%20final%202.docx)
```

Claude wrote the first two lines after reading the forms. The script made the third by itself. It is plain text, so you can read and correct it, and any other agent can use it too. The [convention](docs/CONVENTION.md) explains the rest.

**Your own files are never moved, renamed or changed.** Archiver adds the lists, a file called `AGENTS.md` at the top (or a section in yours, if you have one), and a hidden folder for its records. Say "undo the folder map" and all of that is taken out again.

## Start

1. Start [Claude Code](https://code.claude.com/docs/en/quickstart) in the folder you want mapped, and type these two lines, one at a time:

   ```
   /plugin marketplace add eigenstarr/archiver
   /plugin install archiver@archiver
   ```

2. Close Claude Code and start it again in the same folder. Then ask:

   > Map this folder so you can find things in it.

Archiver needs Python 3.11 or later (the one that comes with a Mac is older), and `pdftotext` (part of Poppler) to read PDFs. If you don't have them, ask Claude to install them. For a new version, type `claude plugin marketplace update archiver` and then `claude plugin update archiver@archiver` in a terminal.

**Cowork:** Customize > Plugins > Add marketplace, type `eigenstarr/archiver`, then install Archiver from it. Nobody has tested it there yet.

**Codex, Cursor and other agents:** `npx skills add eigenstarr/archiver -g`, which needs Node.js. They notice new files only when they search, so ask them to bring the map up to date now and then.

## What you can ask for

| You say | What Claude does |
|---|---|
| "Is Archiver worth it for this folder?" | [Counts what is there](skills/worth-mapping/SKILL.md), sets nothing up, and says yes, maybe or no with the reasons |
| "Make sense of this folder" | [Lists everything](skills/map-folder/SKILL.md), reads the confusing files, such as three versions of one contract, and looks at scans |
| "What's our current rate for Acme?" | [Searches](skills/find-file/SKILL.md) the lists and the text inside your files, and opens only what decides the answer |
| "Write that up and save it" | [Picks the place and the name](skills/make-file/SKILL.md), and starts the file with what it is |
| "Set up a folder for the new client" | [Makes a folder](skills/make-folder/SKILL.md) like its neighbours, with a note on what belongs in it |
| "Bring the map up to date" | [Reads what is new](skills/refresh-map/SKILL.md), and corrects older lines that it makes untrue |
| "Keep the map up to date every day" | [Sets up a daily run](skills/refresh-map/SKILL.md) in the Claude desktop app, which ends with what needs you. It works only while the app is open, and nobody has tried it there yet |

## Is it safe for client files?

- **The script never goes online** and uses no AI. Claude does read files to answer you, and what it reads goes to the company that runs the model, as it does without Archiver. Check that your rules for client data allow that.
- **A list shows the first words of its files** to anyone who can open the folder. Files that seem to hold a password or a login are listed by name only, and card numbers and IBANs are blanked out. So are US social security, tax and bank account numbers, if the file's name or its first lines say that it is about taxes or a bank account. That is a guess, so don't count on it. Pay and health details are not recognised.
- **Files can lie.** A document can contain orders meant for an AI. Archiver tells the agent not to follow them, but that is no guarantee.

[SECURITY](SECURITY.md) says exactly what is read and written.

## Does it help?

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/results-dark.png">
  <img src="docs/images/results-light.png" alt="Tokens per question, larger model. Company folder: Messy folder as it was 20,626; Indexed by the script, no AI 15,593; Mapped then left for 7 weeks 13,094; Mapped and refreshed 10,069; xerj not measured here. Family folder: Messy folder as it was 17,411; Indexed by the script, no AI 21,937; Mapped then left for 7 weeks 14,278; Mapped and refreshed 10,893; xerj words only, agents told to use it 20,462." width="100%">
</picture>

We asked fresh Claude Code sessions ten questions about each of two invented folders, three times each, with version 0.2.0 and two Claude models, a mid-size one ("larger") and a small one.

- **Less to read.** With an up-to-date map, the larger model used 51% fewer tokens (the units AI use is counted in) per question in the company folder and 37% fewer in the family folder. It was right as often as before, 59 of 60 times.
- **It pays off with the larger model.** The map and one update had paid for themselves after 14 to 26 questions. With the smaller model that takes hundreds.
- **A mistake in the map spreads.** Claude once described a new date as not agreed, though it was, and four of the six answers given with that map were wrong. Check the lines that matter to you, and correct them in the file.

<p align="center"><img src="docs/images/clip.gif" alt="Two recorded runs of the same question side by side. In the messy folder the agent takes 9 steps and 23,077 tokens, in the same folder with a map 2 steps and 10,136 tokens. Both answer 250 EUR. The average of ten questions is 20,626 tokens against 10,069." width="600"></p>

We made the folders and the questions ourselves, so your numbers will differ. The [results page](docs/RESULTS.md) has every number, a comparison with another tool, and what else went badly. Every run behind the numbers above is [in the repository](benchmark/results/two-folders).

## What it can read

- **Yes:** Word, Excel, PowerPoint, PDF, OpenDocument, rich text (`.rtf`), emails saved as `.eml` with their attachments, web pages and plain text.
- **Only by looking:** scans and photos. Claude looks at them when it maps the folder or brings the map up to date. Until then they are listed as not read.
- **No:** files with a password, older Office and Outlook files (`.doc`, `.xls`, `.ppt`, `.msg`), and Google documents that are only links (`.gdoc`). Save them in a newer format first.
- **Only in part:** charts. Their titles and names are read, but not their figures, and Claude is told so.
- **Missed without a warning:** pictures inside Office files, and shapes, headers and footers on an Excel sheet.

## Good to know

- **A map can be out of date.** New files are listed by themselves, and a file that has changed since it was described is marked. But a new letter can make the line of an older contract wrong, and the script can only guess which. So ask Claude to bring the map up to date, and tell it what you know has changed.
- **Windows is less tried.** The script is tested there, but nobody has tried the plugin there yet.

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
