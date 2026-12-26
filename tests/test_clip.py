"""The README's clip has to say what the runs really did."""
import pathlib
import sys
import unittest

from test_folders import Case

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "docs" / "images"))
import make_clip


def row(version, question, tokens, right=True, answer="250 EUR", rep=0):
    return dict(version=version, id=question, rep=rep, context=tokens + 100, output=0, right=right, answer=answer, tools={"Bash": 1})


class Label(Case):
    def test_each_kind_of_step(self):
        for step, verb, what, used in (
            ('Bash: python3 "/plugins/my archiver/scripts/folders.py" find acme rate', "asked the map for", ["acme rate"], True),
            ("Bash: folders find acme rate 2>/dev/null | head -20", "asked the map for", ["acme rate"], True),
            ('Bash: folders find acme && folders read "Clients/a b.pdf"', "asked the map, opened", ["a b.pdf"], True),
            ('Bash: python3 /x/folders.py read "Clients/R&D (old).pdf" b.txt', "opened", ["R&D (old).pdf", "b.txt"], False),
            ('Bash: F="python3 /x/folders.py"; $F read "a b.pdf"; ${F} find acme; cat Clients/index.md', "asked the map, opened", ["a b.pdf", "index.md"], True),
            ("Read: /tmp/run-1/Company/Clients/index.md", "opened", ["index.md"], True),
            ("Read: /tmp/run-1/Company/Scans/scan 7.png", "opened", ["scan 7.png"], False),
            ("Bash: ls -la; find . -type f | head -300", "listed", ["the folder"], False),
            ('Bash: grep -ril -A 3 "acme" . 2>/dev/null | head -50', "searched for", ["acme"], False),
            ("Bash: find . -name '*.eml' -exec grep -il acme {} +", "searched for", ["acme"], False),
            ("Bash: cd /tmp/run-1/Company && pdftotext 'a (1).pdf' /tmp/o.txt; cat /tmp/o.txt", "opened", ["a (1).pdf"], False),
            ('Bash: for f in Clients/*.docx; do pandoc "$f" -t plain; done', "opened", ["*.docx"], False),
            ("Bash: python3 - <<'EOF'\nfor f in ['x/a.docx', 'b.docx']: show(f)\nEOF", "opened", ["a.docx", "b.docx"], False),
            ("Bash: # don't miss any\ncat a.txt b.txt a.txt", "opened", ["a.txt", "b.txt"], False),
            ("Bash: find . -type f -not -path '*/.git/*' | head -200", "listed", ["the folder"], False),
            (r"""Bash: f=$(find . -iname 'RK*'); unzip -p "$f" word/document.xml | sed -e 's/<[^>]*>//g' | head""", "listed", ["RK*"], False),
            ("Bash: cd /tmp/run-1/Company; mkdir -p /tmp/t; cat > /tmp/t/x.py <<'E'\nimport os\nif s in ('.docx', '.xlsx'): show('p%d-1.png' % n)\nE", "ran", ["a small program"], False),
            ("Bash: grep -ril acme . ; python3 -I - <<'E'\nimport os\nE", "searched for", ["acme"], False),
            ('Bash: i=0; for f in "Scans/scan 1.pdf" Scans/b.pdf; do pdftoppm -r 40 -png "$f" /tmp/p$i; done', "opened", ["scan 1.pdf", "b.pdf"], False),
            ("Bash: cd /tmp/t; montage -label %t *.png -tile 5x -geometry +6+6 /tmp/sheet.png", "ran", ["a longer command"], False),
            ("Bash: sed -n '1,40p' notes.txt", "opened", ["notes.txt"], False),
            ("Bash: python3 -I -c \"import zipfile; zipfile.ZipFile('Rowe agreement.docx')\"", "opened", ["Rowe agreement.docx"], False),
            (r"Bash: grep -rn 'october\|rowe' .", "searched for", ["october|rowe"], False),
            ("Grep: (?i)kitchen", "searched for", ["kitchen"], False),
            ("Bash: cat a.txt 'b which was cut sh", "opened", ["a.txt"], False),
            ("Bash: date -d tomorrow", "ran", ["date -d tomorrow"], False),
            ("Grep: acme|rate", "searched for", ["acme|rate"], False),
            ("Skill: archiver:find-file", "loaded the skill", ["find-file"], False),
        ):
            with self.subTest(step):
                self.assertEqual(make_clip.label(step), (verb, what, used))

    def test_rows_without_steps_are_only_numbered(self):
        sheets = make_clip.side({**row("messy", "a", 9), "tools": {"Bash": 2, "Read": 1}}, "Messy", 100)["sheets"]
        self.assertEqual([(s["verb"], s["what"]) for s in sheets], [("step 1", ""), ("step 2", ""), ("step 3", "")])


class Chosen(Case):
    def pick(self, *rows):
        pair, _, _ = make_clip.choose(rows, "messy", "refreshed", 100)
        return pair

    def test_the_median_question_and_not_the_best(self):
        rows = [row("messy", q, 1000) for q in "abc"] + [row("refreshed", "a", 100), row("refreshed", "b", 600), row("refreshed", "c", 900)]
        self.assertEqual(self.pick(*rows)[0]["id"], "b")

    def test_a_tie_goes_to_the_smaller_saving(self):
        rows = [row("messy", q, 1000) for q in "ab"] + [row("refreshed", "a", 200), row("refreshed", "b", 600)]
        self.assertEqual(self.pick(*rows)[0]["id"], "b")

    def test_the_middle_run_and_with_two_the_less_flattering(self):
        rows = [row("messy", "a", t, rep=t) for t in (900, 5000, 1000)] + [row("refreshed", "a", t, rep=t) for t in (300, 100)]
        self.assertEqual([r["rep"] for r in self.pick(*rows)], [1000, 300])

    def test_wrong_and_missing_answers_are_passed_over(self):
        rows = [row("messy", q, 1000) for q in "abc"] + [row("refreshed", "a", 100, right=False), row("refreshed", "b", 500, right=False), row("refreshed", "c", 900)]
        self.assertEqual(self.pick(*rows)[0]["id"], "c")
        rows = [row(v, "a", t, answer="NOT FOUND") for v, t in (("messy", 1000), ("refreshed", 500))] + [row("messy", "b", 1000), row("refreshed", "b", 900)]
        self.assertEqual(self.pick(*rows)[0]["id"], "b")


if __name__ == "__main__":
    unittest.main()
