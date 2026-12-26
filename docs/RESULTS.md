# Results

Version 0.2.0 ({{commit}}), measured on {{DATE}}. Every run is in [`benchmark/results/two-folders`](../benchmark/results/two-folders). One command makes the tables and pictures on this page from them, see [run it again](../benchmark/README.md).

## In short

We asked fresh AI agents ten questions about each of two invented folders, a company's and a family's. Each question was asked three times in the messy folder and three times in each version of the same folder with indexes. The family questions were also asked with [xerj](https://github.com/xerj-org/xerj), a search engine for agents.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/results-dark.png">
  <img src="images/results-light.png" alt="Bar charts of the tokens per question with the larger model, for the company folder and the family folder. The same figures are in the tables below." width="100%">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/answers-dark.png">
  <img src="images/answers-light.png" alt="Bar charts of the right answers from the smaller model, for the company folder and the family folder. The same figures are in the tables below." width="100%">
</picture>

{{IN_SHORT: three or four sentences. Both folders. Say where a map didn't help, and where xerj did better.}}

The first picture is about the larger model and the second about the smaller one, because each has something to gain in one of them. The larger model was already right {{company.larger.messy.right}} and {{household.larger.messy.right}} times in the messy folders, so a map can hardly make it more right.

| | Company, larger model | Company, smaller model | Family, larger model | Family, smaller model |
|---|---|---|---|---|
| **Right answers**, messy folder | {{company.larger.messy.right}} | {{company.smaller.messy.right}} | {{household.larger.messy.right}} | {{household.smaller.messy.right}} |
| Indexed by the script, no AI used | {{company.larger.listed.right}} | {{company.smaller.listed.right}} | {{household.larger.listed.right}} | {{household.smaller.listed.right}} |
| Mapped, then left for seven weeks | {{company.larger.mapped.right}} | {{company.smaller.mapped.right}} | {{household.larger.mapped.right}} | {{household.smaller.mapped.right}} |
| Mapped and refreshed | {{company.larger.refreshed.right}} | {{company.smaller.refreshed.right}} | {{household.larger.refreshed.right}} | {{household.smaller.refreshed.right}} |
| **Cost** against messy, indexed by the script | {{company.larger.listed.costchange}} | {{company.smaller.listed.costchange}} | {{household.larger.listed.costchange}} | {{household.smaller.listed.costchange}} |
| Mapped, then left for seven weeks | {{company.larger.mapped.costchange}} | {{company.smaller.mapped.costchange}} | {{household.larger.mapped.costchange}} | {{household.smaller.mapped.costchange}} |
| Mapped and refreshed | {{company.larger.refreshed.costchange}} | {{company.smaller.refreshed.costchange}} | {{household.larger.refreshed.costchange}} | {{household.smaller.refreshed.costchange}} |
| **Tokens** against messy, indexed by the script | {{company.larger.listed.change}} | {{company.smaller.listed.change}} | {{household.larger.listed.change}} | {{household.smaller.listed.change}} |
| Mapped, then left for seven weeks | {{company.larger.mapped.change}} | {{company.smaller.mapped.change}} | {{household.larger.mapped.change}} | {{household.smaller.mapped.change}} |
| Mapped and refreshed | {{company.larger.refreshed.change}} | {{company.smaller.refreshed.change}} | {{household.larger.refreshed.change}} | {{household.smaller.refreshed.change}} |

- **"Mapped and refreshed" is our best case.** An agent brought the map up to date after the last change and just before the questions. "Then left for seven weeks" is what you get if nobody does.
- **Tokens are not the bill.** Here they are the most text an agent had in view at one time, plus what it wrote. The cost is what a question is charged at, and it can move differently. What making the map costs is in neither, see [below](#what-a-map-costs).
- **A gap of two in 30 right answers can be chance.** The smaller model got 28 of 30 in the messy company folder when we tested version 0.1.0, and {{company.smaller.messy.right}} this time, with nothing of ours in the folder.
- A minus means less than in the messy folder. How sure all this is, you find [here](#how-sure-is-this).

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
- **Its agents were told in one sentence that the index is there and to search it first.** With xerj's plugin alone they never used it (0 of 4 trials). xerj can also write a note of its own into the folder, with `xerj init`. With that the smaller model used it in 3 of 9 trials and the larger in 2 of 2. We wrote our own sentence and picked the wording that got xerj used most. In the test `xerj init` was switched off, and we didn't try its command `/xerj-knowledge:find`.
- **It doesn't read pictures.** Two of the ten answers are in a scan or a photo. xerj's agents can still open those, as in the messy folder. Archiver's agent is meant to look at them when it makes or refreshes the map, before anybody asks.
- **Its index costs almost nothing.** It took between 4 and 14 seconds and no AI. A map made by an agent costs money.
- **It got no text from {{household.larger.xerj.unread}} files:** nine scans, an empty file and four ordinary PDFs. We don't know whether the four are down to xerj or to our set-up. No question depends on them.

**What xerj did better.** With the smaller model a question cost {{household.smaller.xerj.costchange}} against the messy folder, though the range for that is {{household.smaller.xerj.costrange}}, so it may be chance. With the larger model the cost changed by {{household.larger.xerj.costchange}}. xerj was not more often right than the messy folder: {{household.smaller.xerj.right}} against {{household.smaller.messy.right}} with the smaller model, {{household.larger.xerj.right}} against {{household.larger.messy.right}} with the larger. {{XERJ_BETTER: and against Archiver's versions? Say it if xerj was cheaper, more often right, or used fewer tokens than any of them.}}

**Archiver's refreshed map against xerj**

| | Larger model | Smaller model |
|---|---|---|
| Right answers, Archiver and xerj | {{household.larger.refreshed.right}} and {{household.larger.xerj.right}} | {{household.smaller.refreshed.right}} and {{household.smaller.xerj.right}} |
| Cost | {{household.larger.refreshed.against.xerj.costchange}} ({{household.larger.refreshed.against.xerj.costrange}}) | {{household.smaller.refreshed.against.xerj.costchange}} ({{household.smaller.refreshed.against.xerj.costrange}}) |
| Tokens | {{household.larger.refreshed.against.xerj.change}} ({{household.larger.refreshed.against.xerj.range}}) | {{household.smaller.refreshed.against.xerj.change}} ({{household.smaller.refreshed.against.xerj.range}}) |

## How the test works

- **Seven weeks pass.** In both folders the map is made first. Then files are added, changed, moved and deleted. Ten of the new or changed papers quietly overrule an older one, and three are decoys, such as a proposal that came to nothing. "Refreshed" means that an agent then brought the map up to date. "Left" means that nobody did.
- **The questions.** Phrased the way an owner would ask, with one short answer each. "Which day rate do I put on the August invoice?"
- **Fresh agents.** Each question goes to a new Claude Code session with its own copy of the folder.
- **Two models.** Both are Claude models, a mid-size one ("larger") and a small one ("smaller"). The larger one made all the maps, also those the smaller one used.
- **Scoring.** A script looks for the right answer in the last line. Every answer from the messy folders and from xerj was then read by an agent that hadn't built any of this. It could see which version an answer came from. {{JUDGED_ARCHIVER: who read the answers from Archiver's versions, and could they see the version?}}
- **Counting.** Tokens are the largest context the session reached plus everything it wrote, minus what a session that does nothing uses: {{company.larger.idle}} with the larger model, {{company.smaller.idle}} with the smaller. What the plugin adds to a session is counted against us. Cost is what Claude Code reports.
- **Not side by side.** The messy folders and xerj were tested first, Archiver's versions hours later.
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
- **But the tool was improved with the family folder in view.** Before the runs, an agent played a new user on a copy of that folder and asked questions of its own. What it found led to general changes in the skills and the script. It never saw our questions or the answers. Two of its own questions touched papers that ours rest on: the mortgage email and the allergy letter. It found that the map described that letter badly, and the skill now has a rule about it, with another example.
- The agents that made the maps never saw the questions.
- **The family folder suits version 0.2.0.** We ordered it with Excel files, HTML emails, emails with attachments and tracked changes, just when we were teaching Archiver to read those. Four of its ten questions depend on them, and two more on a scan and a photo. Real family folders have such files too, but you should know.

### How sure is this?

Ten questions asked three times are still ten questions. To see how much a result hangs on them, we drew ten questions at random from the ten, some twice and some not at all, 10,000 times. The range in brackets holds the middle 95% of the results. If it includes 0, we can't say that there is a difference. With so few questions the true range is, if anything, wider. It says nothing about other folders.

A change compares the two averages, so a question that takes a lot of work weighs more. Right answers are given as how many more or fewer there would be in 100. Where two versions got the same questions right, their range is "0 to 0". That doesn't make it certain. It only means that these ten questions can't tell them apart.

**Larger model**

{{larger.ranges}}

**Smaller model**

{{smaller.ranges}}

## What a map costs

Indexing with the script costs no tokens and no money. An agent that reads the confusing files does:

{{build}}

The larger model made these maps. Each question then costs a little less than in the messy folder, or it doesn't. This is how many questions it takes to earn the map back:

{{payback}}

Questions are cheap with the smaller model: one costs about {{company.smaller.messy.cost}} in the messy company folder. So with that model a map is worth it for the right answers, if at all, and not for the money.

## What we got wrong along the way

- **Version 0.1.0 couldn't read what we said it could.** It missed the numbers in Excel files. It couldn't search emails that are stored in encoded form, as many are. It ignored the page headers of Word files. And it put the first line of a new file into the note an agent gets at the start, without saying that it came from a file, so a stranger's email could have given the agent orders. We found all four by comparing Archiver with other tools. Our own tests, 143 of them, had missed them. Version 0.2.0 fixes them.
- **The answers were within reach.** This repository holds the answers, and an agent could have opened it during a test. We saw no agent do that, but the record of what they did was cut short, so we couldn't be sure. We hid the repository, threw the evening's runs away and asked everything again. Even then our own working notes of that evening, some with answers in them, could be read by the messy and the xerj sessions. No step we recorded goes there. {{NOTES_HIDDEN: were they hidden for the runs with Archiver's versions?}} The runs of version 0.1.0 below are from before that.
- **Our scoring was too kind.** It accepted "14 September, although 5 October was proposed" where 5 October is right, because the right date is in it. We noticed when somebody read the answers one by one.
- **The first test was too easy.** Plain text only, and nothing ever changed. Every version scored 15 out of 15. See [FINDINGS](FINDINGS.md).
- **Two of our checks were unfair.** One insisted on a folder name that nobody had asked for. One read a page margin of 720 inside a Word file as a day rate of 720 and marked down an agent without the skills. Both were fixed, and the scores corrected.
- **The first version of the script was not safe.** Four reviews found 28 problems, such as `undo` deleting text a person had added to `AGENTS.md`, and a password copied from a settings file into an index. Each one is now a test.
- **Looking by hand was not enough.** So we wrote a program that makes random edits: files renamed, copied and deleted, lines typed into indexes, old versions put back. It found three more ways to lose a description. On the version that the fourth review looked at, 205 of 300 random histories lost something. After the fixes, none of 4,700 did.

## What this doesn't show

- A map in everyday use. We measured one that was refreshed just before the questions, and one that was left alone for seven weeks. Yours will be somewhere between.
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
