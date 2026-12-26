#!/usr/bin/env python3
"""Draw the charts for the README and docs/RESULTS.md from the runs that benchmark/report.py keeps.

  python3 docs/images/make_charts.py benchmark/results/second-folder

Writes, each as -light.png and -dark.png:
  results   tokens per question, larger model, one half per folder
  answers   right answers, smaller model, one half per folder
Both halves have the same scale. The text is large because many people see these pictures 380 pixels wide.
Needs node with Playwright. For the fonts see make_clip.py.
"""
import argparse
import json
import os
import pathlib
import statistics as st
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent.parent / "benchmark")]
import make_clip
import report

# The name of a row, and the smaller words under it. xerj's words come from its runs.
ROWS = {"messy": ("Messy folder", "as it was"), "listed": ("Indexed", "by the script, no AI"), "mapped": ("Mapped", "then left for 7 weeks"),
        "refreshed": ("Mapped", "and refreshed"), "xerj": ("xerj", "another tool")}


def under(version, runs):
    if version != "xerj":
        return ROWS[version][1]
    how = (["words only"] if any(r.get("ranking") == "words only" for r in runs) else []) + (["agents told to use it"] if any(r.get("told") for r in runs) else [])
    return ", ".join(how) or ROWS[version][1]


def half(rows, folder, model, what):
    out = []
    for v in ROWS:
        runs = report.pick(rows, folder, model, v)
        if runs and what == "tokens":
            value = st.mean(report.by_question(runs, report.tokens).values())
            out.append(dict(value=value, text=f"{value:,.0f}"))
        elif runs:
            right = sum(r["right"] for r in runs)
            out.append(dict(value=right / len(runs), text=f"{right} of {len(runs)}"))
        elif v in {r["version"] for r in rows}:
            out.append(dict(name=ROWS[v][0], under="not measured here", text=""))
        if runs:
            out[-1] |= dict(name=ROWS[v][0], under=under(v, runs), ours=v not in ("messy", "xerj"))
    return dict(title=report.FOLDERS.get(folder, folder), rows=out)


PAGE = r"""<!DOCTYPE html><meta charset="utf-8"><style>
/*FONTS*/
* { box-sizing: border-box; margin: 0 }
html { --ink: #191919; --soft: #5c5c5c; --line: #c2c2c2; --ours: #1f8a6b; --other: #8a8a8a }
html.dark { --ink: #efefef; --soft: #a8a8a8; --line: #474747; --ours: #2f9f7f; --other: #7c7c7c }
main { width: 1200px; padding: 20px 28px 24px; color: var(--ink); font-family: "Libre Franklin", "Franklin Gothic Medium", Inter, Arial, sans-serif; line-height: 1.2 }
h1 { font-size: 46px; font-weight: 700; letter-spacing: -.01em } p { font-size: 32px; color: var(--soft); margin-top: 4px }
#halves { display: grid; grid-template-columns: 1fr 1fr; column-gap: 64px; margin-top: 30px }
h2 { font-size: 38px; font-weight: 600 }
.row { margin-top: 26px } .name { font-size: 34px; font-weight: 600; display: flex; justify-content: space-between; align-items: baseline }
.name b { font-weight: 700; font-size: 38px } .under { font-size: 30px; color: var(--soft); white-space: nowrap }
.track { border-left: 2px solid var(--line); margin-top: 8px; padding: 4px 0 } .bar { height: 24px; border-radius: 0 4px 4px 0; background: var(--other) } .ours .bar { background: var(--ours) }
</style><main><h1></h1><p></p><div id="halves"></div></main><script>
const D = /*DATA*/, make = (parent, tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; parent.append(e); return e };
document.querySelector("h1").textContent = D.title; document.querySelector("p").textContent = D.note;
for (const h of D.halves) {
  const half = make(document.querySelector("#halves"), "div");
  make(half, "h2", "", h.title);
  for (const r of h.rows) {
    const row = make(half, "div", "row" + (r.ours ? " ours" : "")), name = make(row, "div", "name");
    make(name, "span", "", r.name), make(name, "b", "", r.text), make(row, "div", "under", r.under);
    if (!r.text) continue;
    make(make(row, "div", "track"), "div", "bar").style.width = 100 * r.value / D.most + "%";
  }
}
</script>"""

DRIVER = r"""
const pictures = JSON.parse(require("fs").readFileSync(process.argv[2], "utf-8"));
(async () => {
  const browser = await require("playwright").chromium.launch();
  const p = await browser.newPage({ viewport: { width: 1200, height: 800 }, deviceScaleFactor: 2 });
  for (const { page, out } of pictures) for (const dark of [false, true]) {
    await p.goto(require("url").pathToFileURL(page).href);
    await p.evaluate(dark => { document.documentElement.classList.toggle("dark", dark); return document.fonts.ready }, dark);
    const wide = await p.evaluate(() => [...document.querySelectorAll("h1, p, .name, .under")].filter(e => e.scrollWidth > e.clientWidth).map(e => e.textContent));
    if (wide.length) throw new Error("Doesn't fit: " + wide.join("; "));
    await p.locator("main").screenshot({ path: `${out}-${dark ? "dark" : "light"}.png`, omitBackground: true });
  }
  await browser.close();
})().catch(e => { console.error(e); process.exit(1) });
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("results", type=pathlib.Path), ap.add_argument("--out", type=pathlib.Path, default=HERE), ap.add_argument("--fonts")
    a = ap.parse_args()
    rows, _ = report.load(a.results)
    a.out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="charts-") as tmp:
        tmp, pictures = pathlib.Path(tmp), []
        for file, model, what, title in (("results", "larger", "tokens", "Tokens per question, larger model"), ("answers", "smaller", "right", "Right answers from a smaller model")):
            halves = [h for h in (half(rows, f, model, what) for f in report.present(rows, "folder", report.FOLDERS)) if any(r["text"] for r in h["rows"])]
            if not halves:
                continue
            runs = [r for r in rows if r["model"] == model and "error" not in r]
            questions, reps = len({r["id"] for r in runs}) // len({r["folder"] for r in runs}), len({r["rep"] for r in runs})
            note = f"{questions} questions per folder, each asked {reps} times" + (". Fewer is better" if what == "tokens" else ". A gap of 2 can be chance")
            data = dict(title=title, note=note, halves=halves, most=max(r["value"] for h in halves for r in h["rows"] if r["text"]) if what == "tokens" else 1)
            page = tmp / f"{file}.html"
            page.write_text(PAGE.replace("/*FONTS*/", make_clip.fonts(a.fonts)).replace("/*DATA*/", json.dumps(data).replace("<", "\\u003c")), "utf-8")
            pictures.append(dict(page=str(page), out=str(a.out.resolve() / file)))
            # The words for the picture's alt text
            print(f"{file}: {title}. " + " ".join(f"{h['title']}: " + "; ".join(f"{r['name']} {r['under']} {r['text']}".strip() for r in h["rows"]) + "." for h in halves))
        (tmp / "pictures.json").write_text(json.dumps(pictures), "utf-8"), (tmp / "drive.js").write_text(DRIVER, "utf-8")
        node = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True, shell=os.name == "nt").stdout.strip()
        paths = os.pathsep.join(x for x in (os.environ.get("NODE_PATH"), node) if x)
        subprocess.run(["node", tmp / "drive.js", tmp / "pictures.json"], check=True, env={**os.environ, "NODE_PATH": paths})
    for g in report.gaps(rows):
        print(g, file=sys.stderr)


if __name__ == "__main__":
    main()
