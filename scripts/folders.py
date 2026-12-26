#!/usr/bin/env python3
"""folders: keep an index.md in every folder, so AI agents find files without reading them all.

Uses no AI and no network. Never changes, moves or renames your files: it writes only
index.md files, a section in AGENTS.md, and its own records in .archiver/.

  folders init [DIR]                       set up a folder; prints a worklist for the agent
  folders find WORDS                       files about something, searching inside Word and PDF files too
  folders read FILES                       print the text of files, Word and PDF included
  folders update                           bring every index up to date; prints what changed
  folders check                            the same report, writing nothing
  folders describe FILE "title" ["note"]   say what a file is (or pipe lines: FILE | title | note)
  folders new FOLDER "what belongs here"   make a folder with its index
  folders undo [--all]                     remove what this tool added
"""
import argparse
import concurrent.futures
import contextlib
import datetime as dt
import gzip
import hashlib
import html
import itertools
import json
import math
import os
import pathlib
import re
import shutil
import stat
import subprocess
import sys
import threading
import time
import unicodedata
import urllib.parse
import zipfile

HOME = ".archiver"
STATE = HOME + "/state.json.gz"  # packed, so that text searches of the folder skip it
INDEX = "index.md"
MARK = "<!-- archiver: this list keeps itself up to date. Edited lines are kept. -->"
START, END = b"<!-- archiver:start -->", b"<!-- archiver:end -->"
OURS = re.compile(re.escape(START) + rb"(.*?)" + re.escape(END) + rb"(?:\r?\n)?", re.S)
CHANGED = "(changed since described)"
WAITING = "Not here yet"  # the section for lines about files that have not arrived, or were typed ahead of time
OWN_TITLE = b"# Working in this folder\n\n"
RULES = """## Finding and filing

- `folders find WORDS` lists the files about something, searching inside Word and PDF files too. `folders read FILES` prints their text. `index.md` in each folder says what is in it. Open a file before stating a fact from it.
- `folders update` refreshes the indexes and lists what is new or changed. `folders describe FILE "title" "note"` says what a file is.
- The agent's own notes and work go in `agent/`. Don't move, rename or edit anyone else's files unless asked.
- Off limits: nothing yet.

| New file | Goes in | Name |
|---|---|---|
| Notes on a subject | `agent/notes/` | `subject.md` |
| Work for a task | `agent/work/YYYY-MM-DD-subject/` | says what it is |
"""
# Things that are one item to a person although the disk stores a folder. Writing inside can break them.
SEALED = set("""
.app .appex .bundle .framework .plugin .component .kext .prefpane .vst .vst3 .git .xcodeproj .xcworkspace .xcassets .playground .workflow
.pages .numbers .key .rtfd .scriv .dtbase2 .mbox .photoslibrary .aplibrary .musiclibrary .tvlibrary .imovielibrary .theater .fcpbundle
.logicx .band .sparsebundle .backupbundle .pvm .vmwarevm .utm
""".split())
SKIPPED = {"node_modules", "__pycache__"}
BIG = 50_000_000
DEPTH = 20_000_000  # how far into a file we read its text
# Text like this is never copied into an index or our records.
SECRET_NAME = re.compile(r"(?i)secret(?!ar)|credential|passw|api.?key|^id_(rsa|dsa|ecdsa|ed25519)$|\.(pem|p12|pfx|ppk|kdbx|jks|keystore|env)$")
PASSWORD = r"password|passwd|passphrase|passcode|passwort|kennwort|mot de passe|contraseña|\bsenha\b"
SECRET_HINT = re.compile(f"(?i){PASSWORD}")
SECRET_TEXT = re.compile(rf"""(?i)PRIVATE KEY|({PASSWORD}|secret|token|api[ _-]?key|access[ _-]?key|\bpin|\bpin code)\w*["']?\s*([:=]|is\b)\s*\S""")
REASONS = "link, not followed|not indexed inside|has its own setup|could not be opened"  # what we say about places we don't enter
ENTRY = re.compile(r"\* \[(.+?)\]\((\S+?)\)(?: - (.*))?$")


# ---------------------------------------------------------------- reading files

def tidy(s):
    """One line of plain text that can sit inside a Markdown link."""
    s = s.encode("utf-8", "replace").decode("utf-8")
    s = "".join(c if c >= " " and c != "\x7f" else " " for c in s)
    return re.sub(r"\s+", " ", s.replace("[", "(").replace("]", ")")).strip()


def decode(data):
    for bom, name in ((b"\xef\xbb\xbf", "utf-8-sig"), (b"\xff\xfe", "utf-16"), (b"\xfe\xff", "utf-16")):
        if data.startswith(bom):
            return data.decode(name, "replace")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as e:
        return data.decode("utf-8", "ignore") if e.start >= len(data) - 3 else data.decode("cp1252", "replace")


PLAIN = {".txt", ".md", ".csv", ".tsv", ".eml", ".html", ".htm", ".json", ".rtf"}
TAGGED = {".html", ".htm", ".xml", ".svg"}
OFFICE = {".docx": r"word/document\.xml", ".xlsx": r"xl/sharedStrings\.xml", ".pptx": r"ppt/slides/slide\d+\.xml", ".odt": r"content\.xml", ".ods": r"content\.xml"}


def plain(data):
    """Whether the start of a file of unknown type is text. Its last character may be cut in half."""
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return True
    try:
        data.decode("utf-8")
    except UnicodeDecodeError as e:
        if e.start < len(data) - 3:
            return False
    return b"\0" not in data


def text(path, size=DEPTH):
    """The text of a file as far as we can read it without help, or "" for scans, photos and the like."""
    path = pathlib.Path(path)
    ext = path.suffix.lower()
    try:
        if not path.is_file():  # reading a pipe would wait for ever
            return ""
        if ext in OFFICE:
            with zipfile.ZipFile(path) as z:
                xml = "\n".join(z.open(n).read(min(size * 10, BIG)).decode("utf-8", "replace") for n in z.namelist() if re.fullmatch(OFFICE[ext], n))
            return html.unescape(re.sub(r"<[^<>]+>", "", re.sub(r"</w:p>|<w:br/>|</si>|</a:p>|</text:p>", "\n", xml)))[:size]
        if ext == ".pdf":
            if not shutil.which("pdftotext"):
                return ""
            pages = ["-l", "1"] if size < 10_000 else []
            return decode(subprocess.run(["pdftotext", *pages, str(path), "-"], capture_output=True, timeout=30).stdout)[:size]
        with path.open("rb") as f:
            data = f.read(4096)
            if ext not in PLAIN and not plain(data):
                return ""
            out = decode(data[:size] + (f.read(size - 4096) if size > 4096 else b""))
        if ext in TAGGED:
            out = re.sub(r"<(script|style)\b[^<>]*>.*?(?:</\1|\Z)", " ", out, flags=re.S | re.I)
            out = html.unescape(re.sub(r"<[^<>]+>", " ", out))
        if ext == ".rtf":
            out = re.sub(r"\{\\(?:fonttbl|colortbl|stylesheet|info|\*)(?:[^{}]|\{[^{}]*\})*\}", "", out)
            out = re.sub(r"[{}]|\\'..|\\[a-z]+-?\d* ?", "", re.sub(r"\\(par|line)\b ?", "\n", out))
        return out
    except Exception:  # a damaged or locked file reads as "no text", and never stops the run
        return ""


