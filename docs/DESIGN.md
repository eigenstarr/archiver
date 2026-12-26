# Agent-friendly folders: design

Written on 25 December 2026, before the tool was built. It is kept as the record of why things are the way they are. [CONVENTION](CONVENTION.md) says how it works today, and [RESULTS](RESULTS.md) says how it tested.

## What changed since

- **Every folder has an index**, not only folders with 8 files or more. The owner asked for this. It costs nothing, because the script writes the lines.
- **It is a set of skills.** `make-file`, `make-folder`, `map-folder`, `find-file` and `refresh-map` teach the agent. The script does the part that needs no judgment.
- **`folders find` and `folders read` were added after the first test round.** Agents kept opening Word and PDF files one at a time, because a text search can't see inside them.
- **The script does read file contents**, to give each file a line from its first words. It still never uses AI or the network.
- **The bar was met with the larger model, by a map that is kept up to date.** At least 20% fewer tokens: 51% and 37% in the two test folders. No more wrong answers: one in 60, the same as without a map. Paid back within 50 questions: after 14 and 26. With the smaller model it takes hundreds of questions, so there the bar was not met.
- **Maps that copy facts were not tested against maps that point to them.** That choice still rests on judgment.

Lines marked **(call)** were decided by Claude, not by the project owner, and can be changed.

## Why this exists

In the owner's words: find a way to structure folders that saves tokens and makes it easier for agents to read and organize their own files. It is open source, for the community, not a startup, and it needs to be good.

Today an agent that opens an ordinary folder lists it, searches it and opens files until it is confident. It repeats that work every session. Names like `contract_final_v2` don't say which file counts.

## Who it is for

First, a person who already uses an AI agent that can read files on their computer, and points it at a folder of ordinary documents. **(call)** Shared company drives come later, because they need real permissions.

## Goals

1. Fewer tokens in total, counting the cost of making and maintaining the maps.
2. Answers at least as accurate as without it, including after files have changed.
3. An agent knows where to put a new file, and where its own notes and output belong.
4. Any agent that can read files benefits, with no plug-in required to read.
5. Claims are backed by a benchmark that anyone can rerun.

## Not goals

- A file explorer app, a search engine, a hosted service.
- A new file format. We follow Open Knowledge Format (OKF).
- Moving or renaming people's existing files. **(call)** The first test favoured maps slightly, and moving files breaks links and habits.
- Security. Off-limits rules are requests that a well-behaved agent follows.

## What would make it a failure even if it works

- A map that is confidently wrong.
- Maps that cost more than they save.
- A benchmark tuned to make us look good.
- Something people have to maintain by hand.

## Approaches considered

| Approach | For | Against |
|---|---|---|
| **Build on OKF (picked by the owner)** | Open (Apache-2.0), already has a per-folder `index.md`, status and review dates. No rival standard to promote | Young. Version 0.3 made two breaking changes. We depend on it |
| Design our own format | Full control | We would have to persuade every tool and person to adopt it |
| Join a similar project such as llmfs | Closest to the idea | Its own protocol rather than OKF, and its README shows no measurements |

## What it looks like

```
Company/
  index.md                     start here: what is where, by subject
  AGENTS.md                    rules: where new files go, what is off limits
  Clients/Acme/
    index.md                   one line per file or group of files
    contract_final_v2.pdf      people's files: untouched
    scan_20251114.pdf
  Downloads/ ...
  agent/                       the agent's own files: strict layout
    index.md
    notes/acme.md              one note per subject, kept up to date
    work/2026-07-02-acme-renewal/   one folder per task
  .archiver/state.json    the tool's records, hidden, ignored by OKF
```

`Clients/Acme/index.md`:

```
# Contracts

* [Signed contract](contract_final_v2.pdf) - in force (check after 2027-09-30). Day rate changed by the [November 2025 letter](scan_20251114.pdf)
* [Older draft](contract_final.pdf) - replaced, don't use
* [Unsigned copy](contract%20copy.pdf) - probably a draft (unconfirmed)
```

## The convention

Follows OKF 0.3, pinned. OKF's own rules win wherever the two overlap. OKF does not allow fields in folder-level `index.md` files, so status is written in words.

**People's files**
1. They stay where they are, with their names and contents unchanged.
2. The top `index.md` is always present, declares `okf_version: "0.3"`, and is organized by subject, since one subject is often spread over several folders.
3. A folder gets its own `index.md` only when it holds enough files to be worth one. **(call)** Start at 8 and let the benchmark set the number. Smaller folders are covered by their parent.
4. **Maps point to facts, they don't repeat them.** Write "the current day rate is in this letter", not the rate. **(call)** This costs one more read, but a copied fact goes stale silently. It also keeps salaries and the like out of the maps: in our first test the maps did copy a salary.
5. Fixed words for status: `in force`, `draft`, `replaced`, `duplicate`, plus `(unconfirmed)` for a guess and `(changed since described)` for a file edited after its line was written.
   Where a status will run out, the line carries `(check after YYYY-MM-DD)`. This is the one kind of date a map repeats, because a script can check it. **(call)**
6. Similar files share one line, such as "Invoices 703 to 713".

