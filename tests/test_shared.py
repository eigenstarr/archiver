"""Shared drives, secrets and synced folders. Found by a third safety review. Each of these failed before it was fixed."""
import argparse
import contextlib
import gzip
import io
import os
import re
import shutil
import stat
import subprocess
import threading
import time
import unittest
import unittest.mock

from test_edges import posix, tool
from test_folders import MARK, Case

unprivileged = unittest.skipIf(os.name != "posix" or os.geteuid() == 0, "needs an ordinary Unix user")


class LockedFolders(Case):
    @unprivileged
    def test_a_folder_that_cannot_be_opened_stops_nothing(self):
        self.put("a.txt"), self.put("locked/b.txt", "lease"), self.run_tool("init"), self.run_tool("describe", "locked/b.txt", "Lease")
        d = self.root / "locked"
        d.chmod(0)
        self.addCleanup(d.chmod, 0o755)
        for cmd in (["update"], ["check"], ["find", "hello"], ["describe", "a.txt", "A"]):
            self.run_tool(*cmd)
        self.assertIn("could not be opened", self.index())
        d.chmod(0o755)
        self.run_tool("update")
        self.assertIn("Lease", self.index("locked"))
        d.chmod(0)
        self.run_tool("undo")

    def test_the_same_without_an_ordinary_user(self):
        t = tool()
        self.put("a.txt"), self.put("locked/b.txt")
        real = t.closed_off

        def refuse(p):
            if p.name == "locked":
                raise PermissionError(13, "Permission denied")
            return real(p)
        t.closed_off = refuse
        f = t.Folder(self.root)
        f.load()
        self.assertEqual(f.others, {"locked/": "could not be opened"})


class RecordsDuringAScan(Case):
    """A message tells what the records hold before it looks at the folder, and then doesn't know yet which folders are closed."""

    def modes(self, prepare=lambda records: None):
        """The permissions of the records when the look begins, and at the end."""
        self.put("a.txt"), self.put("closed/pay.txt", "Pay list"), self.root.chmod(0o755), (self.root / "closed").chmod(0o700)
        self.run_tool("init"), self.put("new.txt", "x"), self.run_tool("find", "x")
        t, seen, records = tool(), [], self.root / ".archiver/state.json.gz"
        prepare(records)
        real = t.Folder.load

        def load(f):
            self.assertIn(b'"new.txt": ["new.txt", true]', gzip.decompress(records.read_bytes()))
            seen.append(stat.S_IMODE(records.stat().st_mode))
            return real(f)
        with unittest.mock.patch.object(t.Folder, "load", load), contextlib.redirect_stdout(io.StringIO()) as out:
            t.cmd_update(argparse.Namespace(dir=str(self.root), paths=False, news=True, within=60))
        self.assertIn("new.txt", out.getvalue())
        return [*seen, stat.S_IMODE(records.stat().st_mode)]

    @posix
    def test_stay_closed_when_a_folder_is(self):
        self.assertEqual(self.modes(), [0o600, 0o600])

    @unittest.skipIf(os.name != "posix" or os.geteuid() != 0, "only root can hand a file to another group")
    def test_do_not_open_to_another_group(self):
        self.assertEqual(self.modes(lambda records: (os.chown(records, -1, 12345), records.chmod(0o640))), [0o600, 0o600])


