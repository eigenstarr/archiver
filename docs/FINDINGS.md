# The first, easier test (25 December 2026)

This came before the tool existed. It is why we index folders and don't reorganize them. For the current numbers, see [RESULTS](RESULTS.md).

## The test
216 invented company files (about 155,000 tokens), 15 questions, three versions of the same folder.
Two fresh agents per version. They were not told it was a comparison. The agents that wrote
the maps and reorganized the folders never saw the questions.

| Version | Correct | Tokens used, run 1 / run 2 | Average | Against messy | One-off cost to prepare |
|---|---|---|---|---|---|
| Messy | 15/15, 15/15 | 38,647 / 36,785 | 37,716 | | 0 |
| Messy + map files | 15/15, 15/15 | 34,504 / 25,386 | 29,945 | -21% | 81,765 |
| Fully reorganized | 15/15, 15/15 | 33,475 / 32,123 | 32,799 | -13% | 88,646 |

Tokens are the total reported per agent, minus 75,312 for an agent that did nothing. They may not equal billed tokens.
At these averages the preparation pays for itself after about 11 sessions (maps) or 18 (reorganized), ignoring upkeep.

### What this does not show
- Two runs per version is too few. The two map runs differ by 9,000 tokens, more than the average saving.
- Accuracy hit the ceiling. The questions were too easy to separate the three versions.
- Everything was searchable text. Scans, photos and PDFs, where names and maps should matter most, were not tested.
- All 15 questions were asked in one go. One question per session is more realistic.
- Both preparing agents copied facts (rates, dates, salaries) into maps or file names. That saves tokens and is also what goes stale.
- Nothing changed after preparation, so stale maps were not tested.

## What others have measured
"Read" means the authors' own repository was opened. "Summary" means only a search summary was seen: check before quoting.
- Librarian Agents (read): flattening a folder tree cost 51% more navigation tokens; shuffling files into wrong folders cut accuracy 4.1 points. https://github.com/teresaz05/librarian-agents
- The Cost of Remembering (read, self-reported): an agent's own filed notes matched full-history accuracy with 97% fewer tokens read. https://github.com/RinDig/cost-of-remembering
- Filesystem memory (summary): only moving files into folders saved about 10%; no organization reliably improved answers. https://arxiv.org/abs/2607.26637
- AGENTS.md study (summary): files written by an AI raised cost 20-23% with no clear gain, on code. https://arxiv.org/abs/2602.11988
- Stale instruction files (summary): agents followed the stale file 90% of the time. https://arxiv.org/abs/2610.30571

## Closest projects (stars on 25 December 2026)
| Project | Stars | Overlap | What it leaves open |
|---|---|---|---|
| claude-obsidian | 17,326 | Agent files your sources into linked notes, originals kept | An Obsidian vault for knowledge, not a map of existing folders |
| Local-File-Organizer | 3,395 | Sorts files with a local model | Moves files; last pushed October 2024 |
| ai-file-sorter | 1,999 | Desktop app that sorts and renames, with preview | Moves files; no map for agents |
| Open Knowledge Format | 886 | An index.md per folder, status, superseded_by, stale_after | No rule for where new files go or what is off limits; status covers notes, not PDFs |
| ProjectAtlas | 519 | Saves tokens with a repository map | Code only |
| llmfs | 0 | Very close: rules, index and inbox kept in the folder itself | README shows no measurements |

## Run it again

```bash
python3 benchmark/generate.py OUT_DIR
```

```bash
python3 benchmark/score.py benchmark/first-look/key.json benchmark/first-look/answers/*.json
```
