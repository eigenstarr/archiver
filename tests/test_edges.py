"""Edges found by a second safety review. Each of these failed before it was fixed."""
import contextlib
import gzip
import importlib.machinery
import importlib.util
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import time
import types
import unittest
import unittest.mock

from test_folders import MARK, TOOL, Case

sys.dont_write_bytecode = True
posix = unittest.skipUnless(os.name == "posix", "about Unix permissions, links and pipes")


def tool():
    """The script as a module, for the few things that can't be set up from outside."""
    loader = importlib.machinery.SourceFileLoader("folders_tool", str(TOOL))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader("folders_tool", loader))
    loader.exec_module(module)
    return module


class Packages(Case):
    def test_disk_images_and_media_projects_are_never_written_into(self):
        names = ["Disk.sparsebundle", "Cut.fcpbundle", "Song.logicx", "Book.scriv", "Mail.mbox", "Win.pvm", "Do.workflow", "Tune.band"]
        for n in names:
            self.put(f"{n}/inside/data.txt")
        self.put("Odd.thing/Contents/Info.plist"), self.put("a.txt")
        self.run_tool("init")
        self.assertEqual([p for p in self.snapshot() if p.endswith("index.md")], ["index.md"])
        for n in [*names, "Odd.thing"]:
            self.assertIn(n, self.index())


class Descriptions(Case):
    def test_a_failed_write_is_reported_and_does_not_bring_back_an_old_line(self):
        t = tool()
        self.put("s/a.txt"), self.run_tool("init"), self.run_tool("describe", "s/a.txt", "V1")
        real = t.write

        def locked(path, data, *a):
            if path.name == "index.md":
                raise PermissionError(13, "Permission denied")
            real(path, data, *a)
        t.write = locked
        for title in ("V2", "V3"):
            f = t.Folder(self.root)
            f.load()
            e = f.state["files"]["s/a.txt"]
            e.update(title=title, note="", at=e["hash"], by="agent")
            f.save()
            self.assertTrue(any("could not write" in n for n in f.notes))
        self.run_tool("update")
        self.assertIn("* [V3](a.txt)", self.index("s"))

    def test_links_and_packages_can_be_described(self):
        self.put("My.app/x"), self.put("a.txt")
        self.run_tool("init")
        self.run_tool("describe", "My.app", "The booking app")
        self.assertRegex(self.index(), r"\* \[My\.app\]\(My\.app/\) - The booking app")
        self.run_tool("update")
        self.assertIn("The booking app", self.index())
        f = self.root / "index.md"
        f.write_text(self.index().replace("The booking app", "Ask Bo before using"), "utf-8")
        self.run_tool("update")
        self.assertIn("Ask Bo before using", self.index())

    def test_a_link_of_your_own_typed_into_our_list_is_kept(self):
        self.put("a.txt"), self.put("gone.txt", "bye"), self.run_tool("init")
        mine = ["* [Supplier portal](https://portal.example/) - ask Bo for the login", "* [Plan](../elsewhere/plan.txt)", "* [To come](later.txt) - Friday"]
        f = self.root / "index.md"
        f.write_text(self.index() + "\n".join(mine) + "\n", "utf-8")
        (self.root / "gone.txt").unlink()
        for _ in range(3):
            self.run_tool("update")
        for line in mine:
            self.assertEqual(self.index().count(line), 1)
        self.assertNotIn("gone.txt", self.index())

    def test_an_edit_survives_renaming_the_folder_before_the_next_run(self):
        self.put("s/a.txt"), self.put("s/b.txt", "other"), self.run_tool("init"), self.run_tool("describe", "s/b.txt", "B")
        f = self.root / "s/index.md"
        f.write_text(re.sub(r"\* \[.*?\]\(a\.txt\)", "* [My words](a.txt) - by hand", self.index("s")), "utf-8")
        (self.root / "s").rename(self.root / "t")
        self.run_tool("update")
        self.assertIn("* [My words](a.txt) - by hand", self.index("t"))
        self.assertIn("* [B](b.txt)", self.index("t"))

    def test_a_changed_folder_title_is_kept(self):
        self.put("s/a.txt"), self.run_tool("init")
        f = self.root / "index.md"
        f.write_text(self.index().replace("* [s](s/)", "* [Suppliers](s/)"), "utf-8")
        self.run_tool("update")
        self.assertIn("Suppliers", self.index())

    @unittest.skipIf(os.name == "nt", "Windows has no such names")
    def test_a_folder_named_with_a_space_does_not_pile_up(self):
        self.put(" /a.txt"), self.run_tool("init"), self.run_tool("update")
        once = self.index()
        self.run_tool("update")
        self.assertEqual(self.index(), once)
        self.assertEqual(once.count("(%20/)"), 1)

    def test_lost_records_do_not_hide_that_a_file_changed(self):
        a = self.put("a.txt", "lease")
        self.run_tool("init"), self.run_tool("describe", "a.txt", "Lease", "in force")
        shutil.rmtree(self.root / ".archiver")
        a.write_text("lease ended", "utf-8")
        later = time.time() + 60
        os.utime(a, (later, later))
        self.run_tool("init")
        self.assertIn("in force (changed since described)", self.index())

    def test_lost_records_keep_descriptions_of_files_that_are_away(self):
        a = self.put("a.txt", "lease")
        self.put("b.txt")
        self.run_tool("init"), self.run_tool("describe", "a.txt", "Lease", "in force")
        shutil.rmtree(self.root / ".archiver")
        a.unlink()
        self.run_tool("init")
        self.assertRegex(self.index(), r"(?s)# Not here yet.*Lease")
        self.put("a.txt", "lease"), self.run_tool("update")
        self.assertIn("Lease", self.index())
        self.assertNotIn("Not here yet", self.index())


