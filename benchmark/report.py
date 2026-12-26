#!/usr/bin/env python3
"""Turn benchmark runs into the tables of docs/RESULTS.md.

  python3 report.py results/second-folder

prints every table for the runs in that folder. Runs get there with "add", which notes which folder and
which model they are about. Rows made before run.py wrote down the tokens of an idle session also need --idle.

  python3 report.py add results/second-folder --folder household --model larger run.jsonl more.jsonl
  python3 report.py add results/second-folder --folder household --model larger --build versions/build.json

run.py's scoring only looks for the right figure in the answer line, so "14 September, though 5 October was proposed"
passes when 5 October is right. "--judge" prints every answer with the verdict it got, but not which version gave it. Put
what a person decides differently into overruled.json in the results folder and run "add" again:

  [{"folder": "household", "id": "k5", "answer": "the whole answer line", "right": false, "why": "in a few words"}]

It goes for that answer whichever version gave it, and the page lists it.

"--fill TEMPLATE PAGE" also writes PAGE, with every {{name}} in TEMPLATE replaced. "--names" lists the names. "--texts
FILE" adds what a person writes, as JSON: {"DATE": "27 December 2026"}. A note after a colon in {{DATE: when}} is ignored.

Tokens are the largest context plus everything written, minus the idle session. They are not what is billed; the cost is.
The sessions of a question are averaged first, then the questions. A change compares the two means. The range beside a change comes from a bootstrap: draw as many
questions as there were, with replacement, 10,000 times, and keep the middle 95% of the changes. It is made the same way for tokens, cost and right answers. It says how much
the result hangs on which questions were asked. It says nothing about other folders, other models or other people's
questions, and with only ten questions it is, if anything, too narrow.
"""
import argparse
import collections
import functools
import json
import pathlib
import random
import re
import statistics as st
import sys

HERE = pathlib.Path(__file__).resolve().parent
FOLDERS = {"company": "Company folder", "household": "Family folder"}
QUESTIONS = {"company": "unseen/questions.json", "household": "household/questions.json"}
MODELS = {"larger": "Larger model", "smaller": "Smaller model"}
VERSIONS = {"messy": "Messy folder", "listed": "Indexed by the script, no AI used", "mapped": "Mapped by an agent, then left for seven weeks",
            "refreshed": "Mapped by an agent and refreshed", "xerj": "xerj"}
DRAWS = 10_000


# Reading and keeping runs

def lines(path):
    return [json.loads(x) for x in pathlib.Path(path).read_text("utf-8").splitlines() if x.strip()]


def load(folder):
    """(rows, builds) of a results folder made with "add"."""
    folder = pathlib.Path(folder)
    rows = [r for f in sorted(folder.glob("*.jsonl")) for r in lines(f)]
    builds = [json.loads(f.read_text("utf-8")) for f in sorted(folder.glob("*-build.json"))]
    if not rows:
        sys.exit(f"No runs in {folder}. Put them there with: report.py add")
    return rows, builds


def add(a):
    a.to.mkdir(parents=True, exist_ok=True)
    note = dict(folder=a.folder, model=a.model)
    if a.runs:
        add_runs(a, note)
    if a.build:
        idle = a.idle or next((r["idle"] for r in lines(a.to / f"{a.folder}-{a.model}.jsonl") if "idle" in r), None)
        note |= dict(idle=idle) if idle else sys.exit("Say what an idle session uses, with --idle")
        log = json.loads(a.build.read_text("utf-8"))
        kept = {k: {x: v[x] for x in ("context", "output", "cost", "seconds", "damaged")} for k, v in log.items()}
        (a.to / f"{a.folder}-build.json").write_text(json.dumps(note | kept, indent=1, ensure_ascii=False) + "\n", "utf-8", newline="\n")


