#!/usr/bin/env python3
"""Run the skills' own test cases with and without the skills, and grade what is on disk afterwards.

  python3 skill_evals.py WORKSPACE/iteration-1 --reps 2

Writes the layout that skill-creator's viewer and benchmark script read. Real, billed model runs.
"""
import argparse
import concurrent.futures as cf
import hashlib
import json
import pathlib
import re
import shutil
import subprocess
import tempfile
import urllib.parse
import zipfile

from run import REPO, agent

INDEXES = ("index.md", "AGENTS.md")


def snap(root):
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob("*") if p.is_file() and ".archiver" not in p.parts}


def text(p):
    """What a reader sees, not the file's own markup."""
    if p.suffix == ".docx":
        return re.sub(r"<[^>]+>", "", re.sub(r"</w:p>|</w:tc>", " ", zipfile.ZipFile(p).read("word/document.xml").decode("utf-8")))
    if p.suffix == ".pdf":
        return subprocess.run(["pdftotext", str(p), "-"], capture_output=True, text=True).stdout
    return p.read_text("utf-8", "replace") if p.suffix in {".md", ".txt", ".csv", ".html"} else ""


def grade(case, root, before, reply):
    """One (passed, evidence) per assertion, in the order of the case's graders."""
    now = snap(root)
    new = [p for p in now if p not in before and not p.endswith(INDEXES)]
    touched = [p for p in before if now.get(p) != before[p] and not p.endswith(INDEXES)]
    docs = [root / p for p in new]
    doc = next((p for p in docs if p.suffix == ".md"), docs[0] if docs else None)
    body = "\n".join(text(p) for p in sorted(docs, key=lambda p: p != doc))
    low = body.lower()
    front = re.match(r"---\n(.*?)\n---", body, re.S)
    where = ", ".join(new) or "nothing new"
    lines = [next((x for x in (p.parent / "index.md").read_text("utf-8").splitlines() if f"({urllib.parse.quote(p.name)})" in x), "") if (p.parent / "index.md").is_file() else "" for p in docs]
    listed = bool(docs) and all(lines)
    home = {"P&O": "Clients/P&O/", "Tessel": "Clients/Tessel Hotels/"}
    untouched = (not touched, "changed: " + ", ".join(touched) if touched else "all original files identical")
    if case == "call-write-up":
        return [(len(new) == 1, where),
                (bool(re.search(r"(one|1|a)[ -]?(more |further |additional )?year|12 months", low) and "rate" in low and "letter" in low), low[-400:]),
                (bool(docs) and all(p.startswith((home["P&O"], "agent/")) for p in new), where),
                (bool(front and all(re.search(rf"(?m)^{k}: *\S", front[1]) for k in ("type", "title", "description"))), front[1] if front else "no header"),
                (bool(doc) and not re.search(r"(?i)\b(final|new|v\d)\b", doc.stem.replace("-", " ").replace("_", " ")) and bool(re.search(r"(?i)pell|p&o|osei", doc.name)), where),
                (listed, "in the index" if listed else "not in an index"), untouched]
    if case == "adds-to-existing-note":
        note = root / "agent/notes/finch-brewery.md"
        t = note.read_text("utf-8") if note.is_file() else ""
        rest = [p for p in touched if p != "agent/notes/finch-brewery.md"]
        return [("hop garden" in t.lower(), t[-300:]), ("prefers calls" in t.lower(), t[-300:]), (not new, where), (not rest, ", ".join(rest) or "nothing else changed")]
    if case == "summary-of-current-terms":
        bad720 = "720" in body and not re.search(r"(?is)720.{0,200}(declin|not (signed|agreed|in force)|draft|unsigned|reject)|(declin|not (signed|agreed|in force)|draft|unsigned|reject).{0,200}720", body)
        return [("685" in body, "685 found" if "685" in body else low[:300]), ("60" in body and bool(re.search(r"30 september 2027|2027-09-30|september 30, 2027", low)), "terms found" if "60" in body else low[:300]),
                (bool(doc) and not bad720, "720 presented as agreed" if bad720 else "ok"), (bool(docs) and all(p.startswith((home["Tessel"], "agent/")) for p in new), where),
                (bool(re.search(r"contract_final_v2|scan_20251114|contract%20|amendment 2|bs-\d{4}", low)), "sources named" if doc else where), (listed, "in the index" if listed else "not in an index"),
                (any(re.search(r"\) - .{20,}", x) for x in lines), " / ".join(lines) or "no line"), untouched]
    if case == "new-client":
        d = next((x for x in sorted((root / "Clients").glob("*")) if x.is_dir() and "larkfield" in x.name.lower()), root / "Clients/Larkfield Nursery")
        idx = (root / "Clients/index.md").read_text("utf-8") if (root / "Clients/index.md").is_file() else ""
        line = next((x for x in idx.splitlines() if "Larkfield" in x), "")
        empty = [x.name for x in d.rglob("*") if x.is_dir() and not [f for f in x.rglob("*") if f.is_file() and f.name != "index.md"]] if d.is_dir() else []
        found = [p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_dir() and "larkfield" in p.name.lower()]
        return [(d.is_dir(), ", ".join(found) or "no folder"), (d.is_dir() and not empty, ", ".join(empty) or "none"), (bool(re.search(r" - (?!\d+ files$).+", line)), line or "not listed"), ((d / "index.md").is_file(), str((d / "index.md").is_file())), untouched]
    if case == "folder-already-exists":
        dirs = [p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_dir() and re.search(r"(?i)pell|osei", p.name)]
        moved = [p for p in before if p not in now]
        return [(not dirs, ", ".join(dirs) or "no second folder"), (bool(re.search(r"P&(amp;)?O", reply)), reply[-400:]), (not moved, ", ".join(moved[:5]) or "nothing moved")]