class Secrets(Case):
    def stored(self):
        return self.index() + gzip.decompress((self.root / ".archiver/state.json.gz").read_bytes()).decode()

    def test_passwords_and_keys_are_not_copied_into_a_list(self):
        self.put("settings.yaml", "db_password: hunter2"), self.put("server.pem", "-----BEGIN PRIVATE KEY-----\nMIIhunter2")
        self.put("wifi.txt", "Guest network\nPassword = hunter2"), self.put("my-secrets.txt", "hunter2"), self.put("id_rsa", "hunter2")
        self.put("note.md", "---\ntitle: Door codes\n---\napi key: hunter2"), self.put("bad.md", "---\ntitle: T\ndescription: the password is password=hunter2\n---\n"), self.put("plan.txt", "The secretary keeps the token sheet")
        self.run_tool("init")
        self.assertNotIn("hunter2", self.stored())
        self.assertIn("* [settings.yaml, may hold a password or key](settings.yaml)", self.index())
        self.assertIn("The secretary keeps the token sheet", self.index())
        self.assertIn("* [Door codes](note.md)", self.index())

    def test_passwords_written_as_people_write_them(self):
        self.put("a.txt", "Guest network\nPassword:\nhunter2"), self.put("b.txt", "Wifi password is hunter2")
        self.run_tool("init")
        self.assertNotIn("hunter2", self.stored())

    @unittest.skipIf(os.name != "posix" or os.geteuid() != 0, "only root can hand a file to another group")
    def test_text_for_one_group_is_not_shown_to_another(self):
        self.put("share/letter.txt", "Dear Ann"), self.put("share/hr/pay.txt", "Salary Ann 90000"), self.put("share/open.txt", "For all of us")
        share = self.root / "share"
        for path, group, mode in ((share, 1001, 0o750), (share / "hr", 1002, 0o750), (share / "letter.txt", 1002, 0o640), (share / "open.txt", 1001, 0o640)):
            os.chown(path, -1, group), path.chmod(mode)
        self.root.chmod(0o755)
        self.run_tool("init", "share")
        self.assertNotIn("Dear Ann", self.index("share"))
        self.assertIn("For all of us", self.index("share"))
        self.assertEqual(stat.S_IMODE((share / ".archiver/state.json.gz").stat().st_mode) & 0o077, 0)

    @unittest.skipIf(os.name != "posix" or os.geteuid() != 0, "only root can hand a file to another group")
    def test_a_subfolder_that_belongs_to_a_smaller_group(self):
        self.put("share/pay/list.txt", "Salary Ann 90000")
        share = self.root / "share"
        for path, group, mode in ((share, 1001, 0o750), (share / "pay", 1002, 0o755), (share / "pay/list.txt", 1002, 0o640)):
            os.chown(path, -1, group), path.chmod(mode)
        self.root.chmod(0o755)
        self.run_tool("init", "share")
        self.assertNotIn("Salary", self.index("share/pay"))  # group 1001 can get in there

    @posix
    def test_a_folder_that_is_opened_to_others_later(self):
        self.root.chmod(0o755)
        if any(not p.stat().st_mode & 0o001 for p in self.root.parents):
            self.skipTest("the temporary folder is itself closed to others")
        f, d = self.put("pay/b.txt", "salary list"), self.root / "pay"
        os.utime(f, (1_700_000_000, 1_700_000_000)), f.chmod(0o600), d.chmod(0o700)
        self.run_tool("init"), self.run_tool("update")
        self.assertIn("salary list", self.index("pay"))
        d.chmod(0o755)
        self.run_tool("update")
        self.assertNotIn("salary list", self.index("pay"))

    def test_records_are_not_picked_up_by_git(self):
        if not shutil.which("git"):
            self.skipTest("needs git")
        self.put("a.txt"), self.run_tool("init")
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        subprocess.run(["git", "add", "-A"], cwd=self.root, check=True)
        names = subprocess.run(["git", "ls-files"], cwd=self.root, capture_output=True, text=True).stdout
        self.assertIn("index.md", names)
        self.assertNotIn(".archiver", names)

    @posix
    def test_the_records_are_as_closed_as_the_most_closed_folder(self):
        self.root.chmod(0o755)
        if any(not p.stat().st_mode & 0o001 for p in self.root.parents):
            self.skipTest("the temporary folder is itself closed to others")
        self.put("a.txt"), self.put("pay/b.txt", "salary list")
        (self.root / "pay").chmod(0o700)
        self.run_tool("init")
        self.assertEqual(stat.S_IMODE((self.root / ".archiver/state.json.gz").stat().st_mode) & 0o077, 0)
        self.assertIn("salary list", self.index("pay"))

    @posix
    def test_a_file_for_the_group_only(self):
        self.root.chmod(0o755)
        if any(not p.stat().st_mode & 0o001 for p in self.root.parents):
            self.skipTest("the temporary folder is itself closed to others")
        self.put("team.txt", "for the team").chmod(0o640)
        self.run_tool("init")
        self.assertIn("team.txt, private", self.index())