def add_runs(a, note):
    verdicts = a.to / "overruled.json"
    verdicts = {(v["folder"], v["id"], v["answer"]): v for v in (json.loads(verdicts.read_text("utf-8")) if verdicts.exists() else [])}
    out = a.to / f"{a.folder}-{a.model}.jsonl"
    rows = {(r["version"], r["id"], r["rep"]): r for r in (lines(out) if out.exists() else [])}
    new, failed = [r for f in a.runs for r in lines(f)], collections.defaultdict(list)
    for r in new:
        if "error" in r:
            failed[r["version"], r["id"], r["rep"]] += r.get("failed") or [r["error"]]
    for r in sorted(new, key=lambda r: "error" not in r):  # so a run that worked replaces a failed one, in whatever order they come
        k = r["version"], r["id"], r["rep"]
        if "error" in r and "error" not in rows.get(k, r):
            continue
        rows[k] = r | note | (dict(idle=a.idle) if a.idle else {})
        if "idle" not in rows[k] and "error" not in r:
            sys.exit("These rows don't say what an idle session uses. run.py printed it: --idle TOKENS")
        v = verdicts.get((a.folder, r["id"], r.get("answer")))
        if v and v["right"] != r["right"]:
            rows[k] |= dict(right=v["right"], overruled=v["why"])
    for k, errors in failed.items():  # a failed try is never forgotten
        had = [] if "error" in rows[k] else rows[k].get("failed", [])
        rows[k]["failed"] = had if had[-len(errors):] == errors else had + errors
    out.write_text("".join(json.dumps(rows[k], ensure_ascii=False) + "\n" for k in sorted(rows, key=str)), "utf-8", newline="\n")
    print(f"{out}: {len(rows)} runs, {sum('error' in r for r in rows.values())} of them failed")


# Counting

def tokens(r):
    return r["context"] + r["output"] - r["idle"]


def cost(r):
    return r["cost"]


def pick(rows, folder, model, version):
    """The runs of one version that worked."""
    return [r for r in rows if (r["folder"], r["model"], r["version"]) == (folder, model, version) and "error" not in r]


def present(rows, field, order):
    seen = {r[field] for r in rows}
    return [x for x in order if x in seen] + sorted(seen - set(order))


def by_question(runs, measure):
    out = collections.defaultdict(list)
    for r in runs:
        out[str(r["id"])].append(measure(r))
    return {q: st.mean(v) for q, v in out.items()}


def pairs(before, after, measure):
    """[(before, after)] for each question that both versions have."""
    b, a = by_question(before, measure), by_question(after, measure)
    return [(b[q], a[q]) for q in sorted(b) if q in a]


def change(ps):
    """-0.48 means 48% less than before."""
    return sum(a for _, a in ps) / sum(b for b, _ in ps) - 1


def gain(ps):
    """.07 means that 7 more of 100 answers are right."""
    return st.mean(a for _, a in ps) - st.mean(b for b, _ in ps)


def spread(folders, draws=DRAWS, how=change):
    """The middle 95% of the change when the questions are drawn again. With several folders each counts the same."""
    return drawn(tuple(map(tuple, folders)), draws, how)


@functools.cache
def drawn(folders, draws, how):
    rnd = random.Random(1)  # so that the same runs always give the same range
    got = sorted(st.mean(how(rnd.choices(ps, k=len(ps))) for ps in folders) for _ in range(draws))
    return got[round(.025 * (draws - 1))], got[round(.975 * (draws - 1))]


# Words and tables

def percent(x):
    p = round(100 * x)
    return f"{p:+d}%" if p else "0%"


def points(x):
    return percent(x).rstrip("%")


def both_ends(ends, say=percent):
    return " to ".join(say(x) for x in ends)


def dollars(x):
    return f"${x:.3f}" if x >= .01 else f"${x:.4f}"


def name(version, runs):
    """What was measured, and beside xerj's name what held it back or helped it."""
    label = VERSIONS.get(version, version)
    if version == "xerj" and runs:
        how = (["by words only"] if any(r.get("ranking") == "words only" for r in runs) else []) + (["agents told that it's there"] if any(r.get("told") for r in runs) else [])
        label += f" ({', '.join(how)})" if how else ""
    return label


def table(head, body):
    if not body:
        return ""
    return "\n".join("| " + " | ".join(str(c).replace("|", "\\|") for c in r) + " |" for r in [head, ["---"] * len(head), *body])


def numbers(rows, folder, model, version):
    """Every figure about one version, as text."""
    runs, messy = pick(rows, folder, model, version), pick(rows, folder, model, "messy")
    if not runs:
        return {}
    out = dict(right=f"{sum(r['right'] for r in runs)}/{len(runs)}", tokens=f"{st.mean(by_question(runs, tokens).values()):,.0f}",
               median=f"{st.median(map(tokens, runs)):,.0f}", cost=dollars(st.mean(by_question(runs, cost).values())))
    if all("indexing" in r for r in runs):
        out |= dict(indexing=f"{st.mean(r['indexing'] for r in runs):.0f}", unread=f"{max(len(r.get('unread', [])) for r in runs)}")
    ps = pairs(messy, runs, tokens)
    if version != "messy" and ps:
        out |= dict(change=percent(change(ps)), range=both_ends(spread([ps])), cheaper=f"{sum(a < b for b, a in ps)} of {len(ps)}", costchange=percent(change(pairs(messy, runs, cost))), costrange=both_ends(spread([pairs(messy, runs, cost)])))
    return out