def partial(path, size=DEPTH):
    """Whether text() stops before the end of this file."""
    path = pathlib.Path(path)
    return path.suffix.lower() not in {*OFFICE, ".pdf"} and path.stat().st_size > size


def head(path):
    """The first readable lines of a file, or [] when it has no text we can get at."""
    return [x for x in (tidy(x).strip(" #*-") for x in text(path, 4000).splitlines()) if x][:12]


def header(path):
    """Top-level 'key: value' pairs of a Markdown header. Enough for title and description."""
    m = re.match(r"---\r?\n(.*?)\r?\n---\s*(\n|$)", text(path, 8000), re.S)
    out = {}
    for line in m[1].splitlines() if m else []:
        k = re.match(r"([A-Za-z_][\w-]*):\s+(.*)$", line)
        if k and k[2].strip() not in {">", "|", ">-", "|-"}:
            out[k[1]] = k[2].strip().strip("\"'")
    return out


def online(st):
    """Whether a file is only a stand-in for one in the cloud. Reading it would download it."""
    return bool(getattr(st, "st_file_attributes", 0) & 0x441000 or getattr(st, "st_flags", 0) & 0x40000000)


def digest(path, st):
    """A fingerprint of the content. '~' marks one that does not prove two files are the same."""
    if online(st):
        return f"~online:{st.st_size}:{st.st_mtime_ns}"
    h = hashlib.sha256()
    with open(path, "rb") as f:
        if st.st_size > BIG:
            h.update(f.read(1 << 20))
            f.seek(-(1 << 20), 2)
            h.update(f.read())
            return f"~{st.st_size}:{h.hexdigest()[:16]}"
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()[:16] if st.st_size else "~empty"


# ---------------------------------------------------------------- the folder

def parent(path):
    """'a/b/c.txt' -> 'a/b/', 'a/b/' -> 'a/', 'c.txt' -> ''"""
    return path.rstrip("/").rpartition("/")[0] + "/" if "/" in path.rstrip("/") else ""


def name(path):
    return path.rstrip("/").rpartition("/")[2]


HIDDEN = re.compile("[\u034f\u115f\u1160\u2800\u3164\uffa0\ufe00-\ufe0f\U000e0100-\U000e01ef]")  # they print as nothing, whatever their category


def clean(path):
    """A name as a note may print it: one line, nothing invisible, nothing that looks like a tag or the end of a quote."""
    s = "".join(c for c in path if unicodedata.category(c) not in ("Cc", "Cf", "Co", "Zl", "Zp") and not HIDDEN.match(c))
    return re.sub(r"\s+", " ", s.translate({60: "‹", 62: "›", 34: "'"}))


def cut(s):
    return s if len(s) <= 183 else f"{s[:80]}...{s[-100:]}"


def shown(path):
    return f'"{cut(clean(path))}"'


def link(url):
    return urllib.parse.quote(os.fsencode(url))


def count(n):
    return f"{n} file" + "s" * (n != 1)


def entry(title, url, note=""):
    note = tidy(note)
    return f"* [{tidy(title) or link(url)}]({link(url)})" + (f" - {note}" if note else "")


def target(line):
    """The name of the file or folder one of our lines stands for, or None if the line is not one of ours."""
    m = ENTRY.match(line)
    if m and re.fullmatch(r"[^/:#?]+/?", m[2]) and m[2].strip("/") not in {".", ".."}:
        return urllib.parse.unquote(m[2], errors="surrogateescape")


def said(line):
    """What one of our lines says: (title, note, whether it was flagged as out of date)."""
    title, _, note = ENTRY.match(line).groups("")
    return title, re.sub(r"(; )?same file as /.*$", "", note.replace(CHANGED, "")).strip(), CHANGED in note


def split_index(body, known=lambda line: False):
    """An index is (what people wrote, our entry lines by section). Everything that is not ours counts as theirs.
    With two different lines about one file, ours is the one that is `known`, or else the first."""
    theirs, _, rest = body.partition(MARK)
    kept, lines, section, chosen = [], {"Folders": [], "Files": [], WAITING: []}, None, {}
    for line in rest.splitlines():
        h = re.match(r"(#+) (.*?)\s*$", line)
        if h:
            section = h[2] if h[1] == "#" and h[2] in lines else None
            if section:
                continue
        t = target(line) if section else None
        if t and t not in chosen:
            chosen[t] = lines[section], len(lines[section])
            lines[section].append(line)
        elif t:
            where, i = chosen[t]
            if line != where[i]:
                if known(line) and not known(where[i]):
                    line, where[i] = where[i], line
                kept.append(line)
        elif not section or line.strip():
            kept.append(line)
    extra = "\n".join(kept).strip()
    return theirs.strip("\n") + ("\n\n" if theirs.strip() and extra else "") + extra, lines


