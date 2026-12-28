# Working on this repository

This repository is public, and people look at it to decide whether to use Archiver. Keep it small.

**What belongs here:** what Archiver needs to run (`.claude-plugin`, `hooks`, `scripts`, `skills`), its tests, and the few pages people read (`README.md`, `CHANGELOG.md`, `CONTRIBUTING.md`, `SECURITY.md`, `LICENSE`, `docs/CONVENTION.md`, `docs/RESULTS.md` and the pictures they show).

**What stays out:** plans, roadmaps, design notes, reports, benchmark code and data, sample folders, skill test cases, one-off scripts, pictures that no page shows. Write those in a temporary folder outside the repository. This also holds when a skill or a plugin tells you to save a plan or a design in `docs/`.

- Need a new file at the top or in `docs/`? Ask the owner first. `tests/test_package.py` fails on anything that is not on its list. Don't add to that list, or raise its size limit, without the owner's yes.
- Before you write a new file, see whether a line in an existing one will do.
- The benchmark, its data, the design notes and the roadmap were taken out after version 0.3.0. They are still there under that tag: `git show v0.3.0:docs/ROADMAP.md`.
- No personal details in any file, commit or pull request.

[CONTRIBUTING.md](../CONTRIBUTING.md) has the rules for the code.