def main_table(rows, folder, model):
    body = []
    for v in present([r for r in rows if (r["folder"], r["model"]) == (folder, model)], "version", VERSIONS):
        n = collections.defaultdict(str, numbers(rows, folder, model, v))
        if n:
            body.append([name(v, pick(rows, folder, model, v)), n["right"], n["tokens"], n["median"], n["change"], n["cheaper"], n["cost"], n["costchange"]])
    return table(["", "Right", "Tokens, mean", "Tokens, median", "Tokens against messy", "Fewer tokens than messy on", "Cost", "Cost against messy"], body)


MEASURES = {"tokens": (tokens, change, percent), "cost": (cost, change, percent), "right": (lambda r: float(r["right"]), gain, points)}


def comparisons(rows, model):
    """[((before, after), folder, {measure: (change, its range)})], as text. For both folders together each counts the same."""
    out = []
    for before, after in (("messy", "listed"), ("messy", "mapped"), ("messy", "refreshed"), ("messy", "xerj"), ("xerj", "refreshed"), ("xerj", "mapped")):
        found = [f for f in present(rows, "folder", FOLDERS) if pairs(pick(rows, f, model, before), pick(rows, f, model, after), tokens)]
        for fs in [[f] for f in found] + ([found] if len(found) > 1 else []):
            got = {}
            for k, (measure, how, say) in MEASURES.items():
                ps = [pairs(pick(rows, f, model, before), pick(rows, f, model, after), measure) for f in fs]
                got[k] = say(st.mean(map(how, ps))), both_ends(spread(ps, how=how), say)
            out.append(((before, after), fs[0] if len(fs) == 1 else "both", got))
    return out


def range_table(rows, model):
    return table(["", "Against", "Folder", "Tokens", "Cost", "Right answers, in 100"],
                 [[VERSIONS[a], VERSIONS[b], FOLDERS.get(f, "Both, counting the same" if f == "both" else f), *(f"{x} ({ends})" for x, ends in got.values())] for (b, a), f, got in comparisons(rows, model)])


def asked(folder):
    path = HERE / QUESTIONS.get(folder, "none")
    return {str(q["id"]): q["question"] for q in json.loads(path.read_text("utf-8"))} if path.is_file() else {}


def wrong_table(rows, folder, model):
    """Questions with a wrong answer, and how often each version got them wrong."""
    mine = [r for r in rows if (r["folder"], r["model"]) == (folder, model) and "error" not in r]
    versions, text = present(mine, "version", VERSIONS), asked(folder)
    body = []
    for q in sorted({str(r["id"]) for r in mine if not r["right"]}, key=lambda q: (len(q), q)):
        cells = [[r["right"] for r in mine if str(r["id"]) == q and r["version"] == v] for v in versions]
        body.append([f"{q}: {text[q]}" if q in text else q] + [f"{c.count(False)} of {len(c)}" if False in c else "" if c else "not asked" for c in cells])
    if not mine:
        return ""
    return table(["Wrong answers"] + [VERSIONS.get(v, v) for v in versions], body) or f"No wrong answers in {len(mine)} sessions."


def wrong_list(rows, folder, model):
    """What the wrong answers were."""
    got = collections.Counter((str(r["id"]), r["version"], r["answer"] or "(no answer line)") for r in rows if (r["folder"], r["model"]) == (folder, model) and "error" not in r and not r["right"])
    return "\n".join(f"- {q}, {VERSIONS.get(v, v)}: \"{answer}\"" + (f", {n} times" if n > 1 else "") for (q, v, answer), n in sorted(got.items(), key=lambda x: (len(x[0][0]), x[0])))


