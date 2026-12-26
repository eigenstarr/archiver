"""Tells an agent how to find files, when a session or a subagent starts inside a folder that has been set up.

A session's note also brings the indexes up to date and says what changed. It names files and never quotes them:
text in a file could give the agent orders. Always ends with 0, because hooks.json tries another Python after a failure."""
import json
import os
import pathlib
import shlex
import subprocess
import sys
import tempfile
import traceback

TOOL = pathlib.Path(__file__).resolve().parent.parent / "scripts" / "folders.py"


def changes(root):
    """A slow update is left to finish by itself: stopped here, it would start all over at every session and never get there."""
    apart = {"creationflags": subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:  # the system removes them when the last program lets go
        run = subprocess.Popen([sys.executable, str(TOOL), "update", "--paths"], cwd=root, stdin=subprocess.DEVNULL, stdout=out, stderr=err, **apart)
        try:
            code = run.wait(float(os.environ.get("ARCHIVER_WAIT", 15)))  # hooks.json allows 20 seconds
        except subprocess.TimeoutExpired:
            return "The indexes are still being brought up to date. That finishes by itself, and `find` already works, only slower. What changed is not listed this time."
        out.seek(0), err.seek(0)
        if not code:
            return out.read().decode("utf-8", "replace").replace("\r\n", "\n").strip()
        print(err.read().decode("utf-8", "replace"), file=sys.stderr)
    return "The indexes could not be brought up to date. To see why, run the command above with `update --paths`."


def main(event):
    try:
        cwd = pathlib.Path(json.loads(sys.stdin.buffer.read())["cwd"]).resolve()
    except (ValueError, KeyError, TypeError):  # not sent whole; a hook starts in the session's folder anyway
        cwd = pathlib.Path.cwd()
    root = next((d for d in (cwd, *cwd.parents) if (d / ".archiver").is_dir()), None)
    if not root:
        return
    sys.path.insert(0, str(TOOL.parent))
    sys.dont_write_bytecode = True  # the plugin's folder stays as it was installed
    from folders import clean  # here, so that it costs nothing outside a set-up folder
    run = " ".join(shlex.quote(pathlib.Path(p).as_posix()) for p in (sys.executable, TOOL))
    index = f'"{clean(root.as_posix())}/index.md"'
    if event == "SubagentStart":
        note = f"""This folder is indexed. To find or answer anything from its files, start with `{run} find WORDS`. It also searches inside Word, Excel, PDF and email files. The same command with `read FILE FILE` prints their text. {index} is the way in for browsing."""
        print(json.dumps({"hookSpecificOutput": {"hookEventName": event, "additionalContext": note}}))
        return
    print(f"""This folder is indexed.
- To find or answer anything from its files, start with `{run} find WORDS`. It searches the indexes and the text inside Word, Excel, PowerPoint, PDF and email files, which a plain text search can't. Then the same command with `read FILE FILE` prints the ones that decide it. Where a skill or AGENTS.md says `folders`, it means this command.
- Before you write a document of any kind here, load the make-file skill, so that it can be found later. Same for make-folder.
- {index} is the way in for browsing.
Changes since last time:
{changes(root)}""")


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace", newline="\n")
        main(sys.argv[1])
    except Exception:
        traceback.print_exc()
