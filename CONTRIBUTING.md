# Contributing

Everyone is welcome. Two kinds of help matter most:

1. **A folder that breaks it.** Open an issue and describe the mess: file types, naming habits, what the agent got wrong. Please invent the names and numbers. Never post real documents.
2. **A better skill.** Change the wording, try it on an invented folder, and say what got better and what got worse.

## Before you open a pull request

```bash
python3 tests
```

- `scripts/folders.py` uses only what comes with Python, never goes online, and never changes a person's file. A bug that breaks that last promise comes before everything else.
- Change `scripts/folders.py`, never the copies in `skills/`. Then run `python3 scripts/sync.py`, which copies it into every skill. Each skill needs its own, because most installers copy one skill's folder at a time.
- Every fix starts with a test that fails without it.
- Skills stay short. Their text costs tokens in every session.
- Report results that go against us too.
- Keep the repository small. It holds what Archiver needs to run, its tests, the pages people read, and the runs behind our numbers. Plans, test folders and benchmark code stay out. A test checks this.

The runs behind our numbers are in [`benchmark/results`](benchmark/results). Please leave them as they are. Kept with version 0.3.0: the [code and questions](https://github.com/eigenstarr/archiver/tree/v0.3.0/benchmark) that made them, the [design notes](https://github.com/eigenstarr/archiver/blob/v0.3.0/docs/DESIGN.md), the [roadmap](https://github.com/eigenstarr/archiver/blob/v0.3.0/docs/ROADMAP.md) and the [skill test cases](https://github.com/eigenstarr/archiver/tree/v0.3.0/evals).
