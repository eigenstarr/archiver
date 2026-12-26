#!/usr/bin/env python3
"""Ask the questions of run.py in sessions that have xerj instead of Archiver.

  python3 rival_xerj.py --out results.jsonl --questions questions.json --key key.json \\
      --folder /path/messy --plugin /path/xerj/plugins/xerj-knowledge --reps 3

xerj (https://github.com/xerj-org/xerj) is a local search engine with a plugin for documents. The prompt, tools,
scoring and counting are those of run.py, and rows go to the same file under the version "xerj", so run.py's table
shows them side by side. Don't let both write to one file at the same time.

Each run gets what somebody who has set xerj up has: its own copy of the folder, its own xerj server, the folder
already indexed, the plugin's skill and MCP server, and the `xerj` command. Starting and indexing are timed in the
row ("indexing") and not charged to the agent. The server is stopped when the session ends.

The agent also gets one short note: this folder is indexed with xerj, under this prefix, so search there first. xerj
leaves nothing in the folder that says so. `xerj autoindex` tells the person the prefix, and the plugin's skill
doesn't know it. In our four trials without a note the agents never used xerj, so we give it one, as somebody who relies
on xerj would. --untold leaves the note out.

In our own runs xerj was locked in a box without internet, so it could not download its built-in neural model and
ranked by words only. With a normal install it downloads the model at the first index and ranks by meaning too. The
row says which it was ("ranking").

Needs the `claude` command and xerj. These are real, billed model runs.
"""
import argparse
import concurrent.futures as cf
import json
import os
import pathlib
import queue
import random
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time

from run import COPIES, PROMPT, agent, commit, keep_failed, right, short, table

PREFIX = "company"
NOTE = f'The documents in this folder are indexed with xerj under the prefix `{PREFIX}`. To find something in them, use the MCP tool `xerj_search` with prefix "{PREFIX}" first, before listing files or using grep.'
stopping = threading.Event()
# What the agent calls `xerj`. autoindex ignores XERJ_URL, so it needs --url to reach this run's server and not one on the usual port.
# init and service would leave hooks and servers behind that outlive the run.
SHIM = """#!/bin/sh
case "$1" in
  init|service) echo "xerj $1 is switched off in this test" >&2; exit 1 ;;
  autoindex) case " $* " in *" --url"*) ;; *) set -- "$@" --url "$XERJ_URL" ;; esac ;;
esac
exec '{program}' "$@"
"""


def serve(program, run, port):
    """Start a server of its own for this run and wait until it answers."""
    log = run / "server.log"
    with log.open("w") as f:
        p = subprocess.Popen([program, "--insecure", "--port", str(port), "--data-dir", str(run / "data")], cwd=run, stdin=subprocess.DEVNULL, stdout=f, stderr=f, start_new_session=True)
    end = time.time() + 60
    while "ES-compat listening" not in log.read_text(errors="replace"):
        if p.poll() is not None or time.time() > end:
            stop(p, run)
            raise RuntimeError("xerj didn't start: " + log.read_text(errors="replace")[-300:])
        time.sleep(0.1)
    return p


def stop(p, run):
    if p.poll() is None:
        p.terminate()
        try:
            p.wait(40)
        except subprocess.TimeoutExpired:
            p.kill(), p.wait()
    subprocess.run(["pkill", "-KILL", "-f", str(run)])  # a client can start a server again by itself. The name of the run's folder is its own


def index(program, run, work, port):
    """Index the copy, and make sure that the index holds something."""
    # inline: with the neural model, xerj would otherwise go on embedding while the agent already asks
    p = subprocess.run([program, "autoindex", str(work), "--prefix", PREFIX, "--url", f"http://localhost:{port}", "--vectors", "inline"], cwd=run, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=1800)
    said = p.stdout + p.stderr
    done = re.search(r"^indexed: (\d+) documents live", said, re.M)
    if p.returncode not in (0, 3) or not done or done[1] == "0":  # 3 means that some files had no text, such as a scan
        raise RuntimeError("xerj autoindex failed: " + said[-300:])
    neural = "embedding backend: lexical" not in said
    return dict(documents=int(done[1]), unread=[x.strip() for x in re.findall(r"^  skipped: (.+?) \(", said, re.M)], ranking="words and meaning" if neural else "words only")


