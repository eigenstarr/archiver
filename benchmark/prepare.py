#!/usr/bin/env python3
"""Build the folder versions that run.py compares, and record what each cost to build.

  python3 prepare.py CORPUS OUT

CORPUS holds before/ and after/ from corpus.py. OUT gets:
  messy/      after/ as it is, no indexes
  listed/     after/ with `folders init` only: every index made by the script, no AI
  mapped/     before/ mapped by an agent, then the changes land and nobody updates anything
  refreshed/  mapped/ after one agent session with the refresh-map skill
  build.json  tokens, cost and time of the two agent sessions
"""
import argparse
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

from run import COPIES, REPO, agent

MAP = "Please map this folder so that you can find things in it later. Go ahead without asking me anything: I won't be around. Today is {today}."
REFRESH = "Files have been added and changed since this folder was mapped. Please bring the map up to date. Go ahead without asking me anything. Today is {today}."


def overlay(mapped, before, after, out):
    """The mapped folder once the changes between before/ and after/ have happened to it."""
    shutil.copytree(mapped, out)
    for p in sorted(before.rglob("*")):
        rel = p.relative_to(before)
        if p.is_file() and not (after / rel).exists():
            (out / rel).unlink()
    for p in sorted(after.rglob("*")):
        rel = p.relative_to(after)
        if p.is_file() and (not (before / rel).exists() or (before / rel).read_bytes() != p.read_bytes()):
            (out / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, out / rel)


def damage(root, original):
    """Original files that an agent changed, moved or removed. Should be empty."""
    return [str(p.relative_to(original)) for p in original.rglob("*") if p.is_file() and (not (root / p.relative_to(original)).exists() or (root / p.relative_to(original)).read_bytes() != p.read_bytes())]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("corpus", type=pathlib.Path), ap.add_argument("out", type=pathlib.Path), ap.add_argument("--model")
    a = ap.parse_args()
    before, after, out = a.corpus / "before", a.corpus / "after", a.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "FOLDERS_TODAY": "2026-08-20"}
    shutil.copytree(after, out / "messy")
    shutil.copytree(after, out / "listed")
    subprocess.run([sys.executable, str(REPO / "scripts/folders.py"), "init", str(out / "listed")], check=True, capture_output=True, env=env)
    log = {}
    # a place of its own, so that the agent can't come across after/ and the list of changes
    tmp = tempfile.TemporaryDirectory(prefix="map-", dir=COPIES)
    work = pathlib.Path(tmp.name) / "Company"
    shutil.copytree(before, work)
    r = agent(MAP.format(today="30 June 2026"), work, a.model, True, "2026-06-30", 1800)
    log["map"] = {k: r[k] for k in ("context", "output", "cost", "seconds", "tools", "skills", "steps", "text")} | {"damaged": damage(work, before)}
    shutil.move(work, out / "mapped-before")
    overlay(out / "mapped-before", before, after, out / "mapped")
    shutil.copytree(out / "mapped", work)
    r = agent(REFRESH.format(today="20 August 2026"), work, a.model, True, "2026-08-20", 1800)
    log["refresh"] = {k: r[k] for k in ("context", "output", "cost", "seconds", "tools", "skills", "steps", "text")} | {"damaged": damage(work, after)}
    shutil.move(work, out / "refreshed")
    tmp.cleanup()
    (out / "build.json").write_text(json.dumps(log, indent=1, ensure_ascii=False), "utf-8")
    for k, v in log.items():
        print(f"{k}: {v['context'] + v['output']:,} tokens, ${v['cost']:.2f}, {v['seconds']}s, tools {v['tools']}, skills {v['skills']}, damaged {v['damaged']}")


if __name__ == "__main__":
    main()
