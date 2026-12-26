"""The tables of the results have to add up, and must not flatter us. Every row here is made up."""
import contextlib
import io
import json
import pathlib
import sys
import unittest

from test_folders import Case

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "benchmark"))
import report


def row(version, question, tokens, rep=0, right=True, cost=.01, folder="company", model="larger", **more):
    return dict(version=version, id=question, rep=rep, folder=folder, model=model, idle=100, context=tokens + 60, output=40, cost=cost, right=right, answer="42", tools={}) | more


def two(version, a, b, **more):
    return [row(version, "a", a, **more), row(version, "b", b, **more)]


class Counting(Case):
    def test_mean_change_and_cheaper(self):
        rows = two("messy", 1000, 3000, cost=.1) + two("refreshed", 1200, 800, cost=.05)
        n = report.numbers(rows, "company", "larger", "refreshed")
        self.assertEqual((n["tokens"], n["median"], n["change"], n["cheaper"], n["cost"], n["costchange"]), ("1,000", "1,000", "-50%", "1 of 2", "$0.050", "-50%"))
        self.assertNotIn("change", report.numbers(rows, "company", "larger", "messy"))

    def test_worse_than_messy_is_said_with_a_plus(self):
        self.assertEqual(report.numbers(two("messy", 100, 100) + two("listed", 150, 110), "company", "larger", "listed")["change"], "+30%")

    def test_each_question_counts_once_however_often_it_ran(self):
        rows = [row("messy", "a", 100, rep=n) for n in range(3)] + [row("messy", "b", 500)]
        self.assertEqual(report.numbers(rows, "company", "larger", "messy")["tokens"], "300")

    def test_only_questions_that_both_answered_are_compared(self):
        rows = two("messy", 1000, 9000) + [row("refreshed", "a", 900), row("refreshed", "b", 1, error="time out")]
        n = report.numbers(rows, "company", "larger", "refreshed")
        self.assertEqual((n["change"], n["cheaper"], n["right"]), ("-10%", "1 of 1", "1/1"))
        self.assertEqual(report.gaps(rows), ["NOT COMPLETE: company, larger, refreshed: 1 of 2 sessions, 1 failed"])

    def test_models_and_folders_are_never_mixed(self):
        rows = two("messy", 100, 100) + two("messy", 900, 900, model="smaller") + two("messy", 500, 500, folder="household")
        self.assertEqual([report.numbers(rows, f, m, "messy")["tokens"] for f, m in (("company", "larger"), ("company", "smaller"), ("household", "larger"))], ["100", "900", "500"])

    def test_payback(self):
        build = dict(folder="company", model="larger", idle=100, map=dict(cost=.3), refresh=dict(cost=.2))
        rows = two("messy", 9, 9, cost=.10) + two("refreshed", 9, 9, cost=.06) + two("mapped", 9, 9, cost=.06) + two("messy", 9, 9, cost=.05, model="smaller") + two("refreshed", 9, 9, cost=.06, model="smaller")
        self.assertEqual(report.payback_table(rows, [build]).splitlines()[2:],
                         ["| Company folder | Map, then leave it for seven weeks | 8 questions | not measured |", "| Company folder | Map, and refresh once | 13 questions | never |"])


class Range(Case):
    def test_the_same_saving_everywhere_has_no_range(self):
        self.assertEqual(report.both_ends(report.spread([[(100, 60), (1000, 600)]], 500)), "-40% to -40%")

    def test_it_holds_the_change_and_repeats_itself(self):
        ps = [(1000, 100), (1000, 900), (1000, 1100), (1000, 500), (1000, 300)]
        low, high = report.spread([ps], 2000)
        self.assertTrue(low < report.change(ps) < high)
        self.assertEqual((low, high), report.spread([ps], 2000))

    def test_two_folders_count_the_same_whatever_their_size(self):
        rows = two("messy", 100, 100) + two("refreshed", 50, 50) + two("messy", 9000, 9000, folder="household") + two("refreshed", 9000, 9000, folder="household")
        got = {f: x["tokens"][0] for _, f, x in report.comparisons(rows, "larger")}
        self.assertEqual(got, {"company": "-50%", "household": "0%", "both": "-25%"})

    def test_right_answers_have_a_range_too(self):
        rows = [row(v, q, 9, right=ok) for v, oks in (("messy", (1, 0, 1, 1)), ("refreshed", (1, 1, 1, 1))) for q, ok in zip("abcd", oks)]
        self.assertEqual(report.comparisons(rows, "larger")[0][2]["right"], ("+25", "0 to +75"))


