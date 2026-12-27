"""Random edits by people and agents. Whatever happens, files stay as they are and typed words stay in an index.

More runs: python3 tests/test_random.py 500, or from one number to another: python3 tests/test_random.py 500 1000"""
import argparse
import contextlib
import gzip
import io
import json
import pathlib
import random
import re
import shutil
import sys
import tempfile
import unittest
import urllib.parse

from test_edges import tool
from test_folders import MARK, Case

T = tool()
LINE = re.compile(r"\* \[(.*?)\]\((\S+)\)(?: - (.*))?$")


class World:
    """A folder, what is in it, and which typed words must still be there."""

    def __init__(self, root, seed):
        self.root, self.r, self.log = root, random.Random(seed), []
        self.files, self.dirs, self.n = {}, [""], 0     # path -> text
        self.about = {}                                 # path -> word in the description of a file
        self.free = {}                                  # folder -> words outside our lines, and lines about missing files
        self.renamed, self.changed, self.edited, self.copied, self.old = set(), set(), set(), set(), {}
        for _ in range(4):
            self.make_folder()
        for _ in range(8):
            self.make_file()

    def word(self):
        self.n += 1
        return f"w{self.n}x"

    def say(self, *what):
        self.log.append(" ".join(map(str, what)))

    # ---- files

    def make_folder(self):
        d = self.r.choice(self.dirs) + f"d{self.word()}/"
        (self.root / d).mkdir()
        self.dirs.append(d), self.say("mkdir", d)

    def make_file(self):
        p = self.r.choice(self.dirs) + self.r.choice(["a", "b", f"f{self.word()}"]) + ".txt"
        if p not in self.files:
            self.store(p, f"text {self.word()}"), self.say("new file", p)

    def store(self, p, text):
        self.files[p] = text
        (self.root / p).write_text(text)

    def change_file(self):
        if self.files:
            p = self.r.choice(sorted(self.files))
            self.store(p, f"changed {self.word()}"), self.changed.add(p), self.say("change", p)
            if p in self.renamed:
                self.about.pop(p, None)  # moved and changed in one go: nobody can tell that it is the same file

    def copy_file(self):
        if self.files:
            p, d = self.r.choice(sorted(self.files)), self.r.choice(self.dirs)
            q = f"{d}copy{self.word()}.txt"
            self.store(q, self.files[p]), self.copied.add(self.files[p]), self.say("copy", p, q)

    def move(self, p, q):
        self.files[q] = self.files.pop(p)
        if p in self.about:
            w = self.about.pop(p)
            if p not in self.changed:
                self.about[q] = w
        self.renamed.add(q)

    def rename_file(self):
        if self.files:
            p, d = self.r.choice(sorted(self.files)), self.r.choice(self.dirs)
            q = f"{d}moved{self.word()}.txt"
            (self.root / p).rename(self.root / q)
            self.move(p, q), self.say("rename", p, q)

    def delete_file(self):
        if self.files:
            p = self.r.choice(sorted(self.files))
            (self.root / p).unlink()
            self.files.pop(p), self.about.pop(p, None), self.say("delete", p)

    def rename_folder(self):
        d = self.r.choice(self.dirs)
        if d:
            new = d.rstrip("/").rpartition("/")[0]
            new = (new + "/" if new else "") + f"r{self.word()}/"
            (self.root / d).rename(self.root / new)
            for p in [p for p in self.files if p.startswith(d)]:
                self.move(p, new + p[len(d):])
            self.dirs = [new + x[len(d):] if x.startswith(d) else x for x in self.dirs]
            self.free = {new + x[len(d):] if x.startswith(d) else x: w for x, w in self.free.items()}
            self.say("rename folder", d, new)

    def delete_folder(self):
        d = self.r.choice(self.dirs)
        if d and self.r.random() < .3:
            shutil.rmtree(self.root / d)
            self.files = {p: x for p, x in self.files.items() if not p.startswith(d)}
            self.about = {p: x for p, x in self.about.items() if not p.startswith(d)}
            self.free = {p: x for p, x in self.free.items() if not p.startswith(d)}
            self.dirs = [x for x in self.dirs if not x.startswith(d)]
            self.say("delete folder", d)

    # ---- indexes

    def index(self):
        have = [d for d in self.dirs if (self.root / d / "index.md").exists()]
        d = self.r.choice(have)
        return d, self.root / d / "index.md"

    def lines(self, d, text):
        """(line number, path) of the lines about files that are here."""
        at, seen = text.splitlines().index(MARK), set()
        for i, line in enumerate(text.splitlines()[at:], at):
            m = LINE.match(line)
            p = m and d + urllib.parse.unquote(m[2])
            if p in self.files and p not in seen:
                seen.add(p)
                yield i, p

    def edit_line(self):
        d, f = self.index()
        rows, ours = f.read_text().splitlines(), list(self.lines(d, f.read_text()))
        if ours:
            i, p = self.r.choice(ours)
            w = self.word()
            for q in [q for q in self.about if self.files[q] == self.files[p]]:  # its description may stand here
                self.about.pop(q)
            rows[i] = f"* [Title]({urllib.parse.quote(p[len(d):])}) - {w}"
            f.write_text("\n".join(rows) + "\n")
            self.about[p] = w
            self.edited.add((d, p)), self.say("edit line", p, w)
            if p in self.renamed or p in self.changed:  # the line was about whatever had this name at the last look
                self.about.pop(p)

    def second_line(self):
        d, f = self.index()
        ours = list(self.lines(d, f.read_text()))
        if ours:
            i, p = self.r.choice(ours)
            rows, w = f.read_text().splitlines(), self.word()
            rows.insert(i + 1, f"* [Also]({urllib.parse.quote(p[len(d):])}) - {w}")
            f.write_text("\n".join(rows) + "\n")
            self.free.setdefault(d, []).append(w), self.say("second line", p, w)

    def write_above(self):
        d, f = self.index()
        w = self.word()
        text = f.read_text()
        head = re.match(r"---\n.*?\n---\n", text, re.S)
        k = len(head[0]) if head else 0
        f.write_text(text[:k] + f"About {w}\n\n" + text[k:])
        self.free.setdefault(d, []).append(w), self.say("write above", d or "/", w)

    def write_below(self):
        d, f = self.index()
        w = self.word()
        f.write_text(f.read_text() + self.r.choice([f"\n# Mine\n\n{w}\n", f"* [Later](later{w}.txt) - soon\n"]))
        self.free.setdefault(d, []).append(w), self.say("write below", d or "/", w)

    def put_back(self):
        """Undo in an editor: an index goes back to how it was a while ago."""
        d, f = self.index()
        versions = self.old.get(d, [])
        if versions:
            text = self.r.choice(versions)
            f.write_text(text)
            self.free[d] = [w for w in self.free.get(d, []) if re.search(rf"\b(later)?{w}\b", text)]
            for p in [p for x, p in self.edited if x == d] + list(self.renamed):  # edits the tool never saw, or lines that now say something older
                self.about.pop(p, None)
            for i, p in self.lines(d, text):
                m = LINE.match(text.splitlines()[i])
                w = re.search(r"\bw\d+x\b", m[3] or "")
                self.about.pop(p, None)
                if w and p not in self.renamed | self.changed:
                    self.about[p] = w[0]
            self.say("put back", d or "/")

    # ---- the tool

    def update(self):
        with T.lock(self.root):
            f = T.Folder(self.root, writing=True)
            f.load(), f.save()
        self.say("update"), self.renamed.clear(), self.changed.clear(), self.edited.clear()
        for d in self.dirs:
            self.old.setdefault(d, []).append((self.root / d / "index.md").read_text())

    def words(self):
        return {d: (self.root / d / "index.md").read_text() for d in self.dirs if (self.root / d / "index.md").exists()}

    def problems(self):
        pages = self.words()
        for p, text in self.files.items():
            if not (self.root / p).is_file() or (self.root / p).read_text() != text:
                yield f"file changed: {p}"
        for d, words in self.free.items():
            for w in words:
                if not re.search(rf"\b(later)?{w}\b", pages.get(d, "")):
                    yield f"lost what was typed in {d or '/'}: {w}"
        for p, w in self.about.items():  # beside the file, or beside one that is or was a copy of it
            if self.files[p] in self.copied and any(re.search(rf"\) - .*\b{w}\b", x) for x in pages.values()):
                continue
            if not any(re.search(rf"\]\({re.escape(q.rpartition('/')[2])}\) - .*\b{w}\b", pages.get(q[:q.rfind("/") + 1], "")) for q in self.files if self.files[q] == self.files[p]):
                yield f"lost the description of {p}: {w}"

    def undo(self, everything):
        with contextlib.redirect_stdout(io.StringIO()):
            T.cmd_undo(argparse.Namespace(dir=str(self.root), all=everything))