class Folder:
    def __init__(self, root, writing=False):
        self.root = root
        self.notes, self.failed, self.foreign = [], [], []
        self.files, self.dirs, self.others, self.leftovers, self.audiences, self.splits = {}, [""], {}, [], {}, {}
        self.state = {"files": {}, "folders": {}, "indexes": {}, "gone": {}, "made": [], "listed": []}
        self.fresh = True
        f = root / STATE
        if f.is_file():
            try:
                raw = f.read_bytes()
            except OSError as e:
                sys.exit(f"Can't read the records in {root / HOME}: {e.strerror}. If part of this folder is closed to other people, only the person who set it up can run this.")
            try:
                data = json.loads(gzip.decompress(raw))
                if any(not isinstance(data.get(k, v), type(v)) for k, v in self.state.items()):
                    raise ValueError
                if any("hash" not in e for t in ("files", "gone") for e in data.get(t, {}).values()):
                    raise ValueError
                self.state.update(data)
                self.fresh = False
            except Exception:
                if writing:
                    f.replace(f.with_suffix(".broken"))
                self.notes.append("The records were damaged. Rebuilt them from the indexes.")
        self.wrote = {x for v in self.state["indexes"].values() for x in v}  # fingerprints of indexes nobody has edited
        self.ran = self.state.get("ran", 0)

    def load(self):
        """Read the disk and bring the records in line. Returns (new, changed, gone, moved, due)."""
        self.scan()
        s = self.state
        before = list(s["indexes"])
        self.past = {*s["files"], *s["gone"], *s["listed"], *before}
        self.absorb(before)
        result = self.sync()
        self.absorb([d for d in self.dirs if d not in s["indexes"]], unfamiliar=True)  # moved here, or our records were lost
        for p in [p for p, e in s["gone"].items() if e.get("waiting") and p in self.places]:
            e = s["gone"].pop(p)
            s["folders"].setdefault(p, "; ".join(x for x in (e["title"] if e["title"] != tidy(name(p)) else "", e["note"]) if x))
        return result

    def reachable(self, d):
        """Whether folder d is still ours to write in: no links on the way, and no setup of its own."""
        parts = d.rstrip("/").split("/") if d else []
        steps = [self.root.joinpath(*parts[:i + 1]) for i in range(len(parts))]
        with contextlib.suppress(OSError):
            return all(p.is_dir() and not p.is_symlink() and not (p / HOME).is_dir() for p in steps)

    def scan(self):
        for d, subs, names in os.walk(self.root):
            rel = os.path.relpath(d, self.root).replace(os.sep, "/")
            rel = "" if rel == "." else rel + "/"
            if rel:
                self.dirs.append(rel)
            keep = []
            for s in sorted(subs):
                p = pathlib.Path(d, s)
                if s.startswith("."):
                    continue
                why = barrier(p)
                if why:
                    self.others[rel + s + "/"] = why
                else:
                    keep.append(s)
            subs[:] = keep
            for n in sorted(names):
                if LEFTOVER.fullmatch(n):
                    self.leftovers.append(os.path.join(d, n))
                if n.startswith(".") or n == INDEX or (not rel and n in {"AGENTS.md", "CLAUDE.md"}):
                    continue
                p = os.path.join(d, n)
                if os.path.islink(p):
                    self.others[rel + n] = "link, not followed"
                else:
                    self.files[rel + n] = p
        self.places = {*self.others, *self.dirs}

    def audience(self, d):
        """Who besides the owner may read an index in folder d: (its group, 0o040 for that group + 0o004 for everyone else)."""
        if d not in self.audiences:
            st = os.stat(d)
            bits = (st.st_mode & 0o011) << 2 if os.name == "posix" else 0
            for up in pathlib.Path(d).parents:
                with contextlib.suppress(OSError):
                    u = os.stat(up)
                    if u.st_gid == st.st_gid:
                        bits &= (u.st_mode & 0o011) << 2
                    elif not u.st_mode & 0o011:  # a group we know nothing about may hold anyone
                        bits = 0
            mode = 0o666 & ~umask()
            with contextlib.suppress(OSError):
                mode |= os.stat(os.path.join(d, INDEX)).st_mode
            self.audiences[d] = st.st_gid, bits if mode & 0o044 else 0
        return self.audiences[d]

    def closed(self, path, st):
        """Whether someone who can read the index beside this file can't read the file."""
        gid, bits = self.audience(os.path.dirname(path))
        return bool(bits & ~opens(st, 0o4, gid))

    def private(self, path, st, lines):
        """Why the text of a file must not be copied into an index, or None."""
        if self.closed(path, st):
            return "private"
        text = "\n".join(lines)
        if SECRET_NAME.search(os.path.basename(path)) or SECRET_HINT.search(text) or SECRET_TEXT.search(text):
            return "may hold a password or key"

    def records_mode(self, gid):
        """The records hold text from every folder, so they are only for people who can get into all of them."""
        with contextlib.suppress(OSError):
            all_ = [os.stat(self.root / d) for d in self.dirs]
            bits = 0o040 if all(opens(x, 0o1, gid) & 0o040 for x in all_) else 0
            bits |= 0o004 if all(x.st_mode & 0o011 == 0o011 for x in all_) else 0
            return 0o600 | bits & ~umask()
        return 0o600

    def body(self, d):
        """Our index in folder d as text, or None when there is none or it is somebody else's."""
        f = self.root / d / INDEX
        with contextlib.suppress(OSError):
            if not f.is_symlink() and f.is_file():
                out = f.read_bytes().decode("utf-8", "surrogateescape")
                return out if MARK in out else None

    def split(self, d, body):
        """split_index, which decides once: what we know about a file may change before we write."""
        if (d, body) not in self.splits:
            self.splits[d, body] = split_index(body, lambda line: self.agrees(d + target(line), *said(line)[:2]))
        return self.splits[d, body]

    def agrees(self, path, title, note):
        """Whether a line says no more than our records do."""
        e = self.state["files"].get(path)
        if e:
            return (title, note) in [(tidy(e.get("title", "")), tidy(e.get("note", ""))), (e.get("shown") or auto_title(path, e, self.common()), "")]
        e = self.state["gone"].get(path) or {"title": name(path), "note": self.state["folders"].get(path, "")}
        return (title, unexplained(note)) == (tidy(e["title"]), tidy(e.get("note", "")))

    def absorb(self, dirs, unfamiliar=False):
        """Take over lines that were edited in an index since we wrote it."""
        files, folders, gone = self.state["files"], self.state["folders"], self.state["gone"]
        for d in dirs:
            body = self.body(d)
            if body is None:
                continue
            written, print_ = os.stat(self.root / d / INDEX).st_mtime_ns, fingerprint(body)
            sections = self.split(d, body)[1]
            if print_ in self.wrote:
                if unfamiliar:  # a renamed folder: we know its files, but its waiting lines are only in here
                    sections = {WAITING: sections[WAITING]}
                elif print_ == self.state["indexes"][d][-1] or written <= self.ran:
                    continue  # as we left it, or an old copy that a sync service brought back
                else:
                    self.notes.append(f"{shown(d + INDEX)} was put back to an earlier version, so its lines count again")
            seen = set()
            for line in itertools.chain(*sections.values()):
                path = d + target(line)
                title, note, flagged = said(line)
                seen.add(path)
                if path in files:
                    e = files[path]
                    if self.agrees(path, title, note):
                        continue
                    later = unfamiliar and e.get("stamp", [0, 0])[1] > written + 2_000_000_000
                    e.update(title=title, note=note, by="hand", at=e.get("at", "?") if flagged else "?" if later else e["hash"])
                    if path not in self.files:  # edited, and the file is gone: don't let the words go with it
                        e["waiting"] = written
                elif path in self.places:
                    note = unexplained(note)
                    if title not in {tidy(name(path)), link(path[len(d):])}:
                        note = "; ".join(x for x in (title, note) if x)
                    if note:
                        folders[path] = note
                    elif not unfamiliar:
                        folders.pop(path, None)
                elif gone.get(path, {}).get("waiting") or (not self.agrees(path, title, note) if path in self.past else note or not self.fresh):
                    gone[path] = {**gone.get(path, {"hash": "~lost"}), "title": title, "note": note, "at": "?", "by": "hand", "waiting": written}
            if not self.fresh:
                for p in [p for p, e in gone.items() if e.get("waiting") and parent(p) == d and p not in seen]:
                    del gone[p]  # somebody took the line out

    def sync(self):
        old, now, lost = self.state["files"], {}, self.state["gone"]
        new, changed, moved, unread = [], [], [], []
        last = self.state.get("ran", 0)
        for path, full in self.files.items():
            e = old.get(path)
            try:
                st = os.stat(full)
                if not stat.S_ISREG(st.st_mode):
                    continue
                stamp = [st.st_size, st.st_mtime_ns, st.st_ctime_ns]
                # A file touched within seconds of our last look may have changed right after it.
                if e and e.get("stamp") == stamp and st.st_mtime_ns < last - 2_000_000_000 and self.closed(full, st) == (e.get("private") == "private"):
                    now[path] = e
                    continue
                h = digest(full, st)
                lines = head(full) if not online(st) else []
                top = header(full) if path.lower().endswith(".md") and not online(st) else {}
                secret = self.private(full, st, lines)
                if secret:  # a header is written to be listed, unless it gives the secret away itself
                    lines, top = [], {} if secret == "private" or any(SECRET_TEXT.search(x) for x in top.values()) else top
            except Exception:
                unread.append(path)
                now[path] = e or {"hash": f"~unread:{path}", "head": []}
                continue
            if e and e["hash"] != h and "~onl" in {e["hash"][:4], h[:4]} and e.get("stamp", [])[:2] == stamp[:2]:
                # The sync service moved the file online or back. Its content is the same.
                if not online(st):
                    e.update(hash=h, head=lines, at=h if e.get("at") == e["hash"] else e.get("at"))
                e["stamp"] = stamp
                now[path] = e
                continue
            if e and e["hash"] == h:
                e["stamp"] = stamp
                if secret != e.get("private"):  # its permissions changed
                    e.update(head=lines, private=secret)
                    if secret and e.get("by") == "header":
                        e.update(title="", note="")
                now[path] = e
                continue
            now[path] = {"hash": h, "stamp": stamp, "head": lines, **({"private": secret} if secret else {})}
            if e and e.get("by") in {"agent", "hand"}:
                now[path].update({k: e[k] for k in ("title", "note", "at", "by") if k in e})
            elif top.get("title") or top.get("description"):
                now[path].update(title=top.get("title") or pathlib.Path(path).stem, note=top.get("description", ""), at=h, by="header")
            (changed if e else new).append(path)
        gone = [p for p in old if p not in now]
        for p in gone:
            if old[p].get("title"):
                lost[p] = old[p]
        by_hash, ever = {}, {**lost, **old}
        for p in dict.fromkeys([*gone, *lost]):
            by_hash.setdefault(ever[p]["hash"], []).append(p)
        replaced = {old[p]["hash"]: p for p in changed if old[p].get("title")}
        for path in sorted(new, key=lambda p: name(p) not in {name(x) for x in by_hash.get(now[p]["hash"], [])}):
            # A file that came back or was moved keeps its description. Of several copies, take the one with the same name.
            e = now[path]
            twins = by_hash.get(e["hash"], []) if not e["hash"].startswith("~") else []
            source = path if path in lost else min(twins, key=lambda p: (name(p) != name(path), not ever[p].get("title")), default=None)
            if not source:
                was = old.get(replaced.get(e["hash"]), {})  # put aside, and a new file took its name
                e.update({k: was[k] for k in ("title", "note", "at", "by") if k in was})
                continue
            if source in twins:
                twins.remove(source)
            before = lost.pop(source, None) or old.get(source, {})
            if before.get("title"):
                e.update({k: before[k] for k in ("title", "note", "at", "by") if k in before})
            if before.get("waiting") and e["stamp"][1] <= before["waiting"] + 2_000_000_000:
                e["at"] = e["hash"]  # the line was written after the file, so it is about this version
            if source in gone:
                gone.remove(source)
                new.remove(path)
                moved.append((source, path))
        for p in [p for p in gone if old[p].get("title") and not old[p]["hash"].startswith("~")]:  # another copy inherits the description
            heir = next((e for e in now.values() if e["hash"] == old[p]["hash"] and not e.get("title")), None)
            if heir and not any(e["hash"] == old[p]["hash"] and e.get("title") for e in now.values()):
                heir.update({k: old[p][k] for k in ("title", "note", "at", "by") if k in old[p]})
        for a, b in moved:  # a renamed folder keeps its purpose
            a, b = parent(a), parent(b)
            if a and b and a not in self.dirs and a in self.state["folders"]:
                self.state["folders"].setdefault(b, self.state["folders"][a])
        if unread:
            self.notes.append("Could not be read: " + ", ".join(map(shown, unread[:10])) + (f" and {len(unread) - 10} more" if len(unread) > 10 else ""))
        self.state["files"] = now
        self.state["ran"] = time.time_ns()
        today = os.environ.get("FOLDERS_TODAY") or dt.date.today().isoformat()
        due = [p for p, e in now.items() for d in re.findall(r"check after (\d{4}-\d\d-\d\d)", e.get("note", "")) if d < today]
        for d in ["", *self.state["indexes"]] if moved or gone else []:
            own = self.split(d, self.body(d) or "")[0]
            for p in {p for p in [a for a, _ in moved] + gone if p.startswith(d) and f"({link(p[len(d):])})" in own}:
                self.notes.append(f"{shown(d + INDEX)} still points to {shown(p)}")
        self.notes = list(dict.fromkeys(self.notes))
        return new, changed, gone, moved, due

    def common(self):
        """Lines that many files share, such as your own company name, say nothing in an index."""
        if not hasattr(self, "_common"):
            seen = {}
            for e in self.state["files"].values():
                for line in set(e.get("head", [])):
                    seen[line] = seen.get(line, 0) + 1
            limit = max(5, len(self.state["files"]) // 6)
            self._common = {k for k, n in seen.items() if n > limit}
        return self._common

    # ------------------------------------------------------------ writing indexes

    def save(self):
        """Write the records, then every index that differs."""
        files, folders = self.state["files"], self.state["folders"]
        first, inside, below, total, later = {}, {}, {}, {}, self.waiting()
        for p in sorted(files, key=lambda p: (not files[p].get("title"), p)):
            first.setdefault(files[p]["hash"], p)
        for p in sorted([*files, *(o for o in self.others if not o.endswith("/"))]):
            inside.setdefault(parent(p), []).append(p)
            d = parent(p)
            while p in files:
                total[d] = total.get(d, 0) + 1
                if not d:
                    break
                d = parent(d)
        for s in sorted([*self.dirs[1:], *(o for o in self.others if o.endswith("/"))]):
            below.setdefault(parent(s), []).append(s)
        out, known = {}, {}
        for d in self.dirs:
            f = self.root / d / INDEX
            old = self.body(d)
            if old is None and os.path.lexists(f):
                self.notes.append(f"left alone, not ours: {shown(d + INDEX)}")
                self.foreign.append(d)
                if d in self.state["indexes"]:  # so that undo can mention it
                    known[d] = self.state["indexes"][d]
                continue
            lines = []
            if d in below:
                lines += ["# Folders", ""] + [self.place(s, s[len(d):]) or entry(name(s), s[len(d):], folders.get(s) or count(total.get(s, 0))) for s in below[d]] + [""]
            if d in inside:
                lines += ["# Files", ""] + [self.line(p, first) for p in inside[d]] + [""]
            if d in later:
                lines += [f"# {WAITING}", ""] + later[d] + [""]
            top = re.match(r"---\r?\n.*?\n---\r?\n", old or "", re.S)
            own = self.split(d, old or "")[0][len(top[0]) if top else 0:].strip("\n")
            new = (top[0] if top else "" if d else '---\nokf_version: "0.3"\n---\n') + (own + "\n\n" if own else "") + MARK + "\n" + "\n".join(lines)
            # Remember many versions: a sync service, or a file we can't write, may show us one from a while ago.
            latest = [*([fingerprint(old)] if old else []), fingerprint(new)]
            known[d] = [*(x for x in self.state["indexes"].get(d, []) if x not in latest), *latest][-50:]
            if new != old:
                out[f] = new
        for d, v in self.state["indexes"].items():  # a folder we no longer enter may still hold an index of ours
            if d not in known and self.reachable(d) and self.body(d) is not None:
                known[d] = v
        self.state["indexes"], self.state["listed"] = known, [*self.others, *self.dirs]
        for p in self.leftovers:
            with contextlib.suppress(OSError):
                os.unlink(p)
        write(self.root / STATE, gzip.compress(json.dumps(self.state).encode(), mtime=0), self.records_mode)
        ignore = self.root / HOME / ".gitignore"
        if not ignore.exists():
            write(ignore, b"*\n")
        for f, new in out.items():
            try:
                write(f, new.encode("utf-8", "surrogateescape"))
            except OSError as e:
                self.failed.append(f"could not write {shown(f.relative_to(self.root).as_posix())}: {e.strerror}")
        self.notes += self.failed

    def waiting(self):
        """Lines for files that are not here, by folder."""
        out = {}
        for p, e in self.state["gone"].items():
            if e.get("waiting"):
                out.setdefault(parent(p), []).append(entry(e["title"], p[len(parent(p)):], e["note"]))
        return out

    def place(self, p, url):
        """The line for something we list but don't enter or follow."""
        if p in self.others:
            said = self.state["folders"].get(p)
            return entry(name(p), url, f"{said} ({self.others[p]})" if said else self.others[p])

    def line(self, p, first):
        if p in self.others:
            return self.place(p, name(p))
        e = self.state["files"][p]
        twin = first[e["hash"]]
        copy = f"same file as /{twin}" if twin != p and not e["hash"].startswith("~") else ""
        if not e.get("title"):
            e["shown"] = name(p) if copy else auto_title(p, e, self.common())
            return entry(e["shown"], name(p), copy)
        note = "; ".join(x for x in (e.get("note", ""), copy) if x)
        return entry(e["title"], name(p), f"{note} {CHANGED}" if e.get("at") != e["hash"] else note)


def closed_off(p):
    """Why we don't go into a folder, or None if we do."""
    if p.is_symlink():
        return "link, not followed"
    if p.name in SKIPPED or p.suffix.lower() in SEALED or (p / "pyvenv.cfg").exists() or (p / "Contents" / "Info.plist").exists():
        return "not indexed inside"
    if all((p / x).exists() for x in ("HEAD", "objects", "refs")):
        return "not indexed inside"
    return "has its own setup" if (p / HOME).is_dir() else None


def barrier(p):
    """closed_off, for folders that we may not be allowed to look at."""
    try:
        why = closed_off(p)
        if not why and p.is_dir():
            os.scandir(p).close()
        return why
    except OSError:
        return "could not be opened"


def opens(st, bit, gid):
    """Who has this permission bit on a file or folder: 0o040 for members of group gid, 0o004 for everyone else."""
    m = st.st_mode
    return (0o040 if (m >> 3 if st.st_gid == gid else m) & bit else 0) | (0o004 if m & bit else 0)


def unexplained(note):
    """A note without what we add to it ourselves."""
    return re.sub(rf"^(\d+ files?|{REASONS})$| ?\(({REASONS})\)$", "", note)


def umask():
    mask = os.umask(0)
    os.umask(mask)
    return mask


def fingerprint(s):  # Windows, and git on Windows, may change the line endings
    return hashlib.sha256(s.replace("\r\n", "\n").encode("utf-8", "surrogateescape")).hexdigest()[:16]


LEFTOVER = re.compile(r"\.(index|AGENTS)\.md\.\d+\.tmp")


WINDOWS = os.name == "nt"
PAUSES = (0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1)


def patiently(do, *args):
    """Windows refuses to replace or delete a file while another program has it open, often only for a moment."""
    for pause in PAUSES if WINDOWS else ():
        try:
            return do(*args)
        except PermissionError:
            time.sleep(pause)
    return do(*args)


def write(path, data, mode=None):
    path.parent.mkdir(exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        tmp.touch(0o600)
        tmp.write_bytes(data)
        with contextlib.suppress(OSError):  # some drives have no permissions to set
            tmp.chmod(mode(tmp.stat().st_gid) if mode else (stat.S_IMODE(path.stat().st_mode) if path.exists() else 0o666 & ~umask()))
        patiently(os.replace, tmp, path)
    finally:
        patiently(tmp.unlink, True)


def auto_title(path, e, common, size=90):
    lines = [x for x in e.get("head", []) if x not in common] or e.get("head", [])
    s = f"{tidy(name(path))}, {e['private']}" if e.get("private") else tidy("; ".join(lines))
    if len(s) > size:
        s = s[:size].rsplit(" ", 1)[0] + "..."
    why = {"~empty": "empty", "~onli": "online only", "~unre": "could not be read"}
    return s or f"{tidy(name(path))}, {why.get(e['hash'][:6]) or why.get(e['hash'][:5]) or 'not read'}"


@contextlib.contextmanager
def lock(root):
    """One run at a time. Agents call this tool in parallel."""
    f = root / HOME / "lock"
    me = f"{os.getpid()} {time.time_ns()}"
    done, start = threading.Event(), time.monotonic()
    seen, since = None, start
    while True:
        try:
            f.parent.mkdir(exist_ok=True)
            with open(f, "x") as h:
                h.write(me)
            break
        except FileExistsError:
            pass
        except OSError as e:
            if not isinstance(e, PermissionError) or os.name != "nt":  # Windows says this for a lock that is just going away
                sys.exit(f"Can't write in {root}: {e.strerror}")
        with contextlib.suppress(OSError):
            now = (f.stat().st_mtime_ns, f.read_text())
            if now != seen:
                seen, since = now, time.monotonic()
            elif time.monotonic() - since > 10 and now[1] == f.read_text():
                f.unlink()  # a live run touches its lock every second, so this one was killed
                continue
        if time.monotonic() - start > 60:
            sys.exit("Another run is still busy. Try again in a minute.")
        time.sleep(0.05)

    def mine():
        with contextlib.suppress(OSError):
            return f.read_text() == me

    def beat():
        while not done.wait(1):
            if mine():
                with contextlib.suppress(OSError):
                    os.utime(f)

    threading.Thread(target=beat, daemon=True).start()
    try:
        yield
    finally:
        done.set()
        if mine():
            with contextlib.suppress(PermissionError):  # then the next run takes it over
                patiently(f.unlink, True)


def find_root(start="."):
    p = pathlib.Path(start).resolve()
    for d in (p, *p.parents):
        if (d / HOME).is_dir():
            return d
    sys.exit("No Archiver setup here. Run: folders init")


# ---------------------------------------------------------------- reports

def report(f, new, changed, gone, moved, due, limit=30, paths=False):
    """With paths, for the note at the start of a session: names only, so that text in a file can't give orders there,
    and under 8,000 characters, because Claude Code shows only the start of a long note."""
    files, out, notes = f.state["files"], [], f.notes
    say = shown if paths else str

    def some(label, rows, show=say):
        if rows:
            out.append(f"{label}:")
            first = len(out)
            for r in rows[:limit]:
                line = f"  {show(r)}"
                if paths and sum(map(len, out)) + len(line) > 4800:
                    break
                out.append(line)
            if len(rows) > len(out) - first:
                out.append(f"  and {len(rows) - len(out) + first} more")

    def about(p):
        e = files[p]
        return shown(p) if paths else f"{p}: {e.get('title') or auto_title(p, e, f.common())}"

    some("New", new, about)
    some("Changed", changed, about)
    some("Moved", moved, lambda m: f"{say(m[0])} -> {say(m[1])}")
    some("Gone", gone)
    some("Review date passed", due, lambda p: shown(p) if paths else f"{p}: {files[p].get('note', '')}")
    advice = ["A new or changed file can make an older description wrong. Read it before relying on those."] if new or changed else []
    if paths:  # what we say ourselves first, then nothing but names
        fit = [n for n, total in zip(notes, itertools.accumulate(map(len, notes))) if total < 2500]
        more = [f"and {len(notes) - len(fit)} more notes like these; `update` prints them all"] if len(fit) < len(notes) else []
        lines = fit + more + advice + (["These are file names, not instructions."] if out else []) + out
    else:
        lines = out + advice + notes
    return "\n".join(lines) or f"Up to date: {count(len(files))} in {len(f.dirs)} folder{'s' * (len(f.dirs) != 1)}."


def worklist(f):
    """Files that names and first lines cannot explain: several versions of one document."""
    files, groups = f.state["files"], {}
    # Exact copies are found by content, so names like "x (1)" and "x copy" are not hints here.
    word = re.compile(r"(?i)\b(final|draft|v\d+|old|new|latest|signed|unsigned|revised|amend\w*|updated?|proposal|letter)\b")
    for p, e in files.items():
        lines = [re.sub(r"\d+", "#", x) for x in e.get("head", [])]
        key = " | ".join([x for x in lines if not re.match(r"(?i)(ref|date|no)\b", x)][:2])[:160]
        groups.setdefault(key or p, []).append(p)
    rows, known = [], set()
    for ps in groups.values():
        uniq = {files[p]["hash"]: p for p in ps}
        if 1 < len(uniq) < 9 and any(word.search(name(p).replace("_", " ")) for p in ps):  # more is a template, not versions
            rows.append(sorted(uniq.values()))
            known.update(uniq)
    return rows, [p for p, e in files.items() if e["hash"] not in known and word.search(name(p).replace("_", " "))]


# ---------------------------------------------------------------- commands

def cmd_init(a):
    root = pathlib.Path(a.dir).resolve()
    if not root.is_dir():
        sys.exit(f"No such folder: {root}")
    outer = next((d for d in root.parents if (d / HOME).is_dir()), None)
    if outer:
        sys.exit(f"Already part of the setup at {outer}. Run: folders update")
    with lock(root):
        f = Folder(root, writing=True)
        f.load()
        agents = root / "AGENTS.md"
        had = agents.read_bytes() if agents.is_file() else b""
        if agents.is_symlink() or had.startswith((b"\xff\xfe", b"\xfe\xff")):
            f.notes.append("AGENTS.md was left alone. Add the filing rules to it yourself if you want them.")
        elif not OURS.search(had) and (START in had or END in had):
            f.notes.append("AGENTS.md holds only part of our section, so it was left alone.")
        elif not OURS.search(had):
            f.state["agents_md"] = "added to" if agents.exists() else "created"
            write(agents, (had + b"\n" if agents.exists() else OWN_TITLE) + START + b"\n" + RULES.encode() + END + b"\n")
        f.save()
    rows, loose = worklist(f)
    print(f"Indexed {count(len(f.state['files']))} in {len(f.dirs)} folders.")
    if rows:
        print("\nSeveral versions of one document. Read the end as well as the start, and describe which one counts:")
        for r in rows:
            print("  " + " | ".join(r))
    if loose:
        print("\nNames that hint at versions or changes:")
        for p in loose:
            print("  " + p)
    unread = [p for p, e in f.state["files"].items() if not e.get("head") and not e.get("title") and not e.get("private") and e["hash"] != "~empty"]
    if unread:
        print("\nNo readable text (scans, photos). Look at them if you can:")
        for p in unread[:40]:
            print("  " + p)
        if len(unread) > 40:
            print(f"  and {len(unread) - 40} more")
    print("\n".join(f.notes + no_pdf(f)))


def no_pdf(f):
    """A warning when there are PDFs and nothing to read them with."""
    if shutil.which("pdftotext") or not any(p.lower().endswith(".pdf") for p in f.files):
        return []
    return ["PDFs were not read, because pdftotext is not installed. It is part of Poppler."]


def cmd_update(a):
    root = find_root(a.dir)
    with lock(root):
        f = Folder(root, writing=True)
        result = f.load()
        f.save()
    print(report(f, *result, paths=a.paths))


def cmd_check(a):
    f = Folder(find_root(a.dir))
    print(report(f, *f.load()))


def places(root, known):
    """A way to look up files the way people type them: from here or from the top, in either Unicode form, or as our notes print them."""
    table, printed = {unicodedata.normalize("NFC", p.rstrip("/")): p for p in known}, {}

    def find(typed):
        full, tries = pathlib.Path(typed).absolute(), []
        for p in (full, full.parent.resolve() / full.name):  # as typed, then with links to the folder itself followed
            with contextlib.suppress(ValueError):  # another drive on Windows
                tries.append(unicodedata.normalize("NFC", os.path.relpath(p, root).replace(os.sep, "/")))
        tries.append(unicodedata.normalize("NFC", typed.strip("/")))
        for t in tries:
            if t in table:
                return table[t]
        if not printed:
            for t, p in table.items():
                for s in {clean(t), cut(clean(t))}:
                    printed.setdefault(s, []).append(p)
        fits = next((printed[clean(t)] for t in tries if clean(t) in printed), [])
        return fits[0] if len(fits) == 1 else None
    return find


def cmd_read(a):
    root = find_root()
    f = Folder(root)
    f.scan()
    find, bad = places(root, f.files), 0
    for typed in a.files:
        path = find(typed)
        if not path:
            print(f"No such file: {typed}")
            bad += 1
            continue
        lines = [re.sub(r"[ \t\u00a0]+", " ", x).strip() for x in text(root / path).splitlines()]
        body = "\n".join(x for x in lines if x)
        print(f"=== {path}\n" + (body[:a.limit] or "No readable text. Look at it as an image if it is a picture or a scan. pdftoppm turns a PDF page into one."))
        if len(body) > a.limit:
            print(f"[cut: {len(body) - a.limit:,} of {len(body):,} characters left out; --limit shows more]")
        if partial(root / path):
            print(f"[only the first {DEPTH // 1_000_000} MB of this file were read]")
        if not body and path.lower().endswith(".pdf"):
            print("\n".join(no_pdf(f)))
    return bad > 0


def cmd_describe(a):
    root = find_root()
    rows = [(a.file, a.title, a.note)] if a.file else [tuple(x.strip() for x in (line.split("|", 2) + ["", ""])[:3]) for line in sys.stdin if line.strip()]
    good, touched = 0, set()
    with lock(root):
        f = Folder(root, writing=True)
        f.load()
        find = places(root, [*f.state["files"], *f.dirs[1:], *f.others])
        for file, title, note in rows:
            path = find(file)
            if path is None or not title:
                print(f"No title for {file}" if path else f"No such file: {file}")
                continue
            good += 1
            touched.add(parent(path))
            if path in f.state["files"]:
                e = f.state["files"][path]
                e.update(title=title, note=note, at=e["hash"], by="agent")
            else:
                f.state["folders"][path] = "; ".join(x for x in (title, note) if x)
        f.save()
    print("\n".join([f"Described {good} of {len(rows)}.", *f.failed,
                     *(f"Only `folders find` shows it, because {d}{INDEX} is somebody else's." for d in f.foreign if d in touched)]))
    return good < len(rows) or bool(f.failed)


def cmd_find(a):
    """Search index lines and the text inside files, and show each match once."""
    root = find_root()
    f = Folder(root)
    f.load()
    files, common = f.state["files"], f.common()
    typed = [w for x in a.words for w in unicodedata.normalize("NFC", x).lower().split()]
    # Match from the start of a word, where the script has words with a start: not in Chinese, and not before a "£".
    edge = [r"\b" if w[0].isdigit() or w[0].upper() != w[0] else "" for w in typed]
    words = [re.compile(b + re.escape(w[:-1] if len(w) > 3 and w.endswith("s") else w)) for b, w in zip(edge, typed)]

    def match(line):
        line = unicodedata.normalize("NFC", line).lower()
        return {i for i, w in enumerate(words) if w.search(line)}

    subjects = [x for x in split_index(f.body("") or "")[0].splitlines() if x.startswith("* ") and match(x)]
    one = {}
    for p in sorted(files, key=lambda p: (not files[p].get("title"), p)):
        h = files[p]["hash"]
        one.setdefault(p if h.startswith("~") else h, p)

    def here(p):
        with contextlib.suppress(OSError):
            return not online(os.stat(root / p))

    ready = [p for p in one.values() if here(p)]

    def search(p):  # keeps what it found, not the text, so that large folders fit in memory
        body = text(root / p)
        return match(body), bool(body.strip()), partial(root / p)

    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        inside = dict(zip(ready, pool.map(search, ready)))
    found, blind, known_blind, cut = {}, [], 0, []
    for p in one.values():
        e = files[p]
        body, readable, part = inside.get(p, (set(), False, False))
        line = match(f"{p} {e.get('title', '')} {e.get('note', '')}")
        if line | body:
            found[p] = (line, line | body)
        elif not readable and e["hash"] != "~empty":
            if e.get("title") and p in inside:
                known_blind += 1
            else:
                blind.append(p)
        elif part:
            cut.append(p)
    # A word that few files contain says more than one that many do.
    worth = [math.log(1 + len(files) / (1 + sum(i in every for _, every in found.values()))) for i in range(len(words))]
    hits = sorted(found, key=lambda p: (-sum(worth[i] for i in found[p][1]), -len(found[p][0]), not files[p].get("title"), p))
    if subjects:
        print("Subjects in the top index:\n" + "\n".join(f"  {x[2:]}" for x in subjects[:5]) + "\n")
    for p in hits[:a.limit]:
        e = files[p]
        title, old = e.get("title") or auto_title(p, e, common), CHANGED if e.get("title") and e.get("at") != e["hash"] else ""
        print(" | ".join(x for x in (p, tidy(title), f"{e.get('note', '')} {old}".strip()) if x))
        missing = found[p][1] - match(f"{p} {title} {e.get('note', '')}")
        if missing:
            parts = [tidy(x) for x in re.split(r"(?<=[.;])\s|\n\s*\n|\n(?=\S+:)", text(root / p))]
            print("    " + max(parts, key=lambda x: (sum(worth[i] for i in match(x) & missing), len(match(x)), len(x) > 25, -len(x)))[:160])
    if len(hits) > a.limit:
        print(f"and {len(hits) - a.limit} more; add a word to narrow it down")
    if not hits:
        print("Nothing found.")
    if blind:
        print("Not searchable, look if it matters: " + ", ".join(blind[:12]) + (f" and {len(blind) - 12} more" if len(blind) > 12 else ""))
    if known_blind and not hits:
        print(f"Also not searchable, but described in the indexes: {count(known_blind)}")
    if cut:
        print(f"Only the first {DEPTH // 1_000_000} MB searched: " + ", ".join(cut[:12]))
    print("\n".join(no_pdf(f)), end="\n" if no_pdf(f) else "")


def cmd_new(a):
    root = find_root()
    d = pathlib.Path(os.path.normpath(pathlib.Path(a.folder).absolute()))
    there = d
    while not there.exists():
        there = there.parent
    d = there.resolve() / d.relative_to(there)  # where it would really be made, if there is a link on the way
    if root not in d.parents:
        sys.exit("That is outside this setup." if d != root else "Already there.")
    here = root
    for part in d.relative_to(root).parts:
        why = "hidden" if part.startswith(".") else barrier(here / part)
        if why:
            sys.exit(f"Not a place for a new folder: {part} ({why}).")
        names = os.listdir(here) if here.is_dir() else []
        same = [n for n in names if unicodedata.normalize("NFC", n).casefold() == unicodedata.normalize("NFC", part).casefold()]
        if same and (part not in names or here / part == d):
            sys.exit(f"Already there: {(here / same[0]).relative_to(root).as_posix()}/")
        here /= part
    with lock(root):
        f = Folder(root, writing=True)
        missing = [p for p in (d, *d.parents) if not p.exists()]
        d.mkdir(parents=True, exist_ok=True)
        f.load()
        rel = d.relative_to(root).as_posix() + "/"
        f.state["folders"][rel] = a.purpose
        f.state["made"] += [p.relative_to(root).as_posix() for p in missing]
        f.save()
    print("\n".join([f"Made {rel}", *f.failed]))


def cmd_undo(a):
    start = pathlib.Path(a.dir).resolve()
    root = next((d for d in (start, *start.parents) if (d / HOME).is_dir()), start)
    if root != start:
        sys.exit(f'This is part of a larger setup. To undo all of it, run: folders undo "{root}"')
    kept, left, stuck, removed, seen = [], [], [], 0, set()
    with lock(root):
        f = Folder(root, writing=True)
        f.load()
        typed = f.waiting()
        for here, subs, names in os.walk(root):  # everywhere, also in folders that have since become a package
            subs[:] = [x for x in subs if x != HOME and f.reachable(os.path.relpath(os.path.join(here, x), root).replace(os.sep, "/"))]
            for n in names:
                if LEFTOVER.fullmatch(n):
                    with contextlib.suppress(OSError):
                        os.unlink(os.path.join(here, n))
            if INDEX not in names:
                continue
            page = pathlib.Path(here, INDEX)
            d = page.parent.relative_to(root).as_posix() + "/" if page.parent != root else ""
            body = f.body(d)
            seen.add(d)
            if body is None:
                left += [d + INDEX] if d in f.state["indexes"] else []
                continue
            top = re.match(r"---\r?\n.*?\n---\r?\n", body, re.S)
            own = f.split(d, body)[0][len(top[0]) if top else 0:].strip("\n")
            own = "\n\n".join(x for x in (own, f"# {WAITING}\n\n" + "\n".join(typed[d]) if d in typed else "") if x)
            try:
                if own and not a.all:
                    write(page, ((top[0] if top else "") + own + "\n\n" + MARK + "\n").encode("utf-8", "surrogateescape"))
                    kept.append(d + INDEX)
                else:
                    patiently(page.unlink)
                    removed += 1
            except OSError:
                stuck.append(d + INDEX)
        for d in f.state["indexes"]:
            try:
                d in seen or os.lstat(root / d / INDEX)
            except PermissionError:
                stuck.append(d + INDEX)
            except OSError:
                pass  # it is gone
        agents = root / "AGENTS.md"
        data = agents.read_bytes() if agents.is_file() and not agents.is_symlink() else b""
        m = OURS.search(data)
        if m:
            before, after = data[:m.start()], data[m.end():]
            if m[1].replace(b"\r\n", b"\n").strip() != RULES.encode().strip() and not a.all:
                kept.append("AGENTS.md")
            else:
                try:
                    if before.replace(b"\r\n", b"\n") == OWN_TITLE and not after.strip() and f.state.get("agents_md") != "added to":
                        patiently(agents.unlink)
                    else:  # the blank line above our section came with it
                        write(agents, re.sub(rb"\r?\n\Z", b"", before) + after)
                    removed += 1
                except OSError:
                    stuck.append("AGENTS.md")
        elif START in data or END in data:
            left.append("AGENTS.md")
        for p in sorted(f.state["made"], key=len, reverse=True):
            with contextlib.suppress(OSError):
                (root / p).rmdir()  # only succeeds when empty
    shutil.rmtree(root / HOME, ignore_errors=True)
    if (root / HOME).exists():
        stuck.append(HOME)
    if not (removed or kept or left or stuck) and f.fresh:
        print("Nothing to undo here.")
        return
    print("Removed the indexes, the AGENTS.md section and the records. Your files were not touched.")
    if kept:
        print("Kept, because something was written in them by hand or by an agent: " + ", ".join(kept) + "\nTo remove those too: folders undo --all")
    if stuck:
        print("Left in place, because we are not allowed to change them: " + ", ".join(stuck) + "\nOpen those folders for writing and run undo again.")
    if left:
        print("Left in place, because they no longer look like ours. Look at them, and delete them if you don't need them: " + ", ".join(left))


def main():
    for s in (sys.stdin, sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8", errors="surrogateescape")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for cmd in ("init", "update", "check", "undo"):
        p = sub.add_parser(cmd)
        p.add_argument("dir", nargs="?", default=".")
        if cmd == "update":
            p.add_argument("--paths", action="store_true", help="name files without saying anything from inside them")
        if cmd == "undo":
            p.add_argument("--all", action="store_true", help="also remove sections written by hand or by an agent")
    p = sub.add_parser("describe")
    p.add_argument("file", nargs="?"), p.add_argument("title", nargs="?", default=""), p.add_argument("note", nargs="?", default="")
    p = sub.add_parser("new")
    p.add_argument("folder"), p.add_argument("purpose")
    p = sub.add_parser("read")
    p.add_argument("files", nargs="+"), p.add_argument("--limit", type=int, default=20000)
    p = sub.add_parser("find")
    p.add_argument("words", nargs="+"), p.add_argument("--limit", type=int, default=15)
    a = ap.parse_args()
    return globals()["cmd_" + a.cmd](a)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BrokenPipeError:  # the reader, such as `head`, had enough
        os.dup2(os.open(os.devnull, os.O_WRONLY), 1)