**Rules, in `AGENTS.md`**
1. Start at `index.md`. Open the file before stating a fact from it.
2. Where new files go: a short table of kind of file, folder and name pattern, drafted from how the folder is already used and approved by the person.
3. Off limits: folders not to read, and folders not to change.
4. After adding or changing a file, update its line.

**The agent's own files, in `agent/`**
1. `notes/`: one Markdown note per subject. These are OKF documents with `type`, `description`, `sources` that link to the originals, `generated`, and `stale_after` only when a real review date is known.
   Notes hold what the agent worked out: conclusions, decisions, open questions. They may mention a fact only with a link to its source, and the agent opens that source before relying on it. When a source changes, `check` flags the note. **(call)**
2. `work/`: one folder per task, named `YYYY-MM-DD-subject`. Finished documents the person wants move to the person's folders under the filing rules, when the person says so.
3. An outdated note is marked `deprecated` with `superseded_by`, not left to contradict the new one.

## The tool

A script does everything that needs no judgment, so it costs no tokens. The agent only writes descriptions. The script never calls an AI model, never uses the network, and reads file contents only to fingerprint them.

| Command | What it does |
|---|---|
| `init` | Lists files, finds exact duplicates, and gives the agent a short worklist. Writes nothing until the person approves |
| `describe` | Records the agent's line for a file, so the tool knows the agent wrote it |
| `update` | Finds what was added, changed, moved or removed since last time, fixes what it can (moved, removed, duplicate), and lists only the files that need a new description |
| `check` | Read-only. One line when all is well. Otherwise lists changed files, broken links and missing entries |

- **Pay as you go (call).** Describing everything up front was the biggest cost in the first test. `init` describes only the top map and the confusing cases, such as several versions of one document. Every other file is listed by name and gets its line the first time an agent opens it for some other reason.
- **At the start of a session** an agent runs `check`, through `AGENTS.md`. It treats new and changed files as unknown and opens them if they bear on the question. It answers first, then refreshes the lines of files it opened anyway. The person agrees to this once, at `init`, and only map files are ever written. **(call)**
- **A new file can make an old line wrong.** When a file arrives, `check` also lists the lines about the same subject, so the agent looks again at "in force" on the contract a new letter may have changed. It does the same when a `check after` date passes. **(call)**
- `update` marks a changed file `(changed since described)` straight away, so the map warns the reader even before anyone redescribes it.
- If an agent can't run commands, the maps still work, just without the freshness check.
- When two files could both be the current one, the agent asks the person, a few questions at a time. Unanswered ones stay `(unconfirmed)`.
- It never overwrites an `index.md` or `AGENTS.md` it didn't write. It says so and asks. Any line changed without `describe` counts as the person's: it is kept, and if its file changes the agent asks before rewording it. **(call)**
- `undo` removes everything the tool added. **(call)**
- Files it can't describe, such as scans that the agent can't see, are listed as `not read`.

An agent skill (`SKILL.md`) goes with it and explains how to write good descriptions and when to ask.

**How it's made (calls):** Python 3.11 or later with no other dependencies, one command to install, tested on macOS, Windows and Linux. MIT licence.

## The benchmark

The first round is in [FINDINGS](FINDINGS.md). It showed a saving of about 21% for maps, with two runs per version and questions that were too easy. The next round fixes that.

**First pass, kept small (calls).** Three versions: messy; maps that point to facts (this design); maps that copy facts. All three are tested after about 10% of the files have changed, because that is real life and the hardest case for a map. Half the changes are new files that override old ones. Both map versions run with `check`.

- 8 questions, one per session, 3 runs each: 72 agent sessions, one model. In this environment each agent starts with about 75,000 tokens of fixed overhead, so expect roughly 6 million tokens, most of it overhead. Try a leaner set-up first to bring that down.
- Harder questions, including ones where the obvious file is wrong.
- About a third of the files become real PDFs and Word documents, and about ten become image-only scans.
- A small prototype of `check` is written for this. It is not the finished tool.

**Second pass, before any public claim:** more runs, a second model, a second and different kind of folder, maps used without `check`, filing new files in the right place, and the agent's own notes.

**Rules**
- Report every run and the spread, not only averages.
- Count tokens for building and upkeep as well as answering.
- Whoever prepares the folders never sees the questions.
- Publish results that go against us.
- Ship the script that runs the agents, so others can repeat it.

**The bar for going ahead (call).** All three, on the first pass:
1. At least 20% fewer tokens per session than messy, after subtracting the fixed overhead.
2. No more wrong answers than messy.
3. Building plus upkeep is paid back within 50 one-question sessions.

If the design misses the bar, we change the design before building the tool, and publish what we learned.

## Order of work

1. **Prove it.** Write the maps for the test folder by the rules above, run the first pass, and compare with the bar.
2. **Build it.** The convention as a short document, the tool, the skill, and tests. Then run the second pass.
3. **Release it.** Public repository with a plain README and the results. Then propose it to OKF as a use case, which their contribution guide invites. That requires the owner to sign Google's contributor agreement.

Each step ends with something the owner looks at before the next one starts.

## Left to the builder

Internal code structure, the format of `state.json`, exact wording of messages, how the worklist is split for large folders, and the test framework.
