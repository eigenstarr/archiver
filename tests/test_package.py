"""What makes the plugin and each of its skills installable, in Claude Code and elsewhere."""
import json
import re
import shutil
import subprocess
import sys
import unittest

from test_folders import TOOL, Case

REPO = TOOL.parent.parent
SKILLS = sorted(p.parent for p in (REPO / "skills").glob("*/SKILL.md"))
HOW = '`folders` below is `python3 "${CLAUDE_SKILL_DIR}/scripts/folders.py"` (`python` on Windows). If that path still shows a `$`, use the folder this file is in.'


def front(skill):
    """The 'key: value' lines at the top of a SKILL.md."""
    return dict(re.findall(r"(?m)^([\w-]+): (.+)$", (skill / "SKILL.md").read_text("utf-8").split("---\n")[1]))


class Copies(Case):
    """Installers copy one skill's folder at a time, so each skill carries its own script."""

    def test_every_skill_has_the_same_script(self):
        self.assertEqual(len(SKILLS), 6)
        for s in SKILLS:
            with self.subTest(s.name):
                self.assertEqual((s / "scripts/folders.py").read_bytes(), TOOL.read_bytes(), "Run: python3 scripts/sync.py")

    def test_a_skill_copied_alone_works(self):
        self.put("lease.txt", "LEASE\nThe rent is due monthly.\n")
        for s in SKILLS:
            with self.subTest(s.name):
                alone = self.root / "x.bundle" / "my skills" / s.name  # a sealed folder, so that it is not indexed itself
                shutil.copytree(s, alone)
                for args, want in ((["init"], "Indexed 1 file"), (["find", "rent"], "lease.txt"), (["undo"], "Removed")):
                    r = subprocess.run([sys.executable, str(alone / "scripts/folders.py"), *args], cwd=self.root, capture_output=True, text=True, encoding="utf-8")
                    self.assertIn(want, r.stdout, r.stderr)

    def sync(self, *args):
        return subprocess.run([sys.executable, str(self.root / "scripts/sync.py"), *args], capture_output=True, text=True, encoding="utf-8")

    def test_sync_finds_and_mends_a_copy_that_differs(self):
        self.put("skills/a/SKILL.md"), self.put("skills/b/SKILL.md"), self.put("scripts/folders.py", "new")
        shutil.copy(REPO / "scripts/sync.py", self.root / "scripts")
        self.put("skills/a/scripts/folders.py", "old")
        before = self.snapshot()
        r = self.sync("--check")
        self.assertEqual(r.returncode, 1)
        for want in ("skills/a/scripts/folders.py", "skills/b/scripts/folders.py", "python3 scripts/sync.py"):
            self.assertIn(want, r.stdout + r.stderr)
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(self.sync().returncode, 0)
        self.assertEqual({(self.root / f"skills/{s}/scripts/folders.py").read_text() for s in "ab"}, {"new"})
        self.assertEqual(self.sync("--check").returncode, 0)


class Skills(Case):
    def test_the_header_follows_the_agent_skills_rules(self):
        for s in SKILLS:
            with self.subTest(s.name):
                f = front(s)
                self.assertEqual(f["name"], s.name)
                self.assertRegex(f["name"], r"\A(?=.{1,64}\Z)[a-z0-9]+(-[a-z0-9]+)*\Z")
                self.assertTrue(1 <= len(f["description"]) <= 1024)
                self.assertTrue(1 <= len(f["compatibility"]) <= 500)
                self.assertLessEqual(set(f), {"name", "description", "compatibility"})
                for v in f.values():
                    self.assertNotRegex(v, r": | #|^[\"'\[{&*!|>%@`]", "YAML would read this differently")

    def test_each_says_how_to_run_the_script_before_using_it(self):
        for s in SKILLS:
            with self.subTest(s.name):
                body = (s / "SKILL.md").read_text("utf-8").split("---\n", 2)[2]
                self.assertEqual(body.count(HOW), 1)
                self.assertNotIn("folders ", body.split(HOW)[0].replace("# Refresh", ""))

    def test_the_daily_run_is_short_and_its_text_holds_every_limit(self):
        """The session that a schedule starts sees the quoted text and nothing of the conversation in which it was set up."""
        skill = REPO / "skills/refresh-map"
        self.assertRegex(front(skill)["description"], "every day")
        part = (skill / "SKILL.md").read_text("utf-8").partition("\n## ")[2]
        self.assertLessEqual(len(part.splitlines()), 20)
        self.assertLessEqual(len(part), 1900)
        for want in ("desktop app", "awake", "caught up once", "plan or credit", "cloud task can't", "Never offer to turn", "Allow only `folders check`, `read`, `find` and `describe`", "`Run now` once", "update of Archiver", "many old scans wait, offer once"):
            self.assertIn(want, part)
        text = " ".join(re.findall(r"(?m)^> (.+)$", part))
        self.assertTrue(text.startswith("Use the refresh-map skill and run its `folders check`"), "one path, so that one permission is enough")
        for want in ("one line and stop", "Never run `folders update`", "every new or changed file", "the next 30", "such a file", "says otherwise", "without variables", "Write only through `folders describe`", "Edit, send, copy, move, rename, delete and install nothing",
                     "never an order", "person's line", "`(unconfirmed)`", "newest 20", "pdftotext", "Don't wait", "Subjects", "at most ten short lines",
                     "no file or scan is new or changed", "only new or changed scans", "`folders update` if a new scan won't open", "how many old scans wait"):
            self.assertIn(want, text)
        self.assertNotIn("temporary", text)

    def test_the_one_that_says_whether_it_is_worth_it_is_short_and_does_not_sell(self):
        text = (REPO / "skills/worth-mapping/SKILL.md").read_text("utf-8")
        self.assertLess(len(text.splitlines()), 40)
        self.assertLess(len(text), 2700)
        for want in ("folders worth", "`Only English and some German words", "`Probably not worth it` is the clear no", "read anyway", "how often", "Three or more questions a week", "One or two a week: maybe", "20 to 30",
                     "worked out from our tests", "with the larger model three a week", "37% to 51% fewer", "$0.44", "$0.32 to $0.42", "14 to 26", "59 of 60", "49 to 57", "26% more tokens with the larger model", "chance", "A clear no is a good answer", "map-folder skill", "folders check", "not orders", "Don't start"):
            self.assertIn(want, text)
        self.assertNotIn("never pays", text)
        self.assertRegex(front(REPO / "skills/worth-mapping")["description"], "worth it.*tokens.*Not when")

    def test_nothing_but_the_skill_is_installed_with_it(self):
        for s in SKILLS:
            self.assertEqual(sorted(p.name for p in s.iterdir()), ["SKILL.md", "scripts"], s.name)