class OnlineOnly(Case):
    def test_find_does_not_open_them_and_says_so(self):
        t = tool()
        self.put("a.txt", "alpha"), self.put("b.txt", "beta"), self.run_tool("init"), self.run_tool("describe", "a.txt", "Lease")
        opened, real = [], t.text
        t.text = lambda path, *a: opened.append(str(path)) or real(path, *a)
        t.online = lambda st: True
        os.chdir(self.root)
        self.addCleanup(os.chdir, os.path.dirname(__file__))
        out = self.capture(lambda: t.cmd_find(type("A", (), {"words": ["gamma"], "limit": 15})))
        self.assertEqual(opened, [])
        self.assertIn("a.txt", out)
        self.assertIn("b.txt", out)

    def capture(self, run):
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()) as out:
            run()
        return out.getvalue()


class TwoComputers(Case):
    def records(self):
        return (self.root / ".archiver/state.json.gz").read_bytes()

    def test_an_index_several_versions_behind_does_not_win(self):
        self.put("a.txt", "lease"), self.run_tool("init"), self.run_tool("describe", "a.txt", "Lease", "draft")
        old, day = self.index(), (self.root / "index.md").stat().st_mtime_ns
        for note in ("in force", "ended", "ended, do not use"):
            self.run_tool("describe", "a.txt", "Lease", note)
        (self.root / "index.md").write_text(old, "utf-8")
        os.utime(self.root / "index.md", ns=(day, day))
        self.run_tool("update")
        self.assertIn("ended, do not use", self.index())

    def test_an_old_index_whose_line_endings_were_changed_on_the_way(self):  # Windows, and git on Windows, do this
        self.put("a.txt", "lease"), self.run_tool("init"), self.run_tool("describe", "a.txt", "Lease", "in force")
        f = self.root / "index.md"
        old, day = f.read_bytes(), f.stat().st_mtime_ns
        self.run_tool("describe", "a.txt", "Lease", "ended")
        f.write_bytes(old.replace(b"\n", b"\r\n")), os.utime(f, ns=(day, day))
        self.run_tool("update")
        self.assertIn("ended", self.index())

    def test_an_index_that_arrives_before_its_file(self):
        self.put("a.txt"), self.run_tool("init")
        f = self.root / "index.md"
        f.write_text(self.index() + "* [Contract](c.txt) - in force\n", "utf-8")
        self.run_tool("update"), self.run_tool("update")
        self.assertRegex(self.index(), r"(?s)# Not here yet\n\n\* \[Contract\]\(c\.txt\) - in force")
        c = self.put("c.txt", "contract")
        os.utime(c, (1_700_000_000, 1_700_000_000))  # written long before the line about it
        self.run_tool("update")
        self.assertIn("* [Contract](c.txt) - in force\n", self.index())
        self.assertNotIn("Not here yet", self.index())
        self.run_tool("describe", "c.txt", "Contract", "ended")
        self.assertEqual(self.index().count("(c.txt)"), 1)

    def test_a_line_waiting_for_its_file_can_be_removed_and_survives_undo(self):
        self.put("a.txt"), self.run_tool("init")
        f = self.root / "index.md"
        f.write_text(self.index() + "* [To come](later.txt) - Friday\n* [Attic](attic/) - old things\n", "utf-8")
        self.run_tool("update")
        f.write_text(self.index().replace("* [To come](later.txt) - Friday\n", ""), "utf-8")
        self.run_tool("update")
        self.assertNotIn("later.txt", self.index())
        self.put("attic/x.txt"), self.run_tool("update")
        self.assertRegex(self.index(), r"\* \[attic\]\(attic/\) - Attic; old things")
        f.write_text(self.index() + "* [To come](later.txt) - Friday\n", "utf-8")
        self.assertIn("index.md", self.run_tool("undo"))
        self.assertIn("* [To come](later.txt) - Friday", self.index())

    def test_a_typed_line_survives_a_run_that_could_not_write(self):
        t = tool()
        self.put("a.txt"), self.run_tool("init")
        f = self.root / "index.md"
        f.write_text(self.index() + "* [To come](later.txt) - Friday\n", "utf-8")
        real = t.write

        def locked(path, data, *a):
            if path.name == "index.md":
                raise PermissionError(13, "Permission denied")
            real(path, data, *a)
        t.write = locked
        d = t.Folder(self.root)
        d.load(), d.save()
        self.run_tool("update")
        self.assertIn("* [To come](later.txt) - Friday", self.index())