class AgentsFile(Case):
    @posix
    def test_keeps_its_permissions(self):
        f = self.put("AGENTS.md", "mine\n")
        f.chmod(0o600)
        self.run_tool("init")
        self.assertEqual(stat.S_IMODE(f.stat().st_mode), 0o600)
        self.run_tool("undo")
        self.assertEqual(stat.S_IMODE(f.stat().st_mode), 0o600)

    def test_undo_works_after_an_editor_changed_the_line_endings(self):
        for change in (lambda b: b.replace(b"\n", b"\r\n"), lambda b: b.rstrip(b"\n")):
            with self.subTest():
                f = self.put("AGENTS.md", "# Mine\n")
                self.run_tool("init")
                f.write_bytes(change(f.read_bytes()))
                self.run_tool("update"), self.run_tool("init")
                self.assertEqual(f.read_bytes().count(b"archiver:start"), 1)
                self.run_tool("undo")
                self.assertEqual(f.read_bytes().replace(b"\r\n", b"\n"), b"# Mine\n")

    def test_undo_in_two_steps_restores_the_exact_bytes(self):
        f = self.put("AGENTS.md", "# Mine\n\nKeep.\n")
        before = f.read_bytes()
        self.run_tool("init")
        f.write_bytes(f.read_bytes().replace(b"Off limits: nothing yet.", b"Off limits: Payroll."))
        self.run_tool("undo"), self.run_tool("undo", "--all")
        self.assertEqual(f.read_bytes(), before)


class Undo(Case):
    def test_names_an_index_it_could_not_recognise(self):
        self.put("s/a.txt"), self.run_tool("init")
        f = self.root / "s/index.md"
        f.write_text(self.index("s").replace(MARK, ""), "utf-8")
        self.assertIn("s/index.md", self.run_tool("undo"))

    def test_cleans_up_in_folders_that_became_something_else(self):
        self.put("s/a.txt"), self.run_tool("init")
        self.put("s/pyvenv.cfg"), self.run_tool("update"), self.run_tool("update")
        self.run_tool("undo")
        self.assertFalse((self.root / "s/index.md").exists())

    def test_removes_what_a_killed_run_left_behind(self):
        self.put("s/a.txt"), self.run_tool("init"), self.put("s/.index.md.123.tmp", "half")
        self.run_tool("undo")
        self.assertEqual(sorted(self.snapshot()), [os.path.join("s", "a.txt")])

    def test_says_so_when_there_is_nothing_to_undo(self):
        self.put("a.txt")
        self.assertIn("Nothing", self.run_tool("undo"))
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), ["a.txt"])

    def test_does_not_undo_everything_from_a_subfolder(self):
        self.put("s/a.txt"), self.run_tool("init")
        self.run_tool("undo", cwd=self.root / "s", ok=False)
        self.assertTrue((self.root / "index.md").exists())


class NewFolders(Case):
    def new(self, path):
        return self.run_tool("new", path, "for testing", ok=False)

    @posix
    def test_never_leaves_the_setup_through_a_link(self):
        top = self.root / "top"
        (self.root / "outside").mkdir(), top.mkdir()
        os.symlink("../outside", top / "link")
        self.run_tool("init", cwd=top)
        self.run_tool("new", "link/x", "p", cwd=top, ok=False)
        self.assertEqual(list((self.root / "outside").iterdir()), [])

    def test_refuses_a_near_twin_anywhere_in_the_path(self):
        self.put("Clients/Acme/a.txt"), self.run_tool("init")
        self.assertIn("Clients", self.new("clients/Bob"))
        self.assertEqual(sorted(p.name for p in self.root.iterdir() if p.is_dir() and p.name[0] != "."), ["Clients"])

    def test_refuses_places_that_are_not_indexed(self):
        self.put("a.txt"), self.put("My.app/x"), self.run_tool("init")
        for p in ("node_modules/y", ".hid/x", "My.app/y", "New.app"):
            self.assertNotIn("Made", self.new(p))
            self.assertFalse((self.root / p).exists())


