# Results

25 December 2026. Every single run is in [`benchmark/results`](../benchmark/results).

## In short

| Ten unseen questions, larger model | Right | Tokens per question | | Cost per question | |
|---|---|---|---|---|---|
| Messy folder | 30/30 | 19,734 | | $0.116 | |
| Indexed by the script, no AI used | 30/30 | 14,425 | -27% | $0.085 | -27% |
| Mapped by an agent, then left for seven weeks | 30/30 | 14,017 | -29% | $0.083 | -29% |
| Mapped, and refreshed after those changes | 30/30 | 10,209 | **-48%** | $0.064 | **-44%** |

| Ten unseen questions, smaller model | Right | Tokens per question | |
|---|---|---|---|
| Messy folder | 28/30 | 17,530 | |
| Indexed by the script | 30/30 | 12,366 | -29% |
| Mapped, then left | 30/30 | 12,062 | -31% |
| Mapped and refreshed | 30/30 | 10,256 | **-41%** |

The refreshed map was cheaper on 10 of the 10 questions with the larger model, and on 9 of 10 with the smaller one.

The script was then changed to fix safety problems, so we asked the same questions again, twice each, in the indexed and refreshed folders. All 80 answers were right. The refreshed folder saved the same 48% and 41%. The folder with only the script's indexes saved 22% with the larger model and 32% with the smaller one.

## How the test works

- **The folder.** An invented landscape studio with 216 badly named files: contracts, emails, invoices and notes, as plain text, Word, PDF and photographed letters.
- **Seven weeks pass.** 23 changes are made after the folder was mapped. Ten new files quietly overrule an older one, and three are decoys, such as a proposal that was later dropped.
- **The questions.** Phrased the way an owner would ask, with one short answer each. "Which day rate do I put on the August invoice?"
- **Fresh agents.** Each question goes to a new Claude Code session with its own copy of the folder. Three sessions for every question and version.
- **Two models.** Both are Claude models, a mid-size one ("larger") and a small one ("smaller"). The maps were made by the larger one.
- **Scoring.** A script compares the last line of the answer with a key.
- **Counting.** Tokens are the largest context the session reached plus everything it wrote, minus 10,961 for a session that does nothing. The plugin's own overhead, about 590 tokens a session, is included. Cost is what Claude Code reports.

The agents that wrote the maps never saw the questions.

## Three rounds of improvement

The first eight questions were used to improve the tool, so their numbers flatter it.

| Eight questions, larger model | Messy | Indexed only | Mapped | Mapped and refreshed |
|---|---|---|---|---|
| Round 1: indexes and skills | 26,925 | 19,048 | 16,703 | 13,076 |
| Round 2: `folders find` searches inside Word and PDF | | 15,957 | 15,637 | 10,120 |
| Round 3: `folders read`, clearer start-up note | | 16,193 | 14,713 | 8,738 |

All 240 of these answers were right. From round 1 to round 3 the saving for a refreshed map went from 51% to 68%. Then a separate agent wrote ten new questions, and on those the saving was 48%. **We quote the 48%.**

The smaller model shows what a map does for accuracy. On the first eight questions, which are harder:

| Smaller model | Right | Tokens per question |
|---|---|---|
| Messy folder | 12/24 | 18,029 |
| Indexed by the script | 21/24 | 12,967 |
| Mapped, then left | 20/24 | 13,342 |
| Mapped and refreshed | 23/24 | 10,175 |

Three of the misses in both the "indexed" and "left" rows are the same question. The answer is in a photographed letter with a meaningless name, and nobody had looked at the photo yet.

## What a map costs

| | Tokens | Cost | Time |
|---|---|---|---|
| Index 216 files with the script | 0 | $0 | under a second |
| Map them with an agent | 76,261 | $0.40 | 1.5 minutes |
| Refresh after 23 changes | 58,230 | $0.27 | 1 minute |

At the unseen-question saving of $0.051 each, mapping plus one refresh is paid back after about 13 questions. No original file was changed in any of these builds, checked byte by byte.

## The filing skills

Five everyday requests, such as "write up this call and save it" and "set up a folder for our new client", three times each.

| | Checks passed |
|---|---|
| With the skills | 81/81 |
| Without | 62/81 |

Read that gap with care. 15 of the 19 misses are about keeping the index, which an agent without the skills has no reason to do. Three were a document saved at the top of the folder instead of with its client, and one was a missing header. On everything else, both did well. Token use was the same.

## What we got wrong along the way

- **The first test was too easy.** Plain text only, and nothing ever changed. Every version scored 15 out of 15. See [FINDINGS](FINDINGS.md).
- **Two of our checks were unfair.** One insisted on a folder name that nobody had asked for. One read a page margin of 720 inside a Word file as a day rate of 720 and marked down an agent without the skills. Both were fixed, and the scores corrected.
- **The first version of the script was not safe.** A review found twelve problems, such as `undo` deleting text a person had added to `AGENTS.md`. After a rewrite, a second review found eight more, such as writing an index into a disk image, which looks like a folder to a script. A third found five, such as copying a password from a settings file into an index, and a fourth found three, such as quietly reverting a correction that somebody typed by hand. Each one is now a test.
- **Looking by hand was not enough.** So we wrote a program that makes random edits: files renamed, copied and deleted, lines typed into indexes, old versions put back. It found three more ways to lose a description, for example when `contract.txt` is renamed to `contract_old.txt` and a new `contract.txt` takes its place. On the version that the fourth review looked at, 205 of 300 random histories lost something. On this one, none of 4,700 did.

## What this doesn't show

- One invented folder, one kind of business. A second, different folder is the most useful thing to add.
- 230 files. We timed the script on 20,000, but no agent has worked in a folder that size.
- Linux only. The script passes its tests on macOS and Windows too, but no agent has been measured there.
- One agent, Claude Code. Others can read the indexes, but we haven't measured them.
- The agents that wrote the folder and the questions knew roughly what the project was about, though not what was being compared.
- Nobody has used this for months on a real folder yet.