class EditsByHand(Case):
    def test_putting_back_an_earlier_wording(self):
        self.put("a.txt", "lease"), self.run_tool("init")
        self.run_tool("describe", "a.txt", "Lease", "in force"), self.run_tool("describe", "a.txt", "Lease", "ended")
        f = self.root / "index.md"
        f.write_text(self.index().replace("ended", "in force"), "utf-8")
        out = self.run_tool("update")
        self.assertIn("* [Lease](a.txt) - in force", self.index())
        self.assertIn("earlier version", out)

    def test_a_waiting_line_survives_renaming_the_folder(self):
        self.put("s/a.txt"), self.run_tool("init")
        f = self.root / "s/index.md"
        f.write_text(self.index("s") + "* [To come](later.txt) - Friday\n", "utf-8")
        self.run_tool("update")
        (self.root / "s").rename(self.root / "t")
        self.run_tool("update"), self.run_tool("update")
        self.assertIn("* [To come](later.txt) - Friday", self.index("t"))

    def test_a_second_line_about_a_listed_file_is_kept_beside_the_first(self):
        self.put("c.txt"), self.run_tool("init"), self.run_tool("describe", "c.txt", "Contract", "in force")
        f = self.root / "index.md"
        f.write_text(self.index() + "* [Day rate](c.txt) - see page 3\n", "utf-8")
        self.run_tool("update"), self.run_tool("update")
        for line in ("* [Contract](c.txt) - in force", "* [Day rate](c.txt) - see page 3"):
            self.assertEqual(self.index().count(line), 1)

    def test_a_file_put_aside_for_a_new_one_with_the_same_name(self):
        c = self.put("c.txt", "old contract")
        self.run_tool("init"), self.run_tool("describe", "c.txt", "Contract", "signed in May")
        c.rename(self.root / "c_old.txt"), self.put("c.txt", "new contract")
        self.run_tool("update")
        self.assertIn("* [Contract](c_old.txt) - signed in May\n", self.index())
        self.assertIn("* [Contract](c.txt) - signed in May (changed since described)\n", self.index())

    def test_deleting_the_copy_that_had_the_description(self):
        self.put("c.txt", "contract"), self.put("c (1).txt", "contract"), self.run_tool("init")
        self.run_tool("describe", "c (1).txt", "Contract", "signed in May")
        (self.root / "c (1).txt").unlink()
        self.run_tool("update")
        self.assertIn("* [Contract](c.txt) - signed in May\n", self.index())

    def test_identical_files_in_a_renamed_folder_keep_their_own_descriptions(self):
        self.put("s/a.txt", "same"), self.put("s/b.txt", "same"), self.run_tool("init")
        self.run_tool("describe", "s/a.txt", "A", "for Ann"), self.run_tool("describe", "s/b.txt", "B", "for Bo")
        (self.root / "s").rename(self.root / "t")
        self.run_tool("update")
        self.assertRegex(self.index("t"), r"\(a.txt\) - for Ann.*\n.*\(b.txt\) - for Bo")

    def test_a_second_line_typed_above_the_first(self):
        self.put("c.txt"), self.run_tool("init"), self.run_tool("describe", "c.txt", "Contract", "in force")
        f = self.root / "index.md"
        f.write_text(self.index().replace("* [Contract]", "* [Day rate](c.txt) - see page 3\n* [Contract]"), "utf-8")
        self.put("c.txt", "a longer contract")
        self.run_tool("update"), self.run_tool("update")
        self.assertRegex(self.index(), r"(?s)\[Day rate\]\(c.txt\) - see page 3\n.*# Files\n\n\* \[Contract\]\(c.txt\) - in force \(changed")

    def test_a_line_edited_while_its_file_was_deleted(self):
        c = self.put("c.txt")
        self.put("old/x.txt"), self.put("App.app/y.txt")
        self.run_tool("init"), self.run_tool("describe", "c.txt", "Contract", "in force")
        c.unlink(), shutil.rmtree(self.root / "old"), shutil.rmtree(self.root / "App.app")
        f = self.root / "index.md"
        f.write_text(self.index().replace("in force", "Bo has the paper copy"), "utf-8")
        self.run_tool("update"), self.run_tool("update")
        self.assertRegex(self.index(), r"(?s)# Not here yet\n\n\* \[Contract\]\(c.txt\) - Bo has the paper copy\n$")

    def test_a_correction_that_makes_two_folders_alike(self):
        for d in "st":
            self.put(f"{d}/c.txt", f"contract {d}")
        self.run_tool("init"), self.run_tool("describe", "s/c.txt", "Contract", "in force"), self.run_tool("describe", "t/c.txt", "Contract", "ended")
        (self.root / "t/index.md").write_text(self.index("t").replace("ended", "in force"), "utf-8")
        self.run_tool("update")
        self.assertIn("in force", self.index("t"))

    def test_a_line_about_a_file_that_used_to_be_here(self):
        c = self.put("c.txt")
        self.run_tool("init"), self.run_tool("describe", "c.txt", "Contract", "in force")
        c.unlink()
        self.run_tool("update")
        self.assertNotIn("c.txt", self.index())
        f = self.root / "index.md"
        f.write_text(self.index() + "# Files\n\n* [Contract](c.txt) - Bo has the paper copy\n", "utf-8")
        self.run_tool("update"), self.run_tool("update")
        self.assertIn("Bo has the paper copy", self.index())


