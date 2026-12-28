"""What `folders` promises. Run: python3 -m unittest discover tests"""
import hashlib
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest
import urllib.parse
import zipfile

TOOL = pathlib.Path(__file__).parent.parent / "scripts" / "folders.py"
MARK = "<!-- archiver: this list keeps itself up to date. Edited lines are kept. -->"


class Case(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def put(self, path, text="hello"):
        f = self.root / path
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(text.encode("utf-8"))  # the same bytes on every system
        return f

    def run_tool(self, *args, stdin="", ok=True, cwd=None, **env):
        r = subprocess.run([sys.executable, str(TOOL), *args], cwd=cwd or self.root, input=stdin, capture_output=True, text=True, encoding="utf-8", env={**os.environ, **env})
        if ok:
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout + r.stderr

    def index(self, folder=""):
        return (self.root / folder / "index.md").read_text("utf-8")

    def snapshot(self):
        return {str(p.relative_to(self.root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in self.root.rglob("*") if p.is_file()}


class PeoplesFiles(Case):
    def test_no_command_changes_moves_or_removes_a_file(self):
        self.put("a/one.txt"), self.put("two words.md", "# Hi"), self.put("a/b/three.csv", "x,y\n1,2")
        before = self.snapshot()
        self.run_tool("init"), self.run_tool("describe", "a/one.txt", "One"), self.run_tool("update")
        after = self.snapshot()
        self.assertEqual(before, {k: after[k] for k in before})

    def test_undo_leaves_the_folder_as_it_was(self):
        self.put("a/one.txt"), self.put("AGENTS.md", "# Mine\n\nKeep this.\n")
        before = self.snapshot()
        self.run_tool("init"), self.run_tool("undo")
        self.assertEqual(before, self.snapshot())

    def test_an_index_someone_else_wrote_is_left_alone(self):
        self.put("site/index.md", "# My website\n"), self.put("site/page.txt")
        out = self.run_tool("init")
        self.assertEqual(self.index("site"), "# My website\n")
        self.assertIn("site/index.md", out)
        self.run_tool("undo")
        self.assertEqual(self.index("site"), "# My website\n")

    def test_an_existing_agents_file_is_added_to(self):
        self.put("AGENTS.md", "# Mine\n\nKeep this.\n")
        self.run_tool("init")
        text = (self.root / "AGENTS.md").read_text("utf-8")
        self.assertTrue(text.startswith("# Mine\n\nKeep this.\n"))
        self.assertIn("## Finding and filing", text)

    def test_check_writes_nothing(self):
        self.put("one.txt"), self.run_tool("init"), self.put("new.txt")
        before = self.snapshot()
        self.assertIn("new.txt", self.run_tool("check"))
        self.assertEqual(before, self.snapshot())


class Indexes(Case):
    def test_every_folder_gets_one_and_every_file_is_in_it(self):
        paths = ["one.txt", "a/two words (1).txt", "a/b/thr&ee's.txt", "a/ünï.txt"]
        for p in paths:
            self.put(p, p)
        self.run_tool("init")
        for p in paths:
            folder, _, name = p.rpartition("/")
            urls = [urllib.parse.unquote(u) for u in re.findall(r"\]\((\S+?)\)", self.index(folder))]
            self.assertIn(name, urls)

    def test_a_file_is_listed_by_its_first_lines_without_any_help(self):
        self.put("scan0042.txt", "INVOICE 17\nBill to: Acme\n")
        self.run_tool("init")
        self.assertIn("[INVOICE 17; Bill to: Acme](scan0042.txt)", self.index())

    def test_word_files_are_readable(self):
        with zipfile.ZipFile(self.root / "x.docx", "w") as z:
            z.writestr("word/document.xml", "<w:p><w:t>LEASE</w:t></w:p><w:p><w:t>Unit 4</w:t></w:p>")
        self.run_tool("init")
        self.assertIn("[LEASE; Unit 4](x.docx)", self.index())

    def test_a_broken_file_does_not_stop_the_run(self):
        self.put("bad.docx", "not a zip"), self.put("bad.pdf", "not a pdf"), self.put("good.txt", "fine")
        self.run_tool("init")
        self.assertIn("(bad.docx)", self.index())
        self.assertIn("[fine](good.txt)", self.index())

    def test_unfinished_files_are_left_out_until_they_are_done(self):
        self.put("old.txt"), self.run_tool("init")
        for name in ("a.pdf.crdownload", "b.part", "c.partial", "D.PART", "~$letter.docx", "s/~$x.xlsx", "part.txt", "s/partial"):
            self.put(name, f"zebra {name}")
        update, find = self.run_tool("update"), self.run_tool("find", "zebra")
        for text in (update, find, self.index() + self.index("s")):
            self.assertNotRegex(text, r"(?i)crdownload|\.part\b|\.partial|~|%7E")
            self.assertIn("part.txt", text)
            self.assertIn("partial", text)
        (self.root / "a.pdf.crdownload").rename(self.root / "a.pdf")
        self.assertIn("  a.pdf (new)\n", self.run_tool("update"))
        self.assertIn("(a.pdf)", self.index())

    def test_exact_copies_are_named_as_copies(self):
        self.put("a/one.txt", "same"), self.put("b/copy.txt", "same")
        self.run_tool("init")
        self.assertIn("same file as /a/one.txt", self.index("b"))

    def test_empty_files_are_not_copies_of_each_other(self):
        self.put("a.txt", ""), self.put("b.txt", "")
        self.run_tool("init")
        self.assertNotIn("same file", self.index())

    def test_files_with_a_header_use_it(self):
        self.put("n.md", '---\ntype: Note\ntitle: "Acme: renewal"\ndescription: What they asked for.\n---\nBody')
        self.run_tool("init")
        self.assertIn("* [Acme: renewal](n.md) - What they asked for.", self.index())

    def test_hidden_files_are_ignored(self):
        self.put(".env", "SECRET=1"), self.put(".git/config", "x"), self.put("a.txt")
        self.run_tool("init")
        self.assertNotIn("SECRET=1", self.index() + self.run_tool("find", "SECRET"))

    def test_follows_open_knowledge_format(self):
        self.put("a/one.txt"), self.put("two.txt", "tricky [brackets](x) - and\ttabs")
        self.run_tool("init")
        self.assertTrue(self.index().startswith('---\nokf_version: "0.3"\n---\n'))
        self.assertFalse(self.index("a").startswith("---"))
        for d in ("", "a"):
            body = re.sub(r"^---\n.*?\n---\n", "", self.index(d), flags=re.S)
            for line in filter(None, body.replace(MARK, "").splitlines()):
                self.assertRegex(line, r"^(# .+|\* \[[^\[\]]+\]\([^\s()]+\)( - .+)?)$")


class Descriptions(Case):
    def test_a_changed_file_is_flagged_until_described_again(self):
        self.put("c.txt", "v1"), self.run_tool("init")
        self.run_tool("describe", "c.txt", "Contract", "in force")
        self.assertIn("* [Contract](c.txt) - in force\n", self.index())
        self.put("c.txt", "v2 longer"), self.run_tool("update")
        self.assertIn("in force (changed since described)", self.index())
        self.run_tool("update")
        self.assertIn("in force (changed since described)", self.index())
        self.run_tool("describe", "c.txt", "Contract", "ended")
        self.assertIn("* [Contract](c.txt) - ended\n", self.index())

    def test_a_moved_file_keeps_its_description(self):
        self.put("c.txt", "text"), self.put("b/x.txt", "other"), self.run_tool("init")
        self.run_tool("describe", "c.txt", "Contract", "in force")
        (self.root / "c.txt").rename(self.root / "b/renamed.txt")
        self.assertIn("c.txt -> b/renamed.txt", self.run_tool("update"))
        self.assertIn("* [Contract](renamed.txt) - in force", self.index("b"))

    def test_edits_made_by_hand_survive(self):
        self.put("c.txt", "text"), self.run_tool("init")
        f = self.root / "index.md"
        f.write_text(self.index().replace("* [text](c.txt)", "* [My words](c.txt) - ask Bo first"), "utf-8")
        self.put("d.txt", "more"), self.run_tool("update")
        self.assertIn("* [My words](c.txt) - ask Bo first", self.index())
        self.assertIn("(d.txt)", self.index())

    def test_a_hand_edit_to_a_file_that_also_changed_is_kept(self):
        self.put("c.txt", "text"), self.run_tool("init")
        f = self.root / "index.md"
        f.write_text(self.index().replace("* [text](c.txt)", "* [My words](c.txt)"), "utf-8")
        self.put("c.txt", "text two"), self.run_tool("update")
        self.assertIn("My words", self.index())

    def test_sections_written_by_hand_survive(self):
        self.put("c.txt", "text"), self.run_tool("init")
        f = self.root / "index.md"
        f.write_text(self.index().replace("# Files", "# Subjects\n\n* [Contract](c.txt) - see here\n\n# Files"), "utf-8")
        for i in range(3):
            self.put(f"n{i}.txt", str(i)), self.run_tool("update")
        self.assertEqual(self.index().count("# Subjects\n\n* [Contract](c.txt) - see here\n"), 1)
        self.assertEqual(self.index().count("# Files"), 1)

    def test_many_at_once(self):
        self.put("a.txt", "1"), self.put("b.txt", "2"), self.run_tool("init")
        out = self.run_tool("describe", stdin="a.txt | First | old\nb.txt | Second\nnope.txt | X\n", ok=False)
        self.assertIn("Described 2 of 3", out)
        self.assertIn("No such file: nope.txt", out)
        self.assertIn("* [First](a.txt) - old\n* [Second](b.txt)\n", self.index())

    def test_review_dates_are_reported_once_passed(self):
        self.put("c.txt"), self.run_tool("init")
        self.run_tool("describe", "c.txt", "Contract", "in force (check after 2027-01-31)")
        self.assertNotIn("Review date", self.run_tool("check", FOLDERS_TODAY="2027-01-31"))
        self.assertIn("Review date passed", self.run_tool("check", FOLDERS_TODAY="2027-02-01"))

    def test_works_from_inside_a_subfolder(self):
        self.put("a/one.txt"), self.run_tool("init")
        self.run_tool("describe", "one.txt", "One", cwd=self.root / "a")
        self.assertIn("* [One](one.txt)", self.index("a"))


class Reports(Case):
    def test_one_line_when_nothing_changed(self):
        self.put("one.txt"), self.run_tool("init")
        self.assertEqual(self.run_tool("update").strip(), "Up to date: 1 file in 1 folder.")

    def test_new_files_show_what_they_are(self):
        self.put("one.txt"), self.run_tool("init")
        self.put("scan9.txt", "AMENDMENT 2\nAcme")
        self.assertIn("scan9.txt: AMENDMENT 2; Acme", self.run_tool("update"))

    def test_removed_files_leave_the_index(self):
        self.put("one.txt", "1"), self.put("two.txt", "2"), self.run_tool("init")
        (self.root / "two.txt").unlink()
        self.assertIn("Gone:\n  two.txt", self.run_tool("update"))
        self.assertNotIn("two.txt", self.index())

    def test_versions_of_one_document_are_pointed_out(self):
        self.put("lease draft.txt", "LEASE\nUnit 4\ndraft"), self.put("b/lease final.txt", "LEASE\nUnit 4\nsigned")
        self.assertIn("b/lease final.txt | lease draft.txt", self.run_tool("init"))


class Find(Case):
    def docx(self, path, *lines):
        f = self.root / path
        f.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(f, "w") as z:
            z.writestr("word/document.xml", "".join(f"<w:p><w:t>{x}</w:t></w:p>" for x in lines))

    def test_shows_the_index_line_of_files_about_a_subject(self):
        self.put("Clients/a.txt", "one"), self.put("b.txt", "two"), self.run_tool("init")
        self.run_tool("describe", "Clients/a.txt", "Signed contract, Acme", "in force")
        out = self.run_tool("find", "acme")
        self.assertIn("Clients/a.txt | Signed contract, Acme | in force", out)
        self.assertNotIn("b.txt", out)

    def test_searches_inside_word_files_and_shows_the_passage(self):
        self.docx("x/scan9.docx", "Letter", "Dear Sam", "The Acme day rate rises in May.")
        self.run_tool("init")
        out = self.run_tool("find", "acme")
        self.assertIn("x/scan9.docx", out)
        self.assertIn("The Acme day rate rises in May.", out)

    def test_files_that_match_more_of_the_words_come_first(self):
        self.put("a.txt", "Acme lunch"), self.put("z.txt", "Acme notice period"), self.run_tool("init")
        out = self.run_tool("find", "acme", "notice")
        self.assertLess(out.index("z.txt"), out.index("a.txt"))

    def test_rare_words_count_for_more(self):
        for i in range(9):
            self.put(f"n{i}.txt", f"rate {i}")
        self.put("z.txt", "Acme"), self.run_tool("init")
        self.assertTrue(self.run_tool("find", "rate", "acme").startswith("z.txt"))

    def test_matches_word_beginnings_and_plurals_only(self):
        self.put("a.txt", "corporate"), self.put("b.txt", "one invoice"), self.run_tool("init")
        self.assertIn("Nothing found", self.run_tool("find", "rate"))
        self.assertIn("b.txt", self.run_tool("find", "Invoices"))

    def test_shows_subjects_written_in_the_top_index(self):
        self.put("a.txt", "x"), self.run_tool("init")
        f = self.root / "index.md"
        f.write_text(self.index().replace("# Files", "# Subjects\n\n* Acme: [contract](a.txt)\n\n# Files"), "utf-8")
        self.assertIn("Acme: [contract](a.txt)", self.run_tool("find", "acme"))

    def test_the_passage_shows_what_the_line_does_not(self):
        self.put("a.txt", "AGREEMENT\nActing for Acme\n" + "\nPadding line.\n" * 9 + "\nThe rate is 540.\n"), self.run_tool("init")
        self.assertIn("    The rate is 540.", self.run_tool("find", "acme", "rate"))

    def test_lists_a_copy_only_once(self):
        self.put("a.txt", "Acme"), self.put("b/a (1).txt", "Acme"), self.run_tool("init")
        self.assertEqual(self.run_tool("find", "acme").count(".txt"), 1)

    def test_says_which_files_it_could_not_read(self):
        self.put("letter.txt", "Hello"), (self.root / "photo.png").write_bytes(b"\x89PNG0")
        self.run_tool("init")
        out = self.run_tool("find", "acme")
        self.assertIn("Nothing found", out)
        self.assertIn("photo.png", out)

    def test_sees_files_added_since_the_last_update(self):
        self.put("a.txt", "x"), self.run_tool("init"), self.put("new.txt", "Acme letter")
        self.assertIn("new.txt", self.run_tool("find", "acme"))

    def test_lists_them_too_and_they_stay_news(self):
        self.put("a.txt", "x"), self.run_tool("init"), self.put("s/new.txt", "Acme letter")
        self.run_tool("find", "x")
        self.assertIn("* [Acme letter](new.txt)", self.index("s"))
        self.assertIn("New:\n  s/new.txt", self.run_tool("update"))


class Read(Case):
    docx = Find.docx

    def test_prints_the_text_of_several_files(self):
        self.docx("x/a.docx", "LEASE", "Unit 4"), self.put("b.txt", "one\n\n\n\n  two   words\n"), self.run_tool("init")
        out = self.run_tool("read", "x/a.docx", "b.txt")
        self.assertIn("=== x/a.docx\nLEASE\nUnit 4\n", out)
        self.assertIn("=== b.txt\none\ntwo words\n", out)

    def test_says_when_a_file_is_cut_short_or_has_no_text(self):
        self.put("long.txt", "word " * 9000), (self.root / "photo.png").write_bytes(b"\x89PNG0"), self.run_tool("init")
        out = self.run_tool("read", "long.txt", "photo.png", "nope.txt", ok=False)
        self.assertIn("cut", out)
        self.assertLess(len(out), 21000)
        self.assertIn("=== photo.png\nNo readable text. Look at it as an image", out)
        self.assertIn("No such file: nope.txt", out)

    def test_works_from_inside_a_subfolder_and_by_path_from_the_top(self):
        self.put("s/a.txt", "hello"), self.run_tool("init")
        for path in ("a.txt", "s/a.txt", "/s/a.txt"):
            self.assertIn("hello", self.run_tool("read", path, cwd=self.root / "s"))


class Records(Case):
    def test_a_text_search_of_the_folder_does_not_hit_our_records(self):
        self.put("a.txt", "Acme\nsecond"), self.run_tool("init")
        hits = [p for p in (self.root / ".archiver").rglob("*") if p.is_file() and b"Acme" in p.read_bytes()]
        self.assertEqual(hits, [])


class NewFolders(Case):
    def test_makes_the_folder_with_its_index_and_purpose(self):
        self.put("one.txt"), self.run_tool("init")
        self.run_tool("new", "Clients/Acme", "Everything for Acme")
        self.assertTrue((self.root / "Clients/Acme/index.md").is_file())
        self.assertIn("* [Acme](Acme/) - Everything for Acme", self.index("Clients"))

    def test_refuses_a_near_twin(self):
        self.put("Clients/x.txt"), self.run_tool("init")
        self.assertIn("Already there: Clients/", self.run_tool("new", "clients", "x", ok=False))

    def test_refuses_to_leave_the_setup(self):
        self.put("one.txt"), self.run_tool("init")
        self.assertIn("outside", self.run_tool("new", "../elsewhere", "x", ok=False))


if __name__ == "__main__":
    unittest.main()
