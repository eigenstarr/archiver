"""Tells an agent how to find files, when a session or a subagent starts inside a folder that has been set up.

A session's note also brings the indexes up to date and says what changed. It names files and never quotes them:
text in a file could give the agent orders. Always ends with 0, because hooks.json tries another Python after a failure."""
import json
import pathlib
import shlex
import subprocess
import sys
import traceback
import unicodedata

TOOL = pathlib.Path(__file__).resolve().parent.parent / "scripts" / "folders.py"


def changes(root):
    try:
        r = subprocess.run([sys.executable, str(TOOL), "update", "--paths"], cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=17)
        if not r.returncode:
            return r.stdout.strip()
        print(r.stderr, file=sys.stderr)
    except subprocess.TimeoutExpired:  # hooks.json allows 20 seconds, and a late note is no note
        pass
    return "The indexes could not be brought up to date. To see why, run the command above with `update --paths`."


def main(event):
    try:
        cwd = pathlib.Path(json.loads(sys.stdin.buffer.read())["cwd"]).resolve()
    except (ValueError, KeyError, TypeError):  # not sent whole; a hook starts in the session's folder anyway
        cwd = pathlib.Path.cwd()
    root = next((d for d in (cwd, *cwd.parents) if (d / ".archiver").is_dir()), None)
    if not root:
        return
    run = " ".join(shlex.quote(pathlib.Path(p).as_posix()) for p in (sys.executable, TOOL))
    index = "".join(c for c in root.as_posix() if unicodedata.category(c) not in ("Cc", "Cf", "Zl", "Zp")) + "/index.md"
    if event == "SubagentStart":
        note = f"""This folder is indexed. To find or answer anything from its files, start with `{run} find WORDS`. It also searches inside Word and PDF files. The same command with `read FILE FILE` prints their text. {index} is the way in for browsing."""
        print(json.dumps({"hookSpecificOutput": {"hookEventName": event, "additionalContext": note}}))
        return
    print(f"""This folder is indexed.
- To find or answer anything from its files, start with `{run} find WORDS`. It searches the indexes and the text inside Word and PDF files, which a plain text search can't. Then the same command with `read FILE FILE` prints the ones that decide it. Where a skill or AGENTS.md says `folders`, it means this command.
- Before you write a document of any kind here, load the make-file skill, so that it can be found later. Same for make-folder.
- {index} is the way in for browsing.
Changes since last time:
{changes(root)}""")


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        main(sys.argv[1])
    except Exception:
        traceback.print_exc()