OPS = ["make_folder", "make_file", "make_file", "change_file", "copy_file", "rename_file", "delete_file", "rename_folder", "delete_folder",
       "edit_line", "edit_line", "edit_line", "second_line", "write_above", "write_below", "put_back"]


def play(seed, rounds=12):
    """One random history. Returns what went wrong, with the history that led to it."""
    with tempfile.TemporaryDirectory() as tmp:
        w = World(pathlib.Path(tmp).resolve(), seed)
        w.update()
        for _ in range(rounds):
            for _ in range(w.r.randint(1, 3)):
                getattr(w, w.r.choice(OPS))()
            w.update()
            wrong = list(w.problems())
            if wrong:
                return [f"seed {seed}", *wrong, *w.log]
        w.about.clear()  # undo takes the lines with it
        w.undo(False)
        for d in list(w.free):
            w.free[d] or w.free.pop(d)
        wrong = list(w.problems())
        w.undo(True)
        w.free.clear()
        wrong += w.problems()
        here = sorted(p.relative_to(w.root).as_posix() for p in w.root.rglob("*") if p.is_file())
        if here != sorted(w.files):
            wrong.append(f"undo --all left or took files: {set(here) ^ set(w.files)}")
        return [f"seed {seed}, after undo", *wrong, *w.log] if wrong else []


