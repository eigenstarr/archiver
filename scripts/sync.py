#!/usr/bin/env python3
"""Give every skill its own copy of folders.py, because installers copy one skill's folder at a time.

  python3 scripts/sync.py            copy it
  python3 scripts/sync.py --check    only say which copies differ
"""
import pathlib
import shutil
import sys

source = pathlib.Path(__file__).resolve().parent / "folders.py"
repo = source.parent.parent
copies = [s.parent / "scripts" / source.name for s in sorted(repo.glob("skills/*/SKILL.md"))]
stale = [c for c in copies if not c.is_file() or c.read_bytes() != source.read_bytes()]
if "--check" in sys.argv[1:]:
    if stale:
        sys.exit("These differ from scripts/folders.py. Change that one, then run: python3 scripts/sync.py\n" + "\n".join("  " + c.relative_to(repo).as_posix() for c in stale))
    print(f"All {len(copies)} copies are the same.")
else:
    for c in stale:
        c.parent.mkdir(exist_ok=True)
        shutil.copy(source, c)
    print(f"Copied to {len(stale)} of {len(copies)} skills.")