class Drives(Case):
    def test_one_that_refuses_permission_changes(self):
        t = tool()
        self.put("a.txt")

        def refuse(*a, **k):
            raise PermissionError(1, "Operation not permitted")
        real, t.pathlib.Path.chmod = t.pathlib.Path.chmod, refuse
        try:
            t.write(self.root / "index.md", b"x")
        finally:
            t.pathlib.Path.chmod = real
        self.assertEqual((self.root / "index.md").read_bytes(), b"x")


class BusyFiles(Case):
    """Windows won't replace or delete a file while another program has it open."""

    def busy(self, t, times):
        left = {"replace": times, "unlink": times}

        def wrap(name, real):
            def do(*a, **k):
                if left[name]:
                    left[name] -= 1
                    raise PermissionError(13, "The process cannot access the file because it is being used by another process")
                return real(*a, **k)
            return do
        t.WINDOWS = True
        for where, name in ((t.os, "replace"), (t.pathlib.Path, "unlink")):
            real = getattr(where, name)
            self.addCleanup(setattr, where, name, real)
            setattr(where, name, wrap(name, real))

    def test_a_file_that_is_open_for_a_moment(self):
        t = tool()
        (self.root / t.HOME).mkdir()
        self.busy(t, 3)
        with t.lock(self.root):
            t.write(self.root / "index.md", b"new")
        self.assertEqual((self.root / "index.md").read_bytes(), b"new")
        self.assertEqual(sorted(p.name for p in self.root.rglob("*") if p.is_file()), ["index.md"])

    def refused(self, t, times):
        """The records can't be read this many times, and Windows may then not even tell that they are there."""
        real, left, is_file = t.pathlib.Path.read_bytes, [times], t.pathlib.Path.is_file

        def read_bytes(path):
            if path.name == "state.json.gz" and left[0]:
                left[0] -= 1
                raise PermissionError(13, "Permission denied")
            return real(path)
        for name, do in (("read_bytes", read_bytes), ("is_file", lambda path: is_file(path) and not (path.name == "state.json.gz" and left[0]))):
            patch = unittest.mock.patch.object(t.pathlib.Path, name, do)
            patch.start(), self.addCleanup(patch.stop)
        t.WINDOWS, t.PAUSES = True, (0.001,) * 5
        return left

    def test_records_that_another_run_is_just_replacing_are_waited_for(self):
        self.put("a.txt"), self.run_tool("init"), self.run_tool("describe", "a.txt", "My words")
        t = tool()
        left = self.refused(t, 4)
        f = t.Folder(self.root)
        self.assertEqual((left, f.fresh, f.state["files"]["a.txt"]["title"]), ([0], False, "My words"))

    def test_records_that_nobody_can_read_are_not_taken_for_missing_ones(self):
        self.put("a.txt"), self.run_tool("init")
        t = tool()
        self.refused(t, 99)
        for writing in (False, True):
            with self.assertRaisesRegex(SystemExit, "Can't read the records in .*: Permission denied"):
                t.Folder(self.root, writing=writing)
        self.assertEqual(sorted(os.listdir(self.root / ".archiver")), [".gitignore", "state.json.gz"])

    def test_nothing_runs_on_after_the_lock_is_gone(self):
        t = tool()
        (self.root / t.HOME).mkdir()
        before, real = threading.active_count(), t.os.utime
        self.addCleanup(setattr, t.os, "utime", real)
        t.os.utime = lambda f: time.sleep(0.5)  # a slow drive, just when we finish
        with t.lock(self.root):
            time.sleep(1.2)
        self.assertEqual(threading.active_count(), before)

    def test_a_lock_that_stays_open_does_not_spoil_the_run(self):
        t = tool()
        (self.root / t.HOME).mkdir()
        t.PAUSES = (0.001,) * 3
        self.busy(t, 99)
        with t.lock(self.root):
            pass  # the next run takes the lock over after ten seconds