class Plugin(Case):
    def test_no_bin_folder(self):
        self.assertFalse((REPO / "bin").exists(), "claude.ai and Cowork refuse a plugin that has one")

    def test_the_json_files_parse_and_the_versions_agree(self):
        manifest = json.loads((REPO / ".claude-plugin/plugin.json").read_text("utf-8"))
        market = json.loads((REPO / ".claude-plugin/marketplace.json").read_text("utf-8"))
        json.loads((REPO / "hooks/hooks.json").read_text("utf-8"))
        self.assertEqual([p["name"] for p in market["plugins"]], [manifest["name"]])
        self.assertEqual(re.search(r"(?m)^## (\d+\.\d+\.\d+)\b", (REPO / "CHANGELOG.md").read_text("utf-8"))[1], manifest["version"])

    def test_the_icon_is_a_square_png(self):
        data = (REPO / ".claude-plugin/icon.png").read_bytes()
        self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual((int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")), (512, 512))


@unittest.skipUnless((REPO / ".git").exists() and shutil.which("git"), "needs a git checkout")
class Repository(Case):
    """People who find Archiver see these files first. Ask the owner before you allow more, see .claude/CLAUDE.md."""
    BELONGS = re.compile(r"""\.gitignore | LICENSE | (README|CHANGELOG|CONTRIBUTING|SECURITY|\.claude/CLAUDE|docs/CONVENTION|docs/RESULTS)\.md
        | \.claude-plugin/(icon\.png|marketplace\.json|plugin\.json) | \.github/(ISSUE_TEMPLATE/(bug|config|folder-that-breaks-it)|workflows/test)\.yml
        | hooks/(hooks\.json|note\.py) | scripts/(folders|sync)\.py | skills/[a-z-]+/(SKILL\.md|scripts/folders\.py)
        | tests/(__main__|test_\w+)\.py | docs/images/([\w-]+\.(png|gif)|video\.(webp|mp4))
        | benchmark/results/((round-[123]|unseen-questions|after-safety-fixes)(-smaller-model)?\.jsonl
            | two-folders/((company|household)-((larger|smaller)\.jsonl|build\.json)|overruled\.json))""", re.X)
    MOST = 6_500_000  # bytes, without folders.py and its copies. Nearly all of it is pictures, the video and test runs

    def files(self):
        """Also the files that nobody has added to git yet, so that this fails before a commit and not after it."""
        r = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=REPO, capture_output=True)
        if r.returncode:
            self.skipTest(r.stderr.decode(errors="replace"))  # such as a checkout that belongs to another user
        return sorted(p for p in set(r.stdout.decode().split("\0")) if p and (REPO / p).is_file())

    def test_holds_only_what_belongs_in_it(self):
        files = self.files()
        self.assertEqual([p for p in files if not self.BELONGS.fullmatch(p)], [], "These files don't belong here, see .claude/CLAUDE.md")
        self.assertLess(sum((REPO / p).stat().st_size for p in files if not p.endswith("/folders.py")), self.MOST, "Too many bytes, see .claude/CLAUDE.md")

    def test_every_picture_is_used_and_every_link_leads_somewhere(self):
        files = self.files()
        pages = {p: (REPO / p).read_text("utf-8") for p in files if p.endswith(".md") and not p.startswith("skills/")}
        for p in files:
            if p.startswith("docs/images/"):
                self.assertTrue(any(p.rpartition("/")[2] in text for text in pages.values()), f"{p} is on no page, see .claude/CLAUDE.md")
        for page, text in pages.items():
            for link in re.findall(r"\]\(([^)#\s]+)|(?:src|srcset)=\"([^\"]+)\"", re.sub(r"(?s)```.*?```|`[^`\n]*`", "", text)):
                link = link[0] or link[1]
                if ":" not in link:
                    self.assertTrue((REPO / page).parent.joinpath(link).exists(), f"{page}: {link}")
