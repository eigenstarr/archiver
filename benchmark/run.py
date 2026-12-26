#!/usr/bin/env python3
"""Ask fresh, headless Claude Code agents one question each and record what it took.

  python3 run.py --out results.jsonl --questions questions.json --key key.json \
      --version messy=/path/after --version mapped=/path/mapped+plugin --reps 3

"+plugin" loads this repository as a plugin for that version. Each run gets its own copy of the folder.
Needs the `claude` command. These are real, billed model runs.
"""
import argparse
import atexit
import collections
import concurrent.futures as cf
import functools
import json
import os
import pathlib
import random
import shutil
import statistics as st
import subprocess
import sys
import tempfile
import time

from score import right

REPO = pathlib.Path(__file__).resolve().parent.parent
TOOLS = "Bash,Read,Write,Edit,Glob,Grep,Skill"
PROMPT = """{q}

The files are in the current folder. Today is {today}. Finish with one line that starts with "ANSWER:" and holds only the short answer, or "ANSWER: NOT FOUND" if the files don't say."""


PRIVATE = os.environ.get("PRIVATE_TMP") == "1"
COPIES = "/var/tmp" if PRIVATE else None  # where the copies of the folder go
# Agents leave notes and scripts in /tmp, where a later session could find them, and the answers are in this repository.
# So a session gets an empty /tmp of its own, and sees nothing where the repository is. Linux, as root.
HIDE = REPO if pathlib.Path.home().is_relative_to(REPO.parent) else REPO.parent
OWN = pathlib.Path.home() / ".claude/projects"  # transcripts of our own sessions, which may talk about the answers
ALONE = ["unshare", "--mount", "sh", "-c", f'mount -t tmpfs tmpfs /tmp && mount -t tmpfs tmpfs "{HIDE}" && if [ -d "{OWN}" ]; then mount -t tmpfs tmpfs "{OWN}"; fi && exec "$@"', "sh"]


@functools.cache
def plugin_copy():
    """The plugin as somebody installs it, without this folder, which holds the questions and their answers."""
    out = pathlib.Path(tempfile.mkdtemp(prefix="plugin-", dir=COPIES))
    atexit.register(shutil.rmtree, out, True)
    for d in (".claude-plugin", "hooks", "scripts", "skills"):
        shutil.copytree(REPO / d, out / d, ignore=shutil.ignore_patterns("__pycache__"))
    return out


def commit():
    p = subprocess.run(["git", "describe", "--always", "--dirty", "--exclude=*"], cwd=REPO, capture_output=True, text=True)
    return p.stdout.strip() or None


def agent(prompt, cwd, model, plugin, today, timeout=900, extra=(), env=()):
    """One headless session. Returns what it said and what it used. extra and env are for a rival's own set-up."""
    cmd = ["claude", "-p", prompt, *(["--model", model] if model else []), "--setting-sources", "project", "--strict-mcp-config", "--tools", TOOLS,
           "--allowedTools", TOOLS, "--no-session-persistence", "--output-format", "stream-json", "--verbose"]
    if plugin:
        cmd += ["--plugin-dir", str(plugin_copy())]
    cmd += extra
    env = {**os.environ, "FOLDERS_TODAY": today, **dict(env)}
    if PRIVATE:
        cmd, env["TMPDIR"] = ALONE + cmd, "/tmp"
    t = time.time()
    p = subprocess.run(cmd, cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=timeout, env=env)
    context, tools, skills, steps, final, msgs, servers = 0, collections.Counter(), [], [], None, {}, {}
    for line in p.stdout.splitlines():
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d.get("type") == "assistant" and not d.get("parent_tool_use_id"):
            u = d["message"]["usage"]
            msgs[d["message"]["id"]] = u
            context = max(context, u["input_tokens"] + u["cache_read_input_tokens"] + u["cache_creation_input_tokens"])
            for c in d["message"]["content"]:
                if c["type"] == "tool_use":
                    tools[c["name"]] += 1
                    at = f" in {c['input']['path']}" if c["name"] in ("Grep", "Glob") and c["input"].get("path") else ""
                    steps.append(f"{c['name']}: " + str(c["input"].get("command") or c["input"].get("file_path") or c["input"].get("pattern") or c["input"].get("skill") or c["input"].get("query") or "") + at)
                    if c["name"] == "Skill":
                        skills.append(c["input"].get("skill"))
        elif d.get("subtype") == "init" and d.get("mcp_servers"):
            servers = {"servers": {m["name"]: m["status"] for m in d["mcp_servers"]}}
        elif d.get("type") == "result":
            final = d
    if not final or final.get("is_error"):
        raise RuntimeError((p.stderr or p.stdout)[-400:])
    return dict(text=final.get("result") or "", context=context, output=final["usage"]["output_tokens"], cost=final["total_cost_usd"],
                turns=final["num_turns"], seconds=round(time.time() - t, 1), tools=dict(tools), skills=skills, steps=steps, **servers)