class Said(Case):
    def test_wrong_answers_by_question_and_version(self):
        rows = [row("messy", "a", 9, rep=n, right=n == 0, answer="7 | 8") for n in range(3)] + [row("messy", "b", 9), row("refreshed", "a", 9)]
        table = report.wrong_table(rows, "company", "larger").splitlines()
        self.assertEqual(table[2:], ["| a | 2 of 3 |  |"])
        self.assertEqual(report.wrong_list(rows, "company", "larger"), '- a, Messy folder: "7 | 8", 2 times')
        self.assertEqual(report.wrong_table(two("messy", 1, 1), "company", "larger"), "No wrong answers in 2 sessions.")

    def test_xerj_carries_its_conditions_beside_its_name(self):
        rows = two("messy", 9, 9) + two("xerj", 9, 9, ranking="words only", told=True)
        self.assertIn("| xerj (by words only, agents told that it's there) |", report.main_table(rows, "company", "larger"))
        self.assertIn("| xerj |", report.main_table(two("xerj", 9, 9, ranking="words and meaning", told=False), "company", "larger"))

    def test_fill_leaves_what_it_does_not_know(self):
        self.assertEqual(report.fill("{{a: a note}} {{b}} {{b: too}}", {"a": "1"}), ("1 {{b}} {{b: too}}", ["b"]))


class Kept(Case):
    def run_report(self, *args):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()):
            report.main([str(a) for a in args])
        return out.getvalue()

    def test_add_then_report_and_fill(self):
        raw, to, page = self.root / "raw.jsonl", self.root / "kept", self.root / "page.md"
        rows = [{k: v for k, v in r.items() if k not in ("folder", "idle")} | dict(model="brand-7", text="long") for r in two("messy", 1000, 1000) + two("refreshed", 500, 500)]
        add = "add", to, raw, "--folder", "company", "--model", "larger", "--idle", 100
        raw.write_text("".join(json.dumps(r) + "\n" for r in rows), "utf-8")
        build = self.root / "build.json"
        build.write_text(json.dumps({k: dict(context=900, output=100, cost=.2, seconds=60, damaged=[], text="long", steps=[]) for k in ("map", "refresh")}), "utf-8")
        self.run_report(*add, "--build", build)
        # A failed try later on is kept, but changes nothing else, and adding twice doesn't double anything
        raw.write_text(json.dumps(dict(version="messy", id="a", rep=0, error="time out")) + "\n", "utf-8")
        self.run_report(*add), self.run_report(*add)
        self.assertIn("Tries that ended in an error: Company folder, larger model, Messy folder: 1.", self.run_report(to))
        kept = (to / "company-larger.jsonl").read_text("utf-8")
        self.assertEqual(len(kept.splitlines()), 4)
        self.assertNotIn("brand-7", kept)
        # Rows that know their own idle session need no --idle, and a try that failed before is told
        raw.write_text(json.dumps(rows[0] | dict(id="c", idle=77, failed=["overloaded"])) + "\n", "utf-8")
        self.run_report("add", self.root / "other", raw, "--folder", "company", "--model", "larger")
        said = self.run_report(self.root / "other")
        self.assertIn("Tries that ended in an error: Company folder, larger model, Messy folder: 1.", said)
        self.assertIn("| Messy folder | 1/1 | 1,023 |", said)
        raw.write_text(json.dumps(rows[0]) + "\n", "utf-8")
        with self.assertRaises(SystemExit):
            self.run_report("add", self.root / "third", raw, "--folder", "company", "--model", "larger")
        # A person decides otherwise. It goes for every version that gave the same answer, and is said
        self.assertNotIn("messy", self.run_report(to, "--judge"))
        (to / "overruled.json").write_text(json.dumps([dict(folder="company", id="a", answer="42", right=False, why="an old figure")]), "utf-8")
        raw.write_text("".join(json.dumps(r) + "\n" for r in rows), "utf-8")
        self.run_report(*add)
        said = self.run_report(to)
        self.assertEqual(said.count("1 of 2 right, where the script had counted 2."), 2)
        self.assertIn('a: "42" Now wrong: an old figure', said)
        template = self.root / "template.md"
        template.write_text("{{company.larger.refreshed.change}} {{WHO}}\n{{company.larger.table}}\n{{build}} {{later}}", "utf-8")
        texts = self.root / "texts.json"
        texts.write_text('{"WHO": "somebody"}', "utf-8")
        said = self.run_report(to, "--fill", template, page, "--texts", texts)
        self.assertIn("Still to fill in: later", said)
        self.assertTrue(page.read_text("utf-8").startswith("-50% somebody\n|  | Right |"))
        self.assertIn("| Company folder | Map it with an agent | 900 | $0.20 | 1.0 minutes | none |", page.read_text("utf-8"))


if __name__ == "__main__":
    unittest.main()
