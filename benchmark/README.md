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

The filing skills have their own tests, in [`evals/`](../evals). This runs them with and without the skills, and checks what is on disk afterwards:

```bash
python3 skill_evals.py /tmp/skill-tests/iteration-1 --reps 3
```

| Here | What it is |
|---|---|
| `corpus.py`, `generate.py` | Build the invented folder, its questions and its key |
| `household/` | Builds a second invented folder, a family's papers: `python3 household/corpus.py /tmp/household` |
| `unseen/` | Ten questions written afterwards by a separate agent. Don't tune against these |
| `results/` | Every run behind [the results](../docs/RESULTS.md) |
| `first-look/` | The earlier, easier test. The folders it used are in `prepared.tar.gz` |
