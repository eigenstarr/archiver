# Run it again

You need Claude Code, signed in, and `pdftotext`. These are real model sessions: one full round is about 120 sessions and $10. Add `--model` to choose the model.

```bash
cd benchmark
pip install -r requirements.txt
```

Build the invented company, before and after its seven weeks of changes:

```bash
python3 corpus.py /tmp/corpus
```

Let an agent map it, then refresh it after the changes:

```bash
python3 prepare.py /tmp/corpus /tmp/versions
```

Ask the questions, three times each, for every version:

```bash
python3 run.py --out /tmp/results.jsonl \
  --questions unseen/questions.json --key unseen/key.json \
  --version messy=/tmp/versions/messy \
  --version listed=/tmp/versions/listed+plugin \
  --version mapped=/tmp/versions/mapped+plugin \
  --version refreshed=/tmp/versions/refreshed+plugin
```

On Linux, as root, set `PRIVATE_TMP=1` for all of these commands. Agents leave notes and scripts in `/tmp`, where a later session could find them, and the answers are in this repository. With the setting, every session gets an empty `/tmp` of its own and can't see the repository. Keep the folder versions, the questions and the key in `/tmp`, so that no agent can come across them.

Make the tables and the pictures. `add` keeps the runs together with which folder and model they are from:

```bash
python3 report.py add /tmp/kept --folder company --model larger /tmp/results.jsonl --build /tmp/versions/build.json
python3 report.py /tmp/kept
python3 ../docs/images/make_charts.py /tmp/kept --out /tmp/pictures
```

Our own runs are in `results/two-folders`, so `python3 report.py results/two-folders` prints the tables we publish, without asking any agent.

The filing skills have their own tests, in [`evals/`](../evals). This runs them with and without the skills, and checks what is on disk afterwards:

```bash
python3 skill_evals.py /tmp/skill-tests/iteration-1 --reps 3
```

| Here | What it is |
|---|---|
| `corpus.py`, `generate.py` | Build the invented folder, its questions and its key |
| `household/` | Builds a second invented folder, a family's papers: `python3 household/corpus.py /tmp/household` |
| `rival_xerj.py` | The same questions with xerj instead of Archiver |
| `report.py` | Turns runs into the tables of the results page, with a range that says how sure they are |
| `unseen/` | Ten questions written afterwards by a separate agent. Don't tune against these |
| `results/` | Every run behind [the results](../docs/RESULTS.md) |
| `first-look/` | The earlier, easier test. The folders it used are in `prepared.tar.gz` |

## Compare with xerj

[xerj](https://github.com/xerj-org/xerj) is a local search engine with a Claude plugin for documents. This asks the same questions in sessions that have xerj instead of Archiver. Install xerj, clone its repository for the plugin, and use the same results file, so that one table shows them all:

```bash
python3 rival_xerj.py --out /tmp/results.jsonl \
  --questions unseen/questions.json --key unseen/key.json \
  --folder /tmp/versions/messy --plugin /tmp/xerj/plugins/xerj-knowledge
```

Run it before or after `run.py`, not at the same time. Every session gets its own copy of the folder and its own xerj server, with the folder already indexed. The time that took is in the results and isn't charged to the agent. The agent is also told that the index exists: in our four trials without that, it never used xerj. `--untold` leaves that out.

xerj normally downloads a small model so it can also search by meaning. We ran it without internet, so ours ranked by words only. Yours may do better.