class Find(Case):
    def test_symbols_and_languages_without_spaces(self):
        self.put("a.txt", "Total: £500 for item #42"), self.put("b.txt", "本契約書は有効です"), self.put("c.txt", "Straße und Büro")
        self.run_tool("init")
        for word, file in (("£500", "a.txt"), ("#42", "a.txt"), ("契約", "b.txt"), ("büro", "c.txt")):
            self.assertIn(file, self.run_tool("find", word), word)
        self.assertIn("Nothing found", self.run_tool("find", "üro"))

    def test_any_file_that_is_plain_text(self):
        self.put("run.log", "2026 backup failed"), self.put("set.yaml", "owner: maud"), (self.root / "x.bin").write_bytes(b"\0\1backup")
        self.run_tool("init")
        self.assertIn("run.log", self.run_tool("find", "backup"))
        self.assertIn("set.yaml", self.run_tool("find", "maud"))
        self.assertIn("owner: maud", self.run_tool("read", "set.yaml"))
        self.assertIn("x.bin", self.run_tool("find", "zebra"))

    def test_far_into_a_large_file(self):
        self.put("big.txt", "filler line\n" * 250_000 + "the needle is here\n"), self.run_tool("init")
        self.assertIn("big.txt", self.run_tool("find", "needle"))
        self.assertIn("of 3,000,0", self.run_tool("read", "big.txt"))

    def test_says_when_a_file_was_searched_only_in_part(self):
        t = tool()
        self.put("big.txt", "x " * 3000)
        self.assertTrue(t.look(self.root / "big.txt", 1000)[2])
        self.assertFalse(t.look(self.root / "big.txt", 100_000)[2])

    def test_an_awkward_page_does_not_hang(self):
        self.put("page.html", "<style " * 40_000 + "<" * 40_000)
        start = time.time()
        self.run_tool("init"), self.run_tool("find", "zebra")
        self.assertLess(time.time() - start, 15)

    @posix
    def test_a_pipe_does_not_hang_read(self):
        self.put("a.txt"), self.run_tool("init"), os.mkfifo(self.root / "pipe.txt")
        r = subprocess.run([sys.executable, str(TOOL), "read", "pipe.txt"], cwd=self.root, capture_output=True, timeout=20)
        self.assertNotIn(b"Traceback", r.stderr)

    @posix
    def test_paths_typed_through_a_link_to_the_folder(self):
        self.put("top/s/a.txt", "words here"), self.run_tool("init", "top")
        os.symlink(self.root / "top", self.root / "alias")
        self.assertIn("words here", self.run_tool("read", str(self.root / "alias/s/a.txt"), cwd=self.root / "top"))


class Private(Case):
    @posix
    def test_a_file_only_its_owner_can_read_is_listed_by_name_only(self):
        self.root.chmod(0o755)
        if any(not p.stat().st_mode & 0o055 for p in self.root.parents):
            self.skipTest("the temporary folder is itself closed to others")
        pin = self.put("pin.txt", "secret maroon")
        self.put("open.txt", "hello all")
        self.run_tool("init")
        self.assertIn("maroon", self.index())
        pin.chmod(0o600)
        self.run_tool("update")
        self.assertIn("* [pin.txt, private](pin.txt)", self.index())
        self.assertIn("hello all", self.index())
        self.assertNotIn(b"maroon", gzip.decompress((self.root / ".archiver/state.json.gz").read_bytes()))


    @posix
    def test_a_copy_does_not_name_a_file_in_a_closed_folder(self):
        self.root.chmod(0o755)
        if any(not p.stat().st_mode & 0o055 for p in self.root.parents):
            self.skipTest("the temporary folder is itself closed to others")
        self.put("HR/Dismissal Jo.txt", "Reference"), self.put("open/ref.txt", "Reference"), self.put("open/two.txt", "Reference")
        (self.root / "HR").chmod(0o700)
        self.run_tool("init")
        self.assertNotIn("Dismissal", self.index("open"))
        (self.root / "HR").chmod(0o755), self.run_tool("update")
        self.assertIn("same file as /HR/Dismissal Jo.txt", self.index("open"))


    def test_more_shapes_of_secrets(self):
        t = tool()
        for x in ("WLAN-Schlüssel: 1234-5678", "wifi key bluebadger7", "Authorization: Bearer eyJhbGciOi.abc", "postgres://admin:hunter2@db.example.com/x", "ghp_16C7e42F292c6912E7710c838347Ae178B4a", "Recovery codes\n1234-5678"):
            self.assertEqual(t.secret(x), "may hold a password or key", x)
        for x in ("Bearer of this letter", "see https://example.com:8080/a@b", "risk-management-plan-for-2026", "Recovery after surgery", "Backup of the photos", "WiFi in the office"):
            self.assertIsNone(t.secret(x), x)