def short(text):
    lines = [x for x in text.splitlines() if "ANSWER:" in x]
    return lines[-1].split("ANSWER:", 1)[1].strip(" *`") if lines else ""


def one(job, a, key):
    name, folder, plugin, q, rep = job
    failed = []  # tries that ended in an error, such as an overloaded service. They stay in the row
    while len(failed) < 3:
        with tempfile.TemporaryDirectory(prefix="run-", dir=COPIES) as tmp:
            work = pathlib.Path(tmp) / "Company"
            shutil.copytree(folder, work)  # copy2 keeps modification times
            try:
                r = agent(PROMPT.format(q=q["question"], today=a.today), work, a.model, plugin, a.date)
            except (RuntimeError, subprocess.TimeoutExpired) as e:
                failed.append(str(e)[-300:])
                time.sleep(20)
                continue
        ans = short(r["text"])
        return dict(version=name, id=q["id"], rep=rep, model=a.model, answer=ans, right=right(key[str(q["id"])], ans), **r, **({"failed": failed} if failed else {}))
    return dict(version=name, id=q["id"], rep=rep, error=failed[-1], failed=failed)


def keep_failed(out, rows):
    """Failed runs are asked again, but don't disappear."""
    bad = [r for r in rows if "error" in r]
    if bad:
        with out.with_suffix(".failed.jsonl").open("a") as f:
            f.writelines(json.dumps(r) + "\n" for r in bad)


def table(rows, idle):
    out = ["| Version | Right | Tokens read (mean) | median | min to max | Cost per question | Steps | Seconds |", "|---|---|---|---|---|---|---|---|"]
    for v in dict.fromkeys(r["version"] for r in rows):
        g = [r for r in rows if r["version"] == v and "error" not in r]
        if not g:
            continue
        t = [r["context"] + r["output"] - idle for r in g]
        out.append(f"| {v} | {sum(r['right'] for r in g)}/{len(g)} | {st.mean(t):,.0f} | {st.median(t):,.0f} | {min(t):,} to {max(t):,} | ${st.mean(r['cost'] for r in g):.3f} | {st.mean(sum(r['tools'].values()) for r in g):.1f} | {st.mean(r['seconds'] for r in g):.0f} |")
    bad = sum("error" in r for r in rows)
    return "\n".join(out) + (f"\n\n{bad} runs failed and are left out." if bad else "")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True), ap.add_argument("--questions", required=True), ap.add_argument("--key", required=True)
    ap.add_argument("--version", action="append", required=True, help="name=folder or name=folder+plugin")
    ap.add_argument("--reps", type=int, default=3), ap.add_argument("--model", help="as in `claude --model`; the default is yours"), ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--today", default="20 August 2026"), ap.add_argument("--date", default="2026-08-20")
    a = ap.parse_args()
    qs, key = json.load(open(a.questions)), json.load(open(a.key))
    out = pathlib.Path(a.out)
    rows = [json.loads(x) for x in out.read_text().splitlines()] if out.exists() else []
    keep_failed(out, rows)
    rows = [r for r in rows if "error" not in r]
    done = {(r["version"], r["id"], r["rep"]) for r in rows}
    jobs = []
    for v in a.version:
        name, _, folder = v.partition("=")
        plugin = folder.endswith("+plugin")
        jobs += [(name, folder.removesuffix("+plugin"), plugin, q, rep) for q in qs for rep in range(a.reps) if (name, q["id"], rep) not in done]
    random.Random(1).shuffle(jobs)  # so no version always runs first
    with tempfile.TemporaryDirectory(dir=COPIES) as empty:
        i = agent("Reply with just the word done.", empty, a.model, False, a.date)
    idle, made = i["context"] + i["output"], commit()
    with cf.ThreadPoolExecutor(a.jobs) as pool, out.open("w") as f:
        f.writelines(json.dumps(r) + "\n" for r in rows)
        for n, r in enumerate(pool.map(lambda j: one(j, a, key), jobs), 1):
            r |= {"idle": idle, "commit": made}
            rows.append(r)
            f.write(json.dumps(r) + "\n"), f.flush()
            print(f"{n}/{len(jobs)} {r['version']} q{r['id']} {'ERROR ' + r['error'] if 'error' in r else ('right' if r['right'] else 'WRONG: ' + r['answer'])}", file=sys.stderr)
    print(f"Fixed cost of an idle agent, taken off every row: {idle:,} tokens. Model: {a.model}.\n")
    print(table(rows, idle))


if __name__ == "__main__":
    main()