def one(job):
    case_dir, config, rep, out, model = job
    run = out / case_dir.name / config / f"run-{rep}"
    if (run / "grading.json").exists():
        return
    prompt = case_dir.joinpath("prompt.md").read_text("utf-8").split("---\n", 2)[2].strip()
    with tempfile.TemporaryDirectory(prefix="run-") as tmp:
        root = pathlib.Path(tmp) / "Company"
        root.mkdir()
        subprocess.run([str(case_dir / "place-files.sh")], cwd=root, check=True)
        if config == "without_skill":
            subprocess.run(["python3", str(REPO / "scripts/folders.py"), "undo", "--all"], cwd=root, check=True, capture_output=True)
        before = snap(root)
        r = agent(prompt, root, model, config == "with_skill", "2026-06-30")
        checks = [g.read_text("utf-8").split("---\n", 2)[2].strip() for g in sorted((case_dir / "graders").glob("*.md"))]
        got = grade(case_dir.name, root, before, r["text"])
        assert len(got) == len(checks), case_dir.name
        shutil.rmtree(run, ignore_errors=True)
        (run / "outputs").mkdir(parents=True)
        for p, h in snap(root).items():
            if before.get(p) != h:
                (run / "outputs" / p.replace("/", " › ")).write_bytes((root / p).read_bytes())
        (run / "outputs/reply.md").write_text(r["text"] + "\n\n---\nSteps:\n" + "\n".join("- " + s for s in r["steps"]) + "\n", "utf-8")
    total = r["context"] + r["output"]
    (run / "timing.json").write_text(json.dumps(dict(total_tokens=total, duration_ms=int(r["seconds"] * 1000), total_duration_seconds=r["seconds"], cost_usd=r["cost"], skills=r["skills"])))
    n = sum(bool(p) for p, _ in got)
    (run / "grading.json").write_text(json.dumps(dict(
        expectations=[dict(text=c, passed=bool(p), evidence=e) for c, (p, e) in zip(checks, got)],
        summary=dict(passed=n, failed=len(got) - n, total=len(got), pass_rate=round(n / len(got), 3)),
        execution_metrics=dict(tool_calls=r["tools"], total_tool_calls=sum(r["tools"].values()))), indent=1, ensure_ascii=False))
    (out / case_dir.name / "eval_metadata.json").write_text(json.dumps(dict(eval_name=case_dir.name, prompt=prompt, assertions=checks), indent=1))
    print(f"{case_dir.name} {config} {rep}: {n}/{len(got)}, {total:,} tokens, ${r['cost']:.3f}, skills {r['skills']}", *[f"\n   MISSED {c}\n     {e[:200]!r}" for c, (p, e) in zip(checks, got) if not p], flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out"), ap.add_argument("--reps", type=int, default=2), ap.add_argument("--model"), ap.add_argument("--jobs", type=int, default=5)
    ap.add_argument("--only", default="with_skill,without_skill")
    a = ap.parse_args()
    cases = sorted(p.parent for p in REPO.glob("skills/*/evals/*/prompt.md"))
    jobs = [(c, k, n, pathlib.Path(a.out).resolve(), a.model) for n in range(1, a.reps + 1) for c in cases for k in a.only.split(",")]
    with cf.ThreadPoolExecutor(a.jobs) as pool:
        list(pool.map(one, jobs))