def one(job, a, key, ports):
    q, rep = job
    port = ports.get()
    row = dict(version="xerj", id=q["id"], rep=rep)
    run = pathlib.Path(tempfile.mkdtemp(prefix="run-", dir=a.runs))
    server = None
    try:
        work, data, tools = run / "Company", run / "data", run / "bin"
        shutil.copytree(a.folder, work)  # copy2 keeps modification times
        data.mkdir(), tools.mkdir()
        run.chmod(0o755), data.chmod(0o777)  # xerj may run as another user
        (tools / "xerj").write_text(SHIM.format(program=a.xerj)), (tools / "xerj").chmod(0o755)
        t = time.time()
        server = serve(a.xerj, run, port)
        row |= index(a.xerj, run, work, port) | {"indexing": round(time.time() - t, 1), "told": not a.untold}
        # --strict-mcp-config leaves out the server that the plugin brings, so name its file again
        extra = ["--plugin-dir", a.plugin, "--mcp-config", str(pathlib.Path(a.plugin) / ".mcp.json"), "--allowedTools", "mcp__xerj"]
        if not a.untold:  # not in a CLAUDE.md, because headless sessions don't read that file everywhere
            extra += ["--append-system-prompt", NOTE]
        if a.block:
            extra += ["--disallowedTools", *(f"Bash(*{b}*)" for b in a.block)]
        env = {"XERJ_URL": f"http://localhost:{port}", "PATH": f"{tools}{os.pathsep}{os.environ['PATH']}"}
        failed = []
        for attempt in range(3):
            try:
                r = agent(PROMPT.format(q=q["question"], today=a.today), work, a.model, False, a.date, extra=extra, env=env)
                break
            except (RuntimeError, subprocess.TimeoutExpired) as e:
                failed.append(str(e)[-300:])
                if attempt == 2 or stopping.wait(20):
                    raise
        if r.get("servers", {}).get("xerj") != "connected":
            raise RuntimeError(f"the agent had no xerj tools: {r.get('servers')}")
        ans = short(r["text"])
        return dict(row, model=a.model, answer=ans, right=right(key[str(q["id"])], ans), **r, **({"failed": failed} if failed else {}))
    except (RuntimeError, OSError, subprocess.TimeoutExpired) as e:
        return dict(row, error=str(e)[:300])
    finally:
        if server:
            stop(server, run)
        shutil.rmtree(run, ignore_errors=True)
        ports.put(port)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True), ap.add_argument("--questions", required=True), ap.add_argument("--key", required=True)
    ap.add_argument("--folder", required=True, help="the folder to ask about, without any index"), ap.add_argument("--plugin", required=True, help="the folder plugins/xerj-knowledge of a clone of xerj")
    ap.add_argument("--xerj", default="xerj", help="the xerj program, or a wrapper that runs it in a box"), ap.add_argument("--runs", help="where to put the copies; xerj must be able to read it")
    ap.add_argument("--untold", action="store_true", help="leave out the note that says the folder is indexed, and under which prefix"), ap.add_argument("--block", action="append", help="refuse shell commands that contain this, such as the path of a program that must stay in its box")
    ap.add_argument("--port", type=int, default=19200, help="the first port; each session at a time takes ten")
    ap.add_argument("--reps", type=int, default=3), ap.add_argument("--model", help="as in `claude --model`; the default is yours"), ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--today", default="20 August 2026"), ap.add_argument("--date", default="2026-08-20")
    a = ap.parse_args()
    a.xerj, a.plugin = os.path.abspath(shutil.which(a.xerj) or sys.exit(f"no such program: {a.xerj}")), str(pathlib.Path(a.plugin).resolve())
    a.runs = os.path.abspath(a.runs or COPIES or tempfile.gettempdir())
    qs, key = json.load(open(a.questions)), json.load(open(a.key))
    out = pathlib.Path(a.out)
    rows = [json.loads(x) for x in out.read_text().splitlines()] if out.exists() else []
    keep_failed(out, rows)
    rows = [r for r in rows if "error" not in r]
    done = {(r["id"], r["rep"]) for r in rows if r["version"] == "xerj"}
    jobs = [(q, rep) for q in qs for rep in range(a.reps) if (q["id"], rep) not in done]
    random.Random(1).shuffle(jobs)
    ports = queue.Queue()
    for n in range(a.jobs):
        ports.put(a.port + 10 * n)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))  # so that the servers are stopped then too
    with tempfile.TemporaryDirectory(dir=COPIES) as empty:
        i = agent("Reply with just the word done.", empty, a.model, False, a.date)
    idle, made = i["context"] + i["output"], commit()
    with cf.ThreadPoolExecutor(a.jobs) as pool, out.open("w") as f:
        f.writelines(json.dumps(r) + "\n" for r in rows)
        try:
            for n, r in enumerate(pool.map(lambda j: one(j, a, key, ports), jobs), 1):
                r |= {"idle": idle, "commit": made}
                rows.append(r)
                f.write(json.dumps(r) + "\n"), f.flush()
                print(f"{n}/{len(jobs)} xerj q{r['id']} {'ERROR ' + r['error'] if 'error' in r else ('right' if r['right'] else 'WRONG: ' + r['answer'])}", file=sys.stderr)
        except BaseException:  # interrupted: start nothing new, and let the sessions that are open end and stop their servers
            stopping.set(), pool.shutdown(wait=False, cancel_futures=True)
            raise
    print(f"Fixed cost of an idle agent, taken off every row: {idle:,} tokens. Model: {a.model}.\n")
    print(table(rows, idle))


if __name__ == "__main__":
    main()
