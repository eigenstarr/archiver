# Contributing

Everyone is welcome. Three kinds of help matter most:

1. **A folder that breaks it.** Open an issue and describe the mess: file types, naming habits, what the agent got wrong. Please invent the names and numbers. Never post real documents.
2. **Another test folder.** All our numbers come from one invented company. A school, a household or a research group would tell us more. `benchmark/corpus.py` shows the pattern.
3. **A better skill.** Change the wording, run the skill tests, and show the numbers before and after.

## Before you open a pull request

```bash
python3 tests
```

- `scripts/folders.py` uses only what comes with Python, never goes online, and never changes a person's file. A bug that breaks that last promise comes before everything else.
- Every fix starts with a test that fails without it.
- Skills stay short. Their text costs tokens in every session.
- Report results that go against us too.

[benchmark/README.md](benchmark/README.md) explains how to rerun the measurements. They use real model sessions and cost real money: about $10 for one full round.
