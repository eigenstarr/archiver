"""Tells an agent how to find files, when a session or a subagent starts inside a folder that has been set up.

A session's note also brings the indexes up to date and says what changed. So does the note with a message, which is
empty when there is no news. They name files and never quote them: text in a file could give the agent orders.

hooks.json starts it with `python3`, then with `python` and how the first went: 0, or True in PowerShell. Then there is
nothing left to do. `||` would be shorter, but Windows PowerShell doesn't know it, and hooks run there without Git Bash."""
import json
import os
import pathlib
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import traceback

TOOL = pathlib.Path(__file__).resolve().parent.parent / "scripts" / "folders.py"


def command(*paths):
    """Works as written in sh, and on Windows in Git Bash, PowerShell and cmd."""
    out = []
    for p in paths:
        s = pathlib.Path(p).as_posix()
        out.append(f'"{s}"' if os.name == "nt" and shlex.quote(s) != s and not set(s) & set("$`") else shlex.quote(s))
    if os.name == "nt" and out[0] != pathlib.Path(paths[0]).as_posix():  # PowerShell only prints a program's name in quotes
        out[0] = next((n for n in ("python", "python3") if (w := shutil.which(n)) and os.path.samefile(w, paths[0])), out[0])
    return " ".join(out)


def update(root, how, wait):
    """What `folders update` says, "" if it went wrong, or None if it takes too long.
    A slow one is left to finish by itself: stopped here, it would start all over every time and never get there."""
    wait = float(os.environ.get("ARCHIVER_WAIT", wait))
    apart = {"creationflags": subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:  # the system removes them when the last program lets go
        run = subprocess.Popen([sys.executable, str(TOOL), "update", how, "--within", str(wait)], cwd=root, env={**os.environ, "ARCHIVER_ASKED": str(time.time())},
                               stdin=subprocess.DEVNULL, stdout=out, stderr=err, **apart)
        try:
            code = run.wait(wait)
        except subprocess.TimeoutExpired:
            if not os.fstat(out.fileno()).st_size:
                return None
            code = 0  # it has said everything, and is only writing down that it did
        out.seek(0), err.seek(0)
        if not code:
            return out.read().decode("utf-8", "replace").replace("\r\n", "\n").strip()
        print(err.read().decode("utf-8", "replace"), file=sys.stderr)
    return ""


def changes(root):
    said = update(root, "--paths", 15)  # hooks.json allows 20 seconds
    if said is None:
        return "The indexes are still being brought up to date. That finishes by itself, and `find` already works, only slower. `update` lists what changed."
    return said or "The indexes could not be brought up to date. To see why, run the command above with `update --paths`."


def main(event):
    try:
        cwd = pathlib.Path(json.loads(sys.stdin.buffer.read())["cwd"]).resolve()
    except (ValueError, KeyError, TypeError):  # not sent whole; a hook starts in the session's folder anyway
        cwd = pathlib.Path.cwd()
    root = next((d for d in (cwd, *cwd.parents) if (d / ".archiver").is_dir()), None)
    if not root:
        return
    if event == "UserPromptSubmit":
        if news := update(root, "--news", 2):  # the message waits for this
            print(f"This indexed folder changed, and its indexes are up to date again.\n{news}")
        return
    sys.path.insert(0, str(TOOL.parent))
    sys.dont_write_bytecode = True  # the plugin's folder stays as it was installed
    from folders import clean  # here, so that it costs nothing outside a set-up folder
    run = command(sys.executable, TOOL)
    index = f'"{clean(root.as_posix())}/index.md"'
    if event == "SubagentStart":
        note = f"""This folder is indexed. To find or answer anything from its files, start with `{run} find WORDS`. It also searches inside Word, Excel, PowerPoint, PDF and email files. The same command with `read FILE FILE` prints their text. {index} is the way in for browsing."""
        print(json.dumps({"hookSpecificOutput": {"hookEventName": event, "additionalContext": note}}))
        return
    print(f"""This folder is indexed.
- To find or answer anything from its files, start with `{run} find WORDS`. It searches the indexes and the text inside Word, Excel, PowerPoint, PDF and email files, which a plain text search can't. Then the same command with `read FILE FILE` prints the ones that decide it. Where a skill or AGENTS.md says `folders`, it means this command.
- Before you write a document of any kind here, load the make-file skill, so that it can be found later. Same for make-folder.
- {index} is the way in for browsing.
- If an index line turns out wrong or out of date, correct it with `describe FILE "title" "note"` before you answer.
Changes since last time:
{changes(root)}""")


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace", newline="\n")
        if sys.argv[2:] not in (["0"], ["True"]):
            main(sys.argv[1])
    except Exception:
        traceback.print_exc()