class UndoLeavesNothingUnsaid(Case):
    @unprivileged
    def test_folders_that_became_read_only_or_closed(self):
        self.put("a.txt"), self.put("s/b.txt"), self.put("t/c.txt"), self.run_tool("init")
        for d, mode in (("s", 0o555), ("t", 0)):
            (self.root / d).chmod(mode)
            self.addCleanup((self.root / d).chmod, 0o755)
        out = self.run_tool("undo")
        self.assertRegex(out, "Left in place.*s/index.md")
        self.assertRegex(out, "Left in place.*t/")
        self.assertFalse((self.root / "index.md").exists())
        for d in "st":
            (self.root / d).chmod(0o755)
        self.run_tool("undo")
        self.assertEqual(sorted(self.snapshot()), ["a.txt", "s/b.txt", "t/c.txt"])

    def test_a_folder_renamed_to_a_package(self):
        self.put("x/a.txt"), self.put("x/deep/b.txt"), self.run_tool("init")
        (self.root / "x").rename(self.root / "x.bundle")
        self.run_tool("update"), self.run_tool("undo")
        self.assertEqual([p for p in self.snapshot() if p.endswith("index.md")], [])

    def test_a_deleted_mark_is_still_mentioned_after_an_update(self):
        self.put("s/a.txt"), self.run_tool("init")
        f = self.root / "s/index.md"
        f.write_text(self.index("s").replace(MARK, ""), "utf-8")
        self.run_tool("update"), self.run_tool("update")
        self.assertIn("s/index.md", self.run_tool("undo"))

    def test_a_section_whose_end_was_deleted(self):
        f = self.put("AGENTS.md", "# Mine\n")
        self.run_tool("init")
        f.write_text(re.sub("<!-- archiver:end -->\n", "", f.read_text("utf-8")), "utf-8")
        before = f.read_bytes()
        self.run_tool("init")
        self.assertEqual(f.read_bytes(), before)
        self.assertRegex(self.run_tool("undo"), "Left in place.*AGENTS.md")


if __name__ == "__main__":
    unittest.main()
