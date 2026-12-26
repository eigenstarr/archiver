"""Runs `folders update` when a session starts inside a folder that has been set up."""
import json
import pathlib
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
tool = pathlib.Path(__file__).resolve().parent.parent / "scripts" / "folders.py"
try:
    cwd = pathlib.Path(json.loads(sys.stdin.buffer.read()).get("cwd") or ".").resolve()
except ValueError:
    cwd = pathlib.Path.cwd()
root = next((d for d in (cwd, *cwd.parents) if (d / ".archiver").is_dir()), None)
if root:
    r = subprocess.run([sys.executable, str(tool), "update"], cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace")
    print(f"""This folder is indexed.
- To find or answer anything from its files, start with `folders find WORDS`. It searches the indexes and the text inside Word, Excel, PowerPoint, PDF and email, which a plain text search can't. Then `folders read FILE FILE` prints the ones that decide it.
- Before you write a document of any kind here, load the make-file skill, so that it can be found later. Same for make-folder.
- {root}/index.md is the way in for browsing.
Changes since last time:
{(r.stdout or r.stderr).strip()}""")