class RandomEdits(Case):
    def test_forty_random_histories(self):
        for seed in range(40):
            self.assertEqual(play(seed), [])


class RandomForms(Case):
    """Papers in which labels, numbers and other words stand in any order. Private numbers have only the digits 5 to 9 and nothing else has them, so a single one that gets through is seen."""
    TAX = ["SSN", "SSN:", "SS#", "SS No.", "S.S.N.", "Social security number", "Employee's social security number", "Tax ID", "tax_id:", "Taxpayer identification number (TIN)", "PAYER'S TIN", "Recipient's identification number", "EIN:", "Employer I.D. number",
           "Partner's identifying number", "SSN of customer:", "Form W-2", "Form 1040-SR", "Schedule K-1"]
    ACCOUNT = ["Account", "account:", "Account #", "Account number", "Your account number is", "Acct", "Acct:", "Acct #", "Acct. no.", "Checking account", "bank_account", "Routing number", "ABA no.", "RTN", "A/C No."]
    ORDER = ["Invoice number", "Order no.", "Customer:", "Customer ID", "Claim number", "Policy #", "Reference", "Case no.", "Tracking -"]
    WORDS = ["Jo Birch", "Customer: Jo Birch,", "Name", "Phone", "Amount due", "……", "Checking", "Savings", "for direct deposit:", "(spouse:", "Thank you", "is", "wire", "Invoice 44", "Case no. 4412", "HO-44-B"]
    ORDINARY = ["4412", "44", "1", "2024", "12 2024", "200", "$1,200.00", "41,000.00", "1200000.00", "USD 120.00", "212-333-0144", "(212) 333-0144", "+1 212 333 0144", "2024-12-31", "12/31/2024", "20241231", "2023-2024", "10012-1234"]
    FORMS = ["###-##-####", "### ## ####", "###.##.####", "### – ## – ####", "##-#######", "## #######", "#########", "# # # # # # # # #", "# | # | # | # | # | # | # | # | #", "# # # - # # - # # # #", "###-###-###"]
    ACCOUNTS = ["######", "#########", "############", "#################", "####-####-####", "#### #### #### ####", "### ########", "#-######-#", "#### - ####"]

    def test_no_private_number_gets_through(self):
        r = random.Random(1)
        digits = lambda form: re.sub("#", lambda m: r.choice("56789"), form)
        for _ in range(12_000):
            tax, bank = r.choice([(1, 0), (0, 1), (1, 1)])
            labels = [x for has, kind in ((tax, self.TAX), (bank, self.ACCOUNT)) if has for x in r.sample(kind, r.randint(1, 3))] + ["First Bank"] * (bank and not (tax and r.random() < 0.5))
            numbers = [digits(r.choice(self.FORMS * tax + (self.ACCOUNTS + ["#########"]) * bank)) for _ in range(r.randint(1, 4))]
            others, values = r.sample(self.ORDER + self.WORDS, r.randint(0, 6)), r.sample(self.ORDINARY, r.randint(0, 4))
            parts = [labels + others, numbers + values]
            for x in parts:
                r.shuffle(x)
            how = r.randrange(4)
            if how == 0:  # anything anywhere
                parts = sum(parts, [])
                r.shuffle(parts)
                lines = [[]]
                for x in parts:
                    lines += [[]] if r.random() < 0.4 else []
                    lines[-1].append(x)
            elif how == 1:  # one stack above the other
                lines = [[x] for part in r.sample(parts, 2) for x in part]
            elif how == 2:  # a table, with empty cells
                rows = [parts[0]] + [r.sample(parts[1] + [""] * len(parts[0]), len(parts[0]) + len(parts[1])) for _ in range(r.randint(1, 3))]
                lines = [parts[1]] * (r.random() < 0.2) + rows
            else:  # one line of labels, one of numbers, in either order
                lines = r.sample(parts, 2)
            gap = r.choice([" ", "  ", ", ", ",", " | ", " / ", "; "])
            for line in lines:
                for i in range(len(line) - 1, 0, -1):
                    if line[i - 1] in self.ORDER and re.search("[5-9]", line[i]) and not re.fullmatch(r"\d{3}( – |[ .-])\d\d\1\d{4}", line[i]):
                        line.insert(i, "Jo")  # right after such a word a number may stay, except an SSN
            text = "\n".join(T.tidy(gap.join(x)).strip(" #*-") for x in lines)  # as `head` gives them
            self.assertNotRegex(T.blank(text), "[5-9]", text)

    def test_nor_when_only_the_name_or_a_later_line_tells(self):
        r = random.Random(3)
        for i in range(400):
            bank = r.random() < 0.5
            tells = r.choice(["bank account", "Citibank account", "Checking acct"] if bank else ["Jo SSN", "W-2 2024", "EIN of Jo", "1040-SR", "tax_id"])
            lines = ["".join(r.choice("56789") if c == "#" else c for c in r.choice(self.ACCOUNTS if bank else self.FORMS)) for _ in range(r.randint(1, 3))]
            lines += r.sample(["Jo Birch", "Elm Street", "Springfield 10012-1234", "Call 212-333-0144", "2024-12-31", "$1,200.00"], r.randint(0, 3))
            r.shuffle(lines)
            late = r.random() < 0.5
            self.put(f"{i} notes.txt" if late else f"{i % 5} {tells} {'abcd'[i // 5 % 4] * (i // 20 + 1)}.txt", "\n".join(lines + ["Elm Street"] * 12 * late + [tells] * late))
        self.run_tool("init")
        for p, e in json.loads(gzip.decompress((self.root / ".archiver/state.json.gz").read_bytes()))["files"].items():
            self.assertNotRegex("\n".join([*e["head"], e["shown"]]), "[5-9]", p)
        self.assertNotRegex(re.sub(r"\]\(.*", "", self.index()), "[5-9]")

    def test_the_numbers_of_other_things_stay(self):
        r = random.Random(2)
        for _ in range(4_000):
            parts = r.sample(self.ORDINARY + self.WORDS + [f"{x} {n}" for x in self.ORDER for n in ("555666777", "55-5666777")], r.randint(3, 9)) + ["Form W-2 of First Bank, account"]
            r.shuffle(parts)
            text = "\n".join(T.tidy(x).strip(" #*-") for x in r.choice([", ", "; ", " and ", "\n"]).join(parts).split("\n"))
            self.assertEqual(T.blank(text), text)
        for _ in range(4_000):  # a paper about neither
            text = " ".join(r.sample(self.ORDER + self.ORDINARY + ["555666777", "555-66-7777", "55-5666777", "Jo Birch", "Customer account"], 6))
            self.assertEqual(T.blank(text), text)


if __name__ == "__main__":
    bad = [x for x in map(play, range(*(map(int, sys.argv[1:] or ["200"])))) if x]
    for b in bad[:3]:
        print("\n   ".join(b), "\n")
    print(f"{len(bad)} went wrong")
    sys.exit(bool(bad))