def overruled_list(rows):
    """Verdicts that a person changed, with both counts."""
    out = []
    for f in present(rows, "folder", FOLDERS):
        for m in present(rows, "model", MODELS):
            for v in present(rows, "version", VERSIONS):
                runs = pick(rows, f, m, v)
                changed = [r for r in runs if "overruled" in r]
                if changed:
                    right = sum(r["right"] for r in runs)
                    script = right + sum(-1 if r["right"] else 1 for r in changed)
                    out.append(f"- {FOLDERS.get(f, f)}, {MODELS.get(m, m).lower()}, {VERSIONS.get(v, v)}: {right} of {len(runs)} right, where the script had counted {script}.")
                    out += [f"  - {r['id']}: \"{r['answer']}\" Now {'right' if r['right'] else 'wrong'}: {r['overruled']}" for r in changed]
    return "\n".join(out)


def judge(rows):
    """Every different answer and its verdict, without saying which version it is from."""
    for f in present(rows, "folder", FOLDERS):
        text = asked(f)
        for q in sorted({str(r["id"]) for r in rows if r["folder"] == f}, key=lambda q: (len(q), q)):
            print(f"\n{f} {q}: {text.get(q, '')}")
            for right, answer in sorted({(r["right"], r["answer"]) for r in rows if (r["folder"], str(r["id"])) == (f, q) and "error" not in r}, key=str):
                print(f"  {'right' if right else 'WRONG'}  {answer!r}")


def build_table(builds):
    body = [[FOLDERS.get(b["folder"], b["folder"]), what, f"{tokens(b[k] | b):,}", f"${b[k]['cost']:.2f}", f"{b[k]['seconds'] / 60:.1f} minutes", len(b[k]["damaged"]) or "none"]
            for b in builds for k, what in (("map", "Map it with an agent"), ("refresh", "Refresh it after the changes")) if k in b]
    return table(["", "", "Tokens", "Cost", "Time", "Original files changed"], body)


def payback(rows, build, model, version):
    """After how many questions the map is earned back. Whoever refreshes it has paid for that too."""
    ps = pairs(pick(rows, build["folder"], model, "messy"), pick(rows, build["folder"], model, version), cost)
    if not ps:
        return None
    saved = st.mean(b for b, _ in ps) - st.mean(a for _, a in ps)
    spent = sum(build[k]["cost"] for k in (("map", "refresh") if version == "refreshed" else ("map",)) if k in build)
    return f"{-(-spent // saved):,.0f} questions" if saved > 0 else "never"


def payback_table(rows, builds):
    body = [[FOLDERS.get(b["folder"], b["folder"]), what, *(payback(rows, b, m, v) or "not measured" for m in MODELS)] for b in builds
            for v, what in (("mapped", "Map, then leave it for seven weeks"), ("refreshed", "Map, and refresh once")) if any(payback(rows, b, m, v) for m in MODELS)]
    return table(["Paid back after", "", *MODELS.values()], body)


def gaps(rows):
    """What is missing, so that nobody quotes half a round by accident."""
    out, reps = [], collections.defaultdict(set)
    for r in rows:
        reps[r["folder"]].add((str(r["id"]), r["rep"]))
    for f in present(rows, "folder", FOLDERS):
        for m in present(rows, "model", MODELS):
            for v in present([r for r in rows if (r["folder"], r["model"]) == (f, m)], "version", VERSIONS):
                n, full = len(pick(rows, f, m, v)), len(reps[f])
                failed = sum("error" in r for r in rows if (r["folder"], r["model"], r["version"]) == (f, m, v))
                if n < full:
                    out.append(f"NOT COMPLETE: {f}, {m}, {v}: {n} of {full} sessions" + (f", {failed} failed" if failed else ""))
    return out


def tries(rows):
    """Tries that ended in an error and were made again, so that no version hides them."""
    out = []
    for f in present(rows, "folder", FOLDERS):
        for m in present(rows, "model", MODELS):
            for v in present(rows, "version", VERSIONS):
                n = sum(len(r.get("failed", [])) or "error" in r for r in rows if (r["folder"], r["model"], r["version"]) == (f, m, v))
                if n:
                    out.append(f"{FOLDERS.get(f, f)}, {MODELS.get(m, m).lower()}, {VERSIONS.get(v, v)}: {n}")
    return "Tries that ended in an error: " + "; ".join(out) + "." if out else "No session ended in an error."