class Hidden(Case):
    def test_what_the_system_hides_is_skipped(self):
        self.put("a.txt"), self.put("AppData/b.txt"), self.put("desktop.ini"), self.put("s/~$c.docx")
        t, real, marked = tool(), os.lstat, {"AppData", "desktop.ini", "~$c.docx"}
        if os.name == "nt":
            for p in ("AppData", "desktop.ini", "s/~$c.docx"):
                subprocess.run(["attrib", "+h", str(self.root / p)], check=True)
            looks = contextlib.nullcontext()
        else:
            looks = unittest.mock.patch.object(t.os, "lstat", lambda p, **k: types.SimpleNamespace(st_mode=real(p).st_mode, st_flags=0x8000) if os.path.basename(p) in marked else real(p, **k))
        with looks:
            f = t.Folder(self.root)
            f.scan()
        self.assertEqual((sorted(f.files), f.dirs, f.others), (["a.txt"], ["", "s/"], {}))


class OldPython(Case):
    def test_says_which_one_it_needs(self):
        t = tool()
        with unittest.mock.patch.object(t.sys, "version_info", (3, 10, 1)), self.assertRaisesRegex(SystemExit, "3.11 or later"):
            t.main()


class CloudFiles(Case):
    def test_a_link_to_a_google_document_is_listed_by_its_name(self):
        self.put("Budget.gdoc", '{"":"WARNING! DO NOT EDIT THIS FILE!","doc_id":"1a","email":"jo@example.com"}'), self.run_tool("init")
        self.assertIn("* [Budget.gdoc, not read](Budget.gdoc)", self.index())
        self.assertIn("Only a link", self.run_tool("read", "Budget.gdoc"))

    def test_moving_a_file_online_and_back_is_not_a_change(self):
        t = tool()
        self.put("a.md", "---\ntitle: T\n---\nlease"), self.put("b.txt", "b")
        self.run_tool("init"), self.run_tool("describe", "a.md", "Lease", "in force")
        here, opened = t.online, []
        real = t.text
        t.text = lambda path, *a: opened.append(str(path)) or real(path, *a)
        for away in (True, False):
            t.online = (lambda st: True) if away else here
            os.chmod(self.root / "a.md", 0o640 if away else 0o644)  # touches the file's status, not its content
            opened.clear()
            f = t.Folder(self.root)
            changed = f.load()[1]
            f.save()
            self.assertEqual(changed, [])
            self.assertIn("* [Lease](a.md) - in force\n", self.index())
            if away:
                self.assertEqual(opened, [])


class Lock(Case):
    def test_stays_fresh_during_a_long_run_and_is_not_taken_from_someone_else(self):
        t = tool()
        f = self.root / ".archiver/lock"
        with t.lock(self.root):
            first = f.stat().st_mtime_ns
            time.sleep(2.5)
            self.assertGreater(f.stat().st_mtime_ns, first)
            f.write_text("someone else")
        self.assertTrue(f.exists())

    def test_one_left_by_a_killed_run_is_replaced_within_the_hooks_time_limit(self):
        self.put("a.txt"), self.run_tool("init"), self.put(".archiver/lock", "1")
        start = time.time()
        self.run_tool("update")
        self.assertLess(time.time() - start, 18)


class DamagedRecords(Case):
    def test_the_wrong_kind_of_value_is_rebuilt_too(self):
        self.put("a.txt"), self.run_tool("init"), self.run_tool("describe", "a.txt", "Lease")
        f = self.root / ".archiver/state.json.gz"
        for bad in ({"files": []}, {"files": {"a.txt": 3}}, [], {"indexes": None}):
            f.write_bytes(gzip.compress(json.dumps(bad).encode()))
            self.run_tool("update")
            self.assertIn("* [Lease](a.txt)", self.index())

    def test_check_and_find_leave_them_where_they_are(self):
        self.put("a.txt"), self.run_tool("init")
        (self.root / ".archiver/state.json.gz").write_bytes(b"junk")
        before = self.snapshot()
        self.run_tool("check"), self.run_tool("find", "hello")
        self.assertEqual(self.snapshot(), before)


class Speed(Case):
    def test_moving_a_big_folder_stays_quick(self):
        for i in range(4000):
            self.put(f"a/{i % 40}/{i}.txt", str(i))
        start = time.time()
        self.run_tool("init")
        first = time.time() - start
        (self.root / "a").rename(self.root / "b")
        start = time.time()
        self.run_tool("update")
        self.assertLess(time.time() - start, 4 * first + 2)  # compared, because computers differ


if __name__ == "__main__":
    unittest.main()
