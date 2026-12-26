# Results

Version 0.2.0 ({{commit}}), measured on {{DATE}}. Every run is in [`benchmark/results/two-folders`](../benchmark/results/two-folders). One command makes the tables and pictures on this page from them, see [run it again](../benchmark/README.md).

## In short

We asked fresh AI agents ten questions about each of two invented folders, a company's and a family's. Each question was asked three times in the messy folder and three times in the same folder with indexes. The family questions were also asked with [xerj](https://github.com/xerj-org/xerj), a search engine for agents.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/results-dark.png">
  <img src="images/results-light.png" alt="Bar charts of the tokens read per question with the larger model, for the company folder and the family folder. The same figures are in the tables below." width="100%">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/answers-dark.png">
  <img src="images/answers-light.png" alt="Bar charts of the right answers from the smaller model, for the company folder and the family folder. The same figures are in the tables below." width="100%">
</picture>

{{IN_SHORT: three or four sentences. Both folders. Say where a map didn't help, and where xerj did better.}}

| A map that is kept up to date, against the messy folder | Company folder | Family folder |
|---|---|---|
| Tokens, larger model | {{company.larger.refreshed.change}} ({{company.larger.refreshed.range}}) | {{household.larger.refreshed.change}} ({{household.larger.refreshed.range}}) |
| Tokens, smaller model | {{company.smaller.refreshed.change}} ({{company.smaller.refreshed.range}}) | {{household.smaller.refreshed.change}} ({{household.smaller.refreshed.range}}) |
| Right answers, larger model | {{company.larger.messy.right}} messy, {{company.larger.refreshed.right}} mapped | {{household.larger.messy.right}} messy, {{household.larger.refreshed.right}} mapped |
| Right answers, smaller model | {{company.smaller.messy.right}} messy, {{company.smaller.refreshed.right}} mapped | {{household.smaller.messy.right}} messy, {{household.smaller.refreshed.right}} mapped |

Tokens are what AI use is counted in. A minus means fewer than in the messy folder. The range in brackets says how sure this is, see [below](#how-sure-is-this).

## The company folder

An invented landscape studio: contracts, emails, invoices and notes as plain text, Word, PDF and photographed letters. 216 badly named files, then 23 changes over seven weeks.

**Larger model**

{{company.larger.table}}

{{company.larger.wrong}}

**Smaller model**

{{company.smaller.table}}

{{company.smaller.wrong}}

## The family folder

An invented family with two children, a dog, a new house and a mother in a German care home: PDFs, Excel, Word with tracked changes, emails with attachments, scans and phone photos, some in German. 197 files, then 25 changes over seven weeks.

**Larger model**

{{household.larger.table}}

{{household.larger.wrong}}

**Smaller model**

{{household.smaller.table}}

{{household.smaller.wrong}}

## xerj, the other tool

[xerj](https://github.com/xerj-org/xerj) indexes a folder and lets an agent search it. We asked the family questions with it. Its rows are in the tables above. Read them with this in mind:

- **It ran without internet, so it ranked by words only, not by meaning.** Normally it downloads a small model for that. Its documentation also has a way to install the model by hand, and we didn't do that. With the model it may do better.
- **Its agents were told in one sentence that the index is there and to search it first.** Without that they never used it (0 of 4 trials). We wrote the sentence, and we picked the wording that got xerj used most.
- **It doesn't read pictures.** Two of the ten answers are in a scan or a photo. xerj's agents can still open those, as in the messy folder. Archiver's agent is meant to look at them when it makes or refreshes the map, before anybody asks.
- **Its index costs almost nothing.** It took about {{household.larger.xerj.indexing}} seconds and no AI. A map made by an agent costs money, see [below](#what-a-map-costs).
- **It reported {{household.larger.xerj.unread}} files that it got no text from**, most of them scans. {{XERJ_UNREAD: check "unread" in the rows. In our first try four of the 14 were ordinary PDFs. We don't know whether that is xerj or our set-up. No question depends on them.}}

Archiver's refreshed map against xerj, same questions: {{household.larger.refreshed.against.xerj.change}} tokens with the larger model ({{household.larger.refreshed.against.xerj.range}}), {{household.smaller.refreshed.against.xerj.change}} with the smaller one ({{household.smaller.refreshed.against.xerj.range}}). Right answers: {{household.larger.refreshed.right}} and {{household.larger.xerj.right}} with the larger model, {{household.smaller.refreshed.right}} and {{household.smaller.xerj.right}} with the smaller one.

{{XERJ_BETTER: what xerj did better, in one or two sentences.}}

## How the test works

- **Seven weeks pass.** In both folders the map is made first. Then files are added, changed, moved and deleted. Ten of the new or changed papers quietly overrule an older one, and three are decoys, such as a proposal that came to nothing. "Refreshed" means that an agent then brought the map up to date.
- **The questions.** Phrased the way an owner would ask, with one short answer each. "Which day rate do I put on the August invoice?"
- **Fresh agents.** Each question goes to a new Claude Code session with its own copy of the folder.
- **Two models.** Both are Claude models, a mid-size one ("larger") and a small one ("smaller"). The larger one made all the maps, also those the smaller one used.
- **Scoring.** A script looks for the right answer in the last line. Answers that also hold an out-of-date figure were then judged again by {{WHO_JUDGED}}, without seeing which version they came from.
- **Counting.** Tokens are the largest context the session reached plus everything it wrote, minus what a session that does nothing uses: {{company.larger.idle}} with the larger model, {{company.smaller.idle}} with the smaller. What the plugin adds to a session is counted against us. Cost is what Claude Code reports.
- **Failed sessions** were asked again, up to three times. {{tries}}

**Verdicts that were changed by hand**

{{overruled}}

### Who made the folders and the questions

All of it was made for this project, by AI agents, so don't take it for an outside test.

| | Company folder | Family folder |
|---|---|---|
| The folder | An agent that knew roughly what the project was about | An agent that had read part of our plan, which describes some of what Archiver does |
| The ten questions | A separate agent that knew roughly what the project was about, after the tool had been improved with eight other questions | A separate agent that saw the folder and the list of changes, before any run. By our notes it wasn't told what would be compared |

- Nobody changed the tool because of how these twenty questions went. The company questions were first asked with version 0.1.0.
- The agents that made the maps never saw the questions.
- **The family folder suits version 0.2.0.** We ordered it with Excel files, emails with attachments and tracked changes, just when we were teaching Archiver to read those. Four of its ten questions depend on them, and two more on a scan and a photo. Real family folders have such files too, but you should know.

### How sure is this?

Ten questions asked three times are still ten questions. To see how much a result hangs on them, we drew ten questions at random from the ten, some twice and some not at all, 10,000 times. The range holds the middle 95% of the results. If it includes 0%, we can't say that there is a difference. With so few questions the true range is, if anything, wider. It says nothing about other folders.

**Larger model**

{{larger.ranges}}

**Smaller model**

{{smaller.ranges}}

## What a map costs

Indexing with the script costs no tokens and no money. An agent that reads the confusing files does:

{{build}}

Mapping and one refresh are paid back after {{company.payback}} questions in the company folder and {{household.payback}} in the family folder, with the larger model.

## What we got wrong along the way

- **Version 0.1.0 couldn't read what we said it could.** It missed the numbers in Excel files. It couldn't search emails that are stored in encoded form, as many are. It ignored the page headers of Word files. And it put the first line of a new file into the note an agent gets at the start, without saying that it came from a file, so a stranger's email could have given the agent orders. We found all four by comparing Archiver with other tools. Our own tests, 143 of them, had missed them. Version 0.2.0 fixes them.
- **The answers were within reach.** This repository holds the answers, and an agent could have opened it during a test. We saw no agent do that, but the record of what they did was cut short, so we couldn't be sure. We hid the repository, threw the evening's runs away and asked everything again. The runs of version 0.1.0 below are from before that.
- **Our scoring was too kind.** It accepted "14 September, although 5 October was proposed" where 5 October is right, because the right date is in it. We noticed when somebody read the answers one by one.
- **The first test was too easy.** Plain text only, and nothing ever changed. Every version scored 15 out of 15. See [FINDINGS](FINDINGS.md).
- **Two of our checks were unfair.** One insisted on a folder name that nobody had asked for. One read a page margin of 720 inside a Word file as a day rate of 720 and marked down an agent without the skills. Both were fixed, and the scores corrected.
- **The first version of the script was not safe.** Four reviews found 28 problems, such as `undo` deleting text a person had added to `AGENTS.md`, and a password copied from a settings file into an index. Each one is now a test.
- **Looking by hand was not enough.** So we wrote a program that makes random edits: files renamed, copied and deleted, lines typed into indexes, old versions put back. It found three more ways to lose a description. On the version that the fourth review looked at, 205 of 300 random histories lost something. After the fixes, none of 4,700 did.

## What this doesn't show

- Two invented folders of about 200 files. We timed the script on 20,000, but no agent has worked in a folder that size.
- Linux only. The script passes its tests on macOS and Windows too, but no agent has been measured there.
- One agent, Claude Code. Others can read the indexes, but we haven't measured them.
- xerj was only measured on the family folder, and we know our own tool far better than theirs.
- Nobody has used this for months on a real folder yet.

## Earlier numbers, from version 0.1.0

All with the company folder. Kept because they show how the tool changed, not as today's result.

**The eight questions we improved it with**, so these flatter it. Tokens per question with the larger model, 240 answers, all right:

| | Messy | Indexed only | Mapped | Mapped and refreshed |
|---|---|---|---|---|
| Round 1: indexes and skills | 26,925 | 19,048 | 16,703 | 13,076 |
| Round 2: `folders find` searches inside Word and PDF | | 15,957 | 15,637 | 10,120 |
| Round 3: `folders read`, clearer start note | | 16,193 | 14,713 | 8,738 |

With the smaller model, right answers after round 3: 12 of 24 messy, 21 indexed, 20 mapped and then left for seven weeks, 23 refreshed.

**The ten company questions above, asked for the first time:**

| | Larger: right | Larger: tokens | Smaller: right | Smaller: tokens |
|---|---|---|---|---|
| Messy folder | 30/30 | 19,734 | 28/30 | 17,530 |
| Indexed by the script | 30/30 | 14,425 | 30/30 | 12,366 |
| Mapped, then left for seven weeks | 30/30 | 14,017 | 30/30 | 12,062 |
| Mapped and refreshed | 30/30 | 10,209 | 30/30 | 10,256 |

**The filing skills.** Five everyday requests, such as "write up this call and save it", three times each. With the skills 81 of 81 checks passed, without them 62. Read that gap with care: 15 of the 19 misses are about keeping the index, which an agent without the skills has no reason to do. Three were a document saved at the top of the folder instead of with its client, and one was a missing header. Token use was the same.
