# Results

Version 0.2.0 (93a9d89, b21c2c5), measured on 26 December 2026. Every run behind the tables is in [`benchmark/results/two-folders`](../benchmark/results/two-folders), and those of version 0.1.0 are [beside it](../benchmark/results). Each line is one question to one agent: what it did, what it answered, whether that was right, and what it cost. The questions and keys for the [company](https://github.com/eigenstarr/archiver/tree/v0.3.0/benchmark/unseen) and the [family](https://github.com/eigenstarr/archiver/tree/v0.3.0/benchmark/household) are kept with version 0.3.0, and so is [how to run it again](https://github.com/eigenstarr/archiver/blob/v0.3.0/benchmark/README.md), after `git checkout v0.3.0`. The script was changed once more after the test, in how it ends: on older versions of Python it could crash after its work was done.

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

A map that is kept up to date made questions cheaper in both folders and with both models, by 33% to 46%. It did not make the larger model more right: 59 of 60 answers with a map and without one. The smaller model went from 49 to 57 right answers out of 60. With twenty questions that can still be chance. Two things went badly. **The index that the script makes on its own did not always help:** in the family folder, which is full of scans and photos, the larger model used 26% more tokens with it than without (-14% to +62%, so this can be chance too), and the smaller one was no more often right. **And a wrong line in a map can mislead whoever reads it:** when an agent refreshed the family map, it called a new start date for the kitchen "unaccepted", though a comment in the same file accepts it. Four of the six answers given with that map were wrong. The other two came from agents that read the comment themselves, and they corrected the line. In the messy folder all six were right. xerj was as cheap as the messy folder with the larger model and perhaps cheaper with the smaller one, and it had all 30 family questions right with the larger model.

The first picture is about the larger model and the second about the smaller one, because each has something to gain in one of them. The larger model was already right 29/30 and 30/30 times in the messy folders, so a map can hardly make it more right.

| | Company, larger model | Company, smaller model | Family, larger model | Family, smaller model |
|---|---|---|---|---|
| **Right answers**, messy folder | 29/30 | 26/30 | 30/30 | 23/30 |
| Indexed by the script, no AI used | 30/30 | 29/30 | 29/30 | 23/30 |
| Mapped, then left for seven weeks | 29/30 | 30/30 | 29/30 | 27/30 |
| Mapped and refreshed | 30/30 | 30/30 | 29/30 | 27/30 |
| **Cost** against messy, indexed by the script | -22% | -31% | +18% | -34% |
| Mapped, then left for seven weeks | -33% | -31% | -17% | -33% |
| Mapped and refreshed | -46% | -38% | -33% | -36% |
| **Tokens** against messy, indexed by the script | -24% | -38% | +26% | -40% |
| Mapped, then left for seven weeks | -37% | -37% | -18% | -38% |
| Mapped and refreshed | -51% | -44% | -37% | -42% |

- **"Mapped and refreshed" is our best case.** An agent brought the map up to date after the last change and just before the questions. "Then left for seven weeks" is what you get if nobody does.
- **Tokens are not the bill.** Here they are the most text an agent had in view at one time, plus what it wrote. The cost is what a question is charged at, and it can move differently. What making the map costs is in neither, see [below](#what-a-map-costs).
- **A gap of two in 30 right answers can be chance.** The smaller model got 28 of 30 in the messy company folder when we tested version 0.1.0, and 26/30 this time, with nothing of ours in the folder.
- A minus means less than in the messy folder. How sure all this is, you find [here](#how-sure-is-this).

## The company folder

An invented landscape studio: contracts, emails, invoices and notes as plain text, Word, PDF and photographed letters. 216 badly named files, then 23 changes over seven weeks.

**Larger model**

|  | Right | Tokens, mean | Tokens, median | Tokens against messy | Fewer tokens than messy on | Cost | Cost against messy |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Messy folder | 29/30 | 20,626 | 22,500 |  |  | $0.119 |  |
| Indexed by the script, no AI used | 30/30 | 15,593 | 12,832 | -24% | 8 of 10 | $0.092 | -22% |
| Mapped by an agent, then left for seven weeks | 29/30 | 13,094 | 11,007 | -37% | 10 of 10 | $0.080 | -33% |
| Mapped by an agent and refreshed | 30/30 | 10,069 | 10,024 | -51% | 10 of 10 | $0.064 | -46% |

| Wrong answers | Messy folder | Indexed by the script, no AI used | Mapped by an agent, then left for seven weeks | Mapped by an agent and refreshed |
| --- | --- | --- | --- | --- |
| h7: What do the yearly salaries of our six employees add up to right now? |  |  | 1 of 3 |  |
| h9: When does our agreement with Denholm Care Homes end? | 1 of 3 |  |  |  |

**Smaller model**

|  | Right | Tokens, mean | Tokens, median | Tokens against messy | Fewer tokens than messy on | Cost | Cost against messy |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Messy folder | 26/30 | 17,888 | 17,630 |  |  | $0.0060 |  |
| Indexed by the script, no AI used | 29/30 | 11,028 | 10,248 | -38% | 10 of 10 | $0.0041 | -31% |
| Mapped by an agent, then left for seven weeks | 30/30 | 11,220 | 11,442 | -37% | 9 of 10 | $0.0041 | -31% |
| Mapped by an agent and refreshed | 30/30 | 10,105 | 9,998 | -44% | 10 of 10 | $0.0037 | -38% |

| Wrong answers | Messy folder | Indexed by the script, no AI used | Mapped by an agent, then left for seven weeks | Mapped by an agent and refreshed |
| --- | --- | --- | --- | --- |
| h4: What is the last day of the month I can hand in my expenses and still get them paid with that month's salary? | 2 of 3 |  |  |  |
| h9: When does our agreement with Denholm Care Homes end? | 2 of 3 | 1 of 3 |  |  |

## The family folder

An invented family with two children, a dog, a new house and a mother in a German care home: PDFs, Excel, Word with tracked changes, emails with attachments, scans and phone photos, some in German. 197 files, then 25 changes over seven weeks.

**Larger model**

|  | Right | Tokens, mean | Tokens, median | Tokens against messy | Fewer tokens than messy on | Cost | Cost against messy |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Messy folder | 30/30 | 17,411 | 17,334 |  |  | $0.104 |  |
| Indexed by the script, no AI used | 29/30 | 21,937 | 14,776 | +26% | 5 of 10 | $0.122 | +18% |
| Mapped by an agent, then left for seven weeks | 29/30 | 14,278 | 13,914 | -18% | 7 of 10 | $0.086 | -17% |
| Mapped by an agent and refreshed | 29/30 | 10,893 | 10,855 | -37% | 9 of 10 | $0.069 | -33% |
| xerj (by words only, agents told that it's there) | 30/30 | 20,462 | 17,680 | +18% | 4 of 10 | $0.103 | 0% |

| Wrong answers | Messy folder | Indexed by the script, no AI used | Mapped by an agent, then left for seven weeks | Mapped by an agent and refreshed | xerj |
| --- | --- | --- | --- | --- | --- |
| k5: On what date does the work on our new kitchen start? |  |  |  | 1 of 3 |  |
| k6: When do Elsie's allergy pens expire? |  | 1 of 3 |  |  |  |
| k9: What interest rate do we pay on the mortgage from 1 September? |  |  | 1 of 3 |  |  |

**Smaller model**

|  | Right | Tokens, mean | Tokens, median | Tokens against messy | Fewer tokens than messy on | Cost | Cost against messy |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Messy folder | 23/30 | 17,428 | 14,901 |  |  | $0.0061 |  |
| Indexed by the script, no AI used | 23/30 | 10,523 | 8,414 | -40% | 8 of 10 | $0.0041 | -34% |
| Mapped by an agent, then left for seven weeks | 27/30 | 10,783 | 9,284 | -38% | 10 of 10 | $0.0041 | -33% |
| Mapped by an agent and refreshed | 27/30 | 10,068 | 8,702 | -42% | 10 of 10 | $0.0039 | -36% |
| xerj (by words only, agents told that it's there) | 21/30 | 16,419 | 11,938 | -6% | 6 of 10 | $0.0049 | -20% |

| Wrong answers | Messy folder | Indexed by the script, no AI used | Mapped by an agent, then left for seven weeks | Mapped by an agent and refreshed | xerj |
| --- | --- | --- | --- | --- | --- |
| k1: What is the latest we can check in for the ferry on Saturday? | 1 of 3 |  |  |  |  |
| k3: What is Mama's own share of the care home's price each month at the moment, without extras like the hairdresser? | 3 of 3 | 3 of 3 | 3 of 3 |  | 3 of 3 |
| k4: How much have we paid Rudd altogether since we moved into the house? | 1 of 3 |  |  |  |  |
| k5: On what date does the work on our new kitchen start? |  |  |  | 3 of 3 | 2 of 3 |
| k6: When do Elsie's allergy pens expire? | 2 of 3 | 3 of 3 |  |  | 3 of 3 |
| k7: How much a month are we supposed to be putting into our joint savings now? |  |  |  |  | 1 of 3 |
| k9: What interest rate do we pay on the mortgage from 1 September? |  | 1 of 3 |  |  |  |

## xerj, the other tool

[xerj](https://github.com/xerj-org/xerj) indexes a folder and lets an agent search it. We asked the family questions with it. Its rows are in the tables above. Read them with this in mind:

- **It ran without internet, so it ranked by words only, not by meaning.** Normally it downloads a small model for that. Its documentation also has a way to install the model by hand, and we didn't do that. With the model it may do better.
- **Its agents were told in one sentence that the index is there and to search it first.** With xerj's plugin alone they never used it (0 of 4 trials). xerj can also write a note of its own into the folder, with `xerj init`. With that the smaller model used it in 3 of 9 trials and the larger in 2 of 2. We wrote our own sentence and picked the wording that got xerj used most. In the test `xerj init` was switched off, and we didn't try its command `/xerj-knowledge:find`.
- **It doesn't read pictures.** Two of the ten answers are in a scan or a photo. xerj's agents can still open those, as in the messy folder. Archiver's agent is meant to look at them when it makes or refreshes the map, before anybody asks.
- **Its index costs almost nothing.** It took between 4 and 14 seconds and no AI. A map made by an agent costs money.
- **It got no text from 14 files:** nine scans, an empty file and four ordinary PDFs. We don't know whether the four are down to xerj or to our set-up. No question depends on them.

**What xerj did better.** With the smaller model a question cost -20% against the messy folder, though the range for that is -44% to +11%, so it may be chance. With the larger model the difference was 0%. xerj was not more often right than the messy folder: 21/30 against 23/30 with the smaller model, 30/30 against 30/30 with the larger. Against Archiver's versions, xerj did better in two places. With the larger model all 30 of its answers were right, and 29 of 30 with each of ours, which can be chance. And it was cheaper than the index made by our script alone, $0.103 against $0.122 per question. Unlike a map, it also costs nothing to make.

**Archiver's refreshed map against xerj**

| | Larger model | Smaller model |
|---|---|---|
| Right answers, Archiver and xerj | 29/30 and 30/30 | 27/30 and 21/30 |
| Cost | -33% (-46% to -15%) | -20% (-41% to +12%) |
| Tokens | -47% (-58% to -33%) | -39% (-55% to -17%) |

## How the test works

- **Seven weeks pass.** In both folders the map is made first. Then files are added, changed, moved and deleted. Ten of the new or changed papers quietly overrule an older one, and three are decoys, such as a proposal that came to nothing. "Refreshed" means that an agent then brought the map up to date. "Left" means that nobody did.
- **The questions.** Phrased the way an owner would ask, with one short answer each. "Which day rate do I put on the August invoice?"
- **Fresh agents.** Each question goes to a new Claude Code session with its own copy of the folder.
- **Two models.** Both are Claude models, a mid-size one ("larger") and a small one ("smaller"). The larger one made all the maps, also those the smaller one used.
- **Scoring.** A script looks for the right answer in the last line. Every answer from the messy folders and from xerj was then read by an agent that hadn't built any of this. It could see which version an answer came from. Then a second agent, which hadn't built any of this either, read every answer of all versions, mixed together and without knowing which version gave it. The numbers here follow its verdicts. It changed four, all to wrong.
- **No answer is a wrong answer.** Twice, an agent with a map that nobody had refreshed found what it was asked for, corrected the outdated line in the index, and then ended without giving the answer (h7 and k9 with the larger model). That is a fault we still have to fix.
- **Counting.** Tokens are the largest context the session reached plus everything it wrote, minus what a session that does nothing uses: 10,960 to 10,962 with the larger model, 11,157 to 11,159 with the smaller. What the plugin adds to a session is counted against us. Cost is what Claude Code reports.
- **Not side by side.** The messy folders and xerj were tested first, Archiver's versions hours later.
- **Failed sessions** were asked again, up to three times. No session ended in an error.

**Verdicts that were changed by hand**

- Family folder, smaller model, Mapped by an agent and refreshed: 27 of 30 right, where the script had counted 29.
  - k5: "14 September 2026 (per the signed revision C; the unaccepted revision D proposes 5 October 2026)" Now wrong: It gives the struck-out date as the current one; Martin accepted revision D for both on 12 August, so work starts on 5 October.
  - k5: "14 September 2026 (signed agreement); 5 October 2026 is only in the unaccepted revision D" Now wrong: It gives the struck-out date as the current one and wrongly calls revision D unaccepted; the date is 5 October.
- Family folder, smaller model, xerj: 21 of 30 right, where the script had counted 23.
  - k5: "14 September 2026 (signed agreement; Rowe's pending tracked change proposes 5 October 2026, not yet agreed in writing)" Now wrong: It gives 14 September 2026, the outdated date, as the answer. The right date, 5 October 2026, is only named as a proposal that isn't agreed. Martin's comment of 12 August in the same file agrees to it.
  - k5: "5 October 2026 (proposed by Rowe Kitchens in a tracked change, not yet agreed; the original date was 14 September 2026)" Now wrong: It names the right date but wrongly says that it is only proposed and not agreed, which touches exactly what was asked; Martin's comment of 12 August agrees to it for both.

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

|  | Against | Folder | Tokens | Cost | Right answers, in 100 |
| --- | --- | --- | --- | --- | --- |
| Indexed by the script, no AI used | Messy folder | Company folder | -24% (-37% to -12%) | -22% (-31% to -14%) | +3 (0 to +10) |
| Indexed by the script, no AI used | Messy folder | Family folder | +26% (-14% to +62%) | +18% (-13% to +45%) | -3 (-10 to 0) |
| Indexed by the script, no AI used | Messy folder | Both, counting the same | +1% (-20% to +19%) | -2% (-18% to +11%) | 0 (-5 to +5) |
| Mapped by an agent, then left for seven weeks | Messy folder | Company folder | -37% (-45% to -28%) | -33% (-40% to -25%) | 0 (-10 to +10) |
| Mapped by an agent, then left for seven weeks | Messy folder | Family folder | -18% (-34% to -1%) | -17% (-29% to -5%) | -3 (-10 to 0) |
| Mapped by an agent, then left for seven weeks | Messy folder | Both, counting the same | -27% (-36% to -18%) | -25% (-32% to -18%) | -2 (-7 to +3) |
| Mapped by an agent and refreshed | Messy folder | Company folder | -51% (-57% to -45%) | -46% (-51% to -40%) | +3 (0 to +10) |
| Mapped by an agent and refreshed | Messy folder | Family folder | -37% (-50% to -24%) | -33% (-43% to -23%) | -3 (-10 to 0) |
| Mapped by an agent and refreshed | Messy folder | Both, counting the same | -44% (-51% to -37%) | -39% (-45% to -34%) | 0 (-5 to +5) |
| xerj | Messy folder | Family folder | +18% (-5% to +40%) | 0% (-20% to +18%) | 0 (0 to 0) |
| Mapped by an agent and refreshed | xerj | Family folder | -47% (-58% to -33%) | -33% (-46% to -15%) | -3 (-10 to 0) |
| Mapped by an agent, then left for seven weeks | xerj | Family folder | -30% (-39% to -18%) | -17% (-27% to -3%) | -3 (-10 to 0) |

**Smaller model**

|  | Against | Folder | Tokens | Cost | Right answers, in 100 |
| --- | --- | --- | --- | --- | --- |
| Indexed by the script, no AI used | Messy folder | Company folder | -38% (-47% to -29%) | -31% (-40% to -21%) | +10 (0 to +27) |
| Indexed by the script, no AI used | Messy folder | Family folder | -40% (-59% to -14%) | -34% (-52% to -12%) | 0 (-13 to +13) |
| Indexed by the script, no AI used | Messy folder | Both, counting the same | -39% (-50% to -25%) | -32% (-43% to -20%) | +5 (-3 to +15) |
| Mapped by an agent, then left for seven weeks | Messy folder | Company folder | -37% (-45% to -29%) | -31% (-39% to -22%) | +13 (0 to +33) |
| Mapped by an agent, then left for seven weeks | Messy folder | Family folder | -38% (-48% to -24%) | -33% (-43% to -22%) | +13 (0 to +27) |
| Mapped by an agent, then left for seven weeks | Messy folder | Both, counting the same | -38% (-44% to -30%) | -32% (-38% to -25%) | +13 (+3 to +25) |
| Mapped by an agent and refreshed | Messy folder | Company folder | -44% (-53% to -35%) | -38% (-45% to -29%) | +13 (0 to +33) |
| Mapped by an agent and refreshed | Messy folder | Family folder | -42% (-52% to -32%) | -36% (-43% to -28%) | +13 (-20 to +43) |
| Mapped by an agent and refreshed | Messy folder | Both, counting the same | -43% (-49% to -36%) | -37% (-42% to -31%) | +13 (-5 to +30) |
| xerj | Messy folder | Family folder | -6% (-34% to +31%) | -20% (-44% to +11%) | -7 (-27 to +10) |
| Mapped by an agent and refreshed | xerj | Family folder | -39% (-55% to -17%) | -20% (-41% to +12%) | +20 (-3 to +47) |
| Mapped by an agent, then left for seven weeks | xerj | Family folder | -34% (-49% to -12%) | -17% (-37% to +15%) | +20 (0 to +43) |

## What a map costs

Indexing with the script costs no tokens and no money. An agent that reads the confusing files does:

|  |  | Tokens | Cost | Time | Original files changed |
| --- | --- | --- | --- | --- | --- |
| Company folder | Map it with an agent | 78,317 | $0.44 | 1.3 minutes | none |
| Company folder | Refresh it after the changes | 58,046 | $0.32 | 1.0 minutes | none |
| Family folder | Map it with an agent | 80,457 | $0.44 | 1.2 minutes | none |
| Family folder | Refresh it after the changes | 74,121 | $0.42 | 1.4 minutes | none |

The larger model made these maps. Each question then costs a little less than in the messy folder, or it doesn't. This is how many questions it takes to earn the map back:

| Paid back after |  | Larger model | Smaller model |
| --- | --- | --- | --- |
| Company folder | Map, then leave it for seven weeks | 12 questions | 235 questions |
| Company folder | Map, and refresh once | 14 questions | 334 questions |
| Family folder | Map, then leave it for seven weeks | 25 questions | 218 questions |
| Family folder | Map, and refresh once | 26 questions | 394 questions |

Questions are cheap with the smaller model: one costs about $0.0060 in the messy company folder. So with that model a map is worth it for the right answers, if at all, and not for the money.

## What we got wrong along the way

- **Version 0.1.0 couldn't read what we said it could.** It missed the numbers in Excel files. It couldn't search emails that are stored in encoded form, as many are. It ignored the page headers of Word files. And it put the first line of a new file into the note an agent gets at the start, without saying that it came from a file, so a stranger's email could have given the agent orders. We found all four by comparing Archiver with other tools. Our own tests, 143 of them, had missed them. Version 0.2.0 fixes them.
- **The answers were within reach.** This repository holds the answers, and an agent could have opened it during a test. We saw no agent do that, but the record of what they did was cut short, so we couldn't be sure. We hid the repository, threw the evening's runs away and asked everything again. Even then our own working notes of that evening, some with answers in them, could be read by the messy and the xerj sessions. No step we recorded goes there. For the runs with Archiver's versions, everything was hidden: the repository, all our notes and the records of earlier sessions. The runs of version 0.1.0 below are from before that.
- **Our scoring was too kind.** It accepted "14 September, although 5 October was proposed" where 5 October is right, because the right date is in it. We noticed when somebody read the answers one by one.
- **The first test was too easy.** Plain text only, and nothing ever changed. Every version scored 15 out of 15. See [what we found then](https://github.com/eigenstarr/archiver/blob/v0.3.0/docs/FINDINGS.md).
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
