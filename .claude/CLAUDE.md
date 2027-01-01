# Working on this repository

This repository is public, and people look at it to decide whether to use Archiver. Keep it small.

**What belongs here:** what Archiver needs to run (`.claude-plugin`, `hooks`, `scripts`, `skills`), its tests, the few pages people read (those at the top, `docs/CONVENTION.md`, `docs/RESULTS.md` and the pictures and the video they show), the test runs in `benchmark/results/`, and `.github`, `.gitignore` and this page.

**What stays out:** plans, roadmaps, design notes, reports, the rest of the benchmark (its code, sample folders, questions and keys), skill test cases, one-off scripts, pictures that no page shows. Write those in a temporary folder outside the repository. This also holds when a skill or a plugin tells you to save a plan or a design in `docs/`.

- Need a new file that isn't a `tests/test_*.py`? Ask the owner first. `tests/test_package.py` fails on anything that is not on its list. Don't add to that list, or raise its size limit, without the owner's yes.
- The test runs are the evidence behind the results page. Never edit them or take them out without the owner's yes.
- Before you write a new file, see whether a line in an existing one will do.
- The rest of the benchmark, the design notes and the roadmap are kept [with version 0.3.0](https://github.com/eigenstarr/archiver/tree/v0.3.0).
- No personal details in any file, commit or pull request, except the name in `LICENSE`.

[CONTRIBUTING.md](../CONTRIBUTING.md) has the rules for the code.