def everything(rows, builds):
    """name -> text, for the {{names}} in a page."""
    out = {}
    for m in present(rows, "model", MODELS):
        out[f"{m}.ranges"] = range_table(rows, m)
        for (before, after), f, got in comparisons(rows, m):
            if f == "both" or before != "messy":
                key = f"{f}.{m}.{after}" + ("" if before == "messy" else f".against.{before}")
                for k, short in (("tokens", ""), ("cost", "cost"), ("right", "right")):
                    out |= {f"{key}.{short}change": got[k][0], f"{key}.{short}range": got[k][1]}
        for f in present(rows, "folder", FOLDERS):
            out |= {f"{f}.{m}.table": main_table(rows, f, m), f"{f}.{m}.wrong": wrong_table(rows, f, m), f"{f}.{m}.wronglist": wrong_list(rows, f, m)}
            for v in present(rows, "version", VERSIONS):
                out |= {f"{f}.{m}.{v}.{k}": x for k, x in numbers(rows, f, m, v).items()}
    for f, m in {(r["folder"], r["model"]) for r in rows}:
        out[f"{f}.{m}.idle"] = " or ".join(f"{n:,}" for n in sorted({r["idle"] for r in rows if (r["folder"], r["model"]) == (f, m)}))
    out |= {"overruled": overruled_list(rows) or "No verdict was changed.", "tries": tries(rows), "commit": ", ".join(sorted({r["commit"] for r in rows if r.get("commit")}))}
    if builds:
        out |= {"build": build_table(builds), "payback": payback_table(rows, builds)}
    return {k: v for k, v in out.items() if v}


def fill(text, names):
    """(the text with its {{names}} replaced, the names that nothing is known about)."""
    left = []
    def put(m):
        key = m[1].split(":")[0]
        if key not in names:
            left.append(key)
        return names.get(key, m[0])
    return re.sub(r"\{\{([^{}]+)\}\}", put, text), list(dict.fromkeys(left))


def show(rows, builds):
    for f in present(rows, "folder", FOLDERS):
        for m in present(rows, "model", MODELS):
            if main_table(rows, f, m):
                print(f"\n## {FOLDERS.get(f, f)}, {MODELS.get(m, m).lower()}\n\n{main_table(rows, f, m)}\n\n{wrong_table(rows, f, m)}\n\n{wrong_list(rows, f, m)}".rstrip())
    for m in present(rows, "model", MODELS):
        if range_table(rows, m):
            print(f"\n## How sure, {MODELS.get(m, m).lower()}\n\n{range_table(rows, m)}")
    print(f"\n{tries(rows)}")
    if overruled_list(rows):
        print(f"\n## Verdicts changed by hand\n\n{overruled_list(rows)}")
    if builds:
        print(f"\n## What a map costs\n\n{build_table(builds)}\n")
        print(payback_table(rows, builds))


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    if argv[:1] == ["add"]:
        ap.add_argument("to", type=pathlib.Path), ap.add_argument("runs", type=pathlib.Path, nargs="*", help="files written by run.py or rival_xerj.py")
        ap.add_argument("--folder", required=True), ap.add_argument("--model", required=True, help="larger or smaller; this replaces the model's name in the rows")
        ap.add_argument("--idle", type=int, help="tokens of a session that does nothing, if the rows don't say"), ap.add_argument("--build", type=pathlib.Path, help="build.json, written by prepare.py")
        return add(ap.parse_intermixed_args(argv[1:]))
    ap.add_argument("results", type=pathlib.Path), ap.add_argument("--fill", nargs=2, type=pathlib.Path, metavar=("TEMPLATE", "PAGE")), ap.add_argument("--texts", type=pathlib.Path), ap.add_argument("--names", action="store_true"), ap.add_argument("--judge", action="store_true")
    a = ap.parse_args(argv)
    rows, builds = load(a.results)
    if a.judge:
        return judge(rows)
    if a.names or a.fill:
        names = everything(rows, builds) | (json.loads(a.texts.read_text("utf-8")) if a.texts else {})
    if a.names:
        for k, v in names.items():
            print(f"{k}: {v if chr(10) not in v else 'a table or list'}")
    else:
        show(rows, builds)
    if a.fill:
        page, left = fill(a.fill[0].read_text("utf-8"), names)
        a.fill[1].write_text(page, "utf-8", newline="\n")
        print(f"\nWrote {a.fill[1]}." + (f" Still to fill in: {', '.join(left)}" if left else " Nothing left to fill in."))
    for g in gaps(rows):
        print(g, file=sys.stderr)


if __name__ == "__main__":
    main()
