#!/usr/bin/env python3
"""Turn two recorded benchmark runs of one question into the before and after clip for the README.

  python3 docs/images/make_clip.py benchmark/results/unseen-questions.jsonl \\
      --questions benchmark/unseen/questions.json --out docs/images/clip

Writes clip.gif and clip.png, its last frame. Every sheet is one recorded step, and the height of a pile is the
tokens that run read. The question is the one whose saving is nearest the median, never picked by hand.
Needs node with Playwright, and ffmpeg. The pictures use Libre Franklin and Courier Prime: install them, or give
--fonts a folder that holds their .woff2 or .ttf files.
"""
import argparse
import base64
import json
import os
import pathlib
import re
import shlex
import statistics as st
import subprocess
import sys
import tempfile

SIZE = (1200, 1080)
CORNER = "#ff00ff"  # stands for "nothing here" until see_through() makes it so
DOCUMENT = re.compile(r"\.(pdf|docx?|xlsx?|pptx?|txt|md|eml|msg|csv|rtf|jpe?g|png|heic|tiff?|html?|odt|ods|json|log|ics|vcf)$", re.I)
SEARCH = {"grep", "egrep", "fgrep", "zgrep", "rg", "ag"}
PROGRAM = re.compile(r"<<|python3?\s+(-\w+\s+)*-\w*c\b")
LIST = {"ls", "find", "tree", "du", "stat", "file", "wc"}
OPEN = {"cat", "head", "tail", "less", "more", "nl", "sed", "awk", "strings", "pdftotext", "pdftoppm", "pdfimages", "docx2txt", "antiword", "catdoc", "pandoc", "tesseract", "unzip", "textutil"}


# Which question, and which of its runs

def tokens(row, idle):
    return row["context"] + row["output"] - row.get("idle", idle)  # rows kept by benchmark/report.py carry their own


def middle(rows, idle, high):
    """The middle run by tokens. With an even number there are two: take the one that makes the saving look smaller."""
    rows = sorted(rows, key=lambda r: tokens(r, idle))
    return rows[len(rows) // 2 if high else (len(rows) - 1) // 2]


def choose(rows, before, after, idle):
    """The question whose saving is nearest the median saving, and the middle run of each version."""
    runs = {}
    for r in rows:
        runs.setdefault(r["id"], {}).setdefault(r["version"], []).append(r)
    runs = {i: v for i, v in runs.items() if v.get(before) and v.get(after)}
    if not runs:
        sys.exit(f"No question has runs of both {before} and {after}.")
    mean = lambda rs: st.mean(tokens(r, idle) for r in rs)
    saving = {i: 1 - mean(v[after]) / mean(v[before]) for i, v in runs.items()}
    typical = st.median(saving.values())
    # Two questions can be equally near. The smaller saving goes first.
    for i in sorted(runs, key=lambda i: (round(abs(saving[i] - typical), 9), saving[i])):
        pair = middle(runs[i][before], idle, False), middle(runs[i][after], idle, True)
        if all(r["right"] for r in pair) and "NOT FOUND" not in pair[0]["answer"].upper():
            return pair, saving[i], typical
        print(f"Passed over {i}: a middle run was wrong, or the answer isn't in the files.", file=sys.stderr)
    sys.exit("No question was answered right by both middle runs.")


# What a step did, in a few words. Only shortens: a command it doesn't know is shown as it was typed.

def base(path):
    return re.split(r"[/\\]", path.rstrip("/\\"))[-1]


def unique(names):
    return list(dict.fromkeys(n for n in names if n))


def parts(command):
    """The simple commands in a shell line, as lists of words. A line that was cut short gives what came before the cut."""
    command = re.sub(r"(?m)^\s*#.*$", "", command.replace("\\\n", " "))
    lex = shlex.shlex(command, posix=True, punctuation_chars=";|&()<>\n")
    lex.whitespace, lex.whitespace_split, lex.commenters = " \t\r", True, ""
    out, skip = [[]], False
    try:
        for word in lex:
            if word and set(word) <= set("<>&") and set(word) & set("<>"):
                skip = True  # what follows is where output goes, not something that is read
            elif word and set(word) <= set(";|&()\n"):
                out.append([])
                skip = False
            elif skip:
                skip = False
            else:
                out[-1].append(word)
    except ValueError:  # an open quote at the cut
        pass
    return [p for p in out if p]


def arguments(words, valued=()):
    """Words that are not options. `valued` options take the next word with them."""
    out, words = [], iter(words)
    for w in words:
        if w in valued:
            next(words, None)
        elif not w.startswith("-") and not w.isdigit():
            out.append(w)
    return out


def files(words):
    """The documents among some words, leaving out temporary files made along the way."""
    return [base(w) for w in words if (DOCUMENT.search(w) or "*" in w) and "$" not in w and (not w.startswith("/tmp/") or "/Company/" in w)]


def shell(command):
    opened, searched, listed, asked, loop = [], [], [], [], []
    for name in re.findall(r"""(\w+)=(?:"[^"]*|'[^']*|\S*)folders\.py""", command):  # F="python3 .../folders.py"; $F read ...
        command = re.sub(rf"\$(?:{name}\b|\{{{name}\}})", "folders.py", command)
    program = PROGRAM.search(command)
    if program:  # a small program: the documents it names
        opened = files(w for w in re.findall(r"""(?<=["'])[^"'\n]+(?=["'])""", command) if re.search(r"[^/\\*]\.\w+$", w) and "%" not in w)
    if not opened:
        for words in parts(command[:program.start()] if program else command):
            while words and (words[0] in ("do", "then", "else", "time", "sudo", "xargs", "if", "while", "!") or re.match(r"\w+=", words[0]) or (words[0].startswith("-") and len(words) > 1)):
                words = words[1:]
            if not words:
                continue
            if words[0] == "for":
                loop = files(words[3:])
                continue
            tool = base(words[0])
            script = next((n for n, w in enumerate(words[:3]) if base(w) in ("folders", "folders.py")), None)
            if script is not None:
                what, rest = (words[script + 1:] + [""])[0], words[script + 2:]
                if what == "find":
                    asked.append(" ".join(arguments(rest)))
                elif what == "read":
                    opened += [base(w) for w in arguments(rest)]
                else:
                    return "ran", [f"folders {what}"], False
                continue
            if tool == "find":
                inner = next((n for n, w in enumerate(words) if base(w) in SEARCH | OPEN), None)
                names = [words[n + 1] for n, w in enumerate(words[:-1]) if w in ("-name", "-iname", "-path", "-ipath") and words[n - 1] not in ("-not", "!")]
                if inner is None:
                    listed += names or ["the folder"]
                    continue
                words, tool, loop = words[inner:], base(words[inner]), [base(n) for n in names]
            if tool in SEARCH:
                if any(re.fullmatch(r"-\w*v\w*|--invert-match", w) for w in words):
                    continue  # leaves lines out, and looks for nothing
                pattern = next((words[n + 1] for n, w in enumerate(words[:-1]) if w in ("-e", "--regexp")), None)
                searched += [pattern] if pattern else arguments(words[1:], ("-A", "-B", "-C", "-m", "-f", "-g"))[:1]
            elif tool in LIST:
                listed += files(words[1:]) or ["the folder"]
            elif tool in OPEN:
                skip = tool in ("sed", "awk") and not {"-e", "-f"} & set(words)  # then the first word is what to do, not a file
                found = files(arguments(words[1:], ("-e", "-f"))[skip:] if tool in ("sed", "awk") else words[1:])
                if tool.startswith("pdf"):
                    found = found[:1]  # the second name is where the text goes
                elif tool == "cat" and not found:
                    found = [base(w) for w in arguments(words[1:]) if "$" not in w and not w.startswith("/tmp/")]
                opened += found or (loop if any("$" in w or w == "{}" for w in words[1:]) else [])
    named = [n for n in opened if "*" not in n]
    if asked:
        return ("asked the map, opened", unique(named), True) if named else ("asked the map for", asked, True)
    if named:
        return "opened", unique(named), all(n == "index.md" for n in named)
    for verb, what in (("searched for", list(map(plain, searched))), ("opened", opened), ("listed", listed)):
        if what:
            return verb, unique(what), all(n == "index.md" for n in what)
    said = re.sub(r"\s+", " ", re.sub(r"/\S*/", "", command)).strip()
    return "ran", ["a small program" if program else said if len(said) <= 40 else "a longer command"], False


def plain(what):
    """A search without the signs that only the program needs."""
    return re.sub(r"^\(\?i\)", "", what).replace("\\|", "|")


def label(step):
    """(verb, what, used the map) for one recorded step such as 'Read: /tmp/run-1/Company/notes.txt'."""
    tool, _, what = step.partition(": ")
    if tool == "Bash":
        return shell(what)
    if tool == "Read":
        return "opened", [base(what)], base(what) == "index.md"
    if tool == "Grep":
        return "searched for", [plain(what)], False
    if tool == "Glob":
        return "listed", [what], False
    if tool == "Skill":
        return "loaded the skill", [what.split(":")[-1]], False
    return "used", [f"{tool} {base(what)}".strip()], False


# The picture

def side(row, title, idle):
    sheets = []
    for s in row.get("steps") or []:
        verb, what, used = label(s)
        # Older results hold the first 300 characters of a command, and a longer one may have named more files
        rest = "and more" if verb.endswith("opened") and len(s.partition(": ")[2]) == 300 else f"and {len(what) - 1} more" if len(what) > 1 else ""
        sheets.append(dict(verb=verb, what=what[0], rest=rest, map=used))
    # Older results kept how many steps there were, but not what they did. Then the sheets are only numbered.
    sheets = sheets or [dict(verb=f"step {n + 1}", what="", rest="", map=False) for n in range(sum(row["tools"].values()))]
    return dict(title=title, sheets=sheets, tokens=tokens(row, idle), answer=row["answer"], seconds=row.get("seconds"))


def notes(rows, pair, before, after, idle, run):
    seconds = [r.get("seconds") for r in pair]
    speed = f"sped up {max(1, round(max(seconds) / run))} times" if all(seconds) else "not at real speed"
    old, new = ([r for r in rows if r["version"] == v] for v in (before, after))
    right = [f"{sum(r['right'] for r in g)} of {len(g)}" for g in (old, new)]
    mean = [f"{st.mean(tokens(r, idle) for r in g):,.0f}" for g in (old, new)]
    n = len({r["id"] for r in old + new})
    return [f"Two recorded runs, {speed}. Taller pile, more tokens.",
            f"Average of {n} questions: {mean[0]} tokens messy, {mean[1]} mapped.",
            f"Right answers: {right[0]} in both." if right[0] == right[1] else f"Right answers: {right[0]} messy, {right[1]} mapped."]


def fonts(folder):
    css = ""
    for f in sorted(pathlib.Path(folder).rglob("*")) if folder else []:
        m = re.match(r"(libre-?franklin|courier-?prime)", f.name, re.I)
        weight = re.search(r"-(\d00)-normal", f.name) or re.search(r"-(Regular|SemiBold|Bold)\.", f.name)
        if not m or not weight or f.suffix not in (".woff2", ".ttf") or "-ext-" in f.name or re.search("cyrillic|vietnamese", f.name):
            continue
        family = "Libre Franklin" if "franklin" in m[1].lower() else "Courier Prime"
        weight = {"Regular": 400, "SemiBold": 600, "Bold": 700}.get(weight[1], weight[1])
        css += f"@font-face{{font-family:'{family}';font-weight:{weight};src:url(data:font/{f.suffix[1:]};base64,{base64.b64encode(f.read_bytes()).decode()})}}\n"
    return css


PAGE = r"""<!DOCTYPE html><meta charset="utf-8"><style>
/*FONTS*/
* { box-sizing: border-box; margin: 0 }
main { display: block; width: 1200px; height: 1080px; padding: 36px 44px 0; border-radius: 20px; overflow: hidden; background: #235a4b; color: #fff;
  font-family: "Libre Franklin", "Franklin Gothic Medium", Inter, Arial, sans-serif; position: relative }
#corners { position: absolute; inset: 0; shape-rendering: crispEdges }
#question { height: 100px; display: flex; align-items: center; font-weight: 700; line-height: 1.18; letter-spacing: -.01em; text-wrap: balance }
.side { position: absolute; top: 158px; width: 540px }
.side:nth-of-type(2) { left: 44px } .side:nth-of-type(3) { left: 616px }
h2 { font-size: 38px; font-weight: 600; color: #dbe9e2; height: 54px }
.pile { height: 484px; position: relative; clip-path: inset(-30px 0 0); border-bottom: 4px solid #143b30 }
.sheet { position: absolute; display: flex; align-items: center; gap: 0 .4em; padding: 0 16px; white-space: nowrap; line-height: 1.15; color: #17382e; border-top: 2px solid #235a4b; border-radius: 6px 6px 0 0 }
.sheet.map { background: #fff !important; border-bottom: 3px solid #d9534f }
.what { font-family: "Courier Prime", "Courier New", monospace; font-weight: 700; overflow: hidden; text-overflow: ellipsis; padding-top: .15em }
.sheet span { flex-shrink: 0 } .sheet .what { flex-shrink: 1 }
.sheet.tall { flex-wrap: wrap; align-content: center } .sheet.tall span:first-child { flex-basis: 100% }
.count { height: 88px; display: flex; align-items: baseline; padding-top: 8px; white-space: nowrap }
.count b { font-size: 74px; line-height: 76px; font-weight: 700; letter-spacing: -.03em; font-variant-numeric: tabular-nums }
.count i { font-style: normal; font-size: 34px; margin-left: 12px } .count u { text-decoration: none; font-size: 34px; margin-left: auto; color: #dbe9e2 }
.answer { margin-top: 10px; height: 64px; border-radius: 8px; background: #fff; color: #17242a; display: flex; align-items: center; gap: 14px; padding: 0 18px; font: 700 32px "Courier Prime", "Courier New", monospace }
.answer svg { flex: none } .answer span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; padding-top: 5px }
#notes { position: absolute; left: 44px; right: 44px; bottom: 26px; font-size: 36px; line-height: 46px; color: #dbe9e2; white-space: nowrap }
</style><main><div id="question"><span></span></div><div class="side"></div><div class="side"></div><div id="notes"></div></main>
<svg id="corners" width="1200" height="1080" fill="/*CORNER*/"><path fill-rule="evenodd" d="M0 0H1200V1080H0ZM20 0H1180A20 20 0 0 1 1200 20V1060A20 20 0 0 1 1180 1080H20A20 20 0 0 1 0 1060V20A20 20 0 0 1 20 0Z"/></svg>
<script>
const D = /*DATA*/, PILE = 480, GREENS = ["#80a896", "#98b9a9", "#afcabc", "#c8dbd0"], SHIFT = [4, 22, 0, 14, 8, 26, 2, 18];
// The text has to be readable where the picture is 380 pixels wide, less than a third of its size.
const SMALL = 30, LARGE = 34, LEAST = 38;
const make = (parent, tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; parent.append(e); return e };
const ease = x => 1 - (1 - Math.min(1, Math.max(0, x))) ** 3;
const most = Math.max(...D.sides.map(s => s.tokens));
const words = document.querySelector("#question span");
words.textContent = D.question;
D.notes.forEach(n => make(document.querySelector("#notes"), "div", "", n));
const shrink = (e, from, to, fits) => { for (let s = from; s >= to; s--) { e.style.fontSize = s + "px"; if (fits()) break } };

const sides = D.sides.map((s, n) => {
  const el = document.querySelectorAll(".side")[n], one = PILE * s.tokens / most / s.sheets.length;
  // Many steps make sheets too thin to read. Then neighbours share a sheet, which says how many more it holds.
  const share = Math.ceil(LEAST / one), groups = [];
  for (let i = 0; i < s.sheets.length; i += share) groups.push({ ...s.sheets[i], steps: Math.min(share, s.sheets.length - i), first: i });
  make(el, "h2", "", s.title);
  const pile = make(el, "div", "pile");
  const sheets = groups.map((d, i) => {
    const e = make(pile, "div", "sheet" + (d.map ? " map" : "")), left = n ? 0 : SHIFT[i % 8], others = d.steps - 1;
    e.style.cssText = `left:${left}px;width:${n ? 540 : 514}px;height:${one * d.steps}px;bottom:${one * d.first}px;background:${GREENS[(i * 3 + n) % 4]};`;
    make(e, "span", "", d.verb), e.what = make(e, "span", "what", d.what), make(e, "span", "", d.rest);
    if (others) make(e, "span", "", `+${others} step${others > 1 ? "s" : ""}`);
    return e;
  });
  const count = make(el, "div", "count"), b = make(count, "b", "", s.tokens.toLocaleString("en-US")), i = make(count, "i", "", "tokens"), u = make(count, "u");
  const answer = make(el, "div", "answer");
  answer.innerHTML = '<svg width="34" height="34" viewBox="0 0 34 34"><circle cx="17" cy="17" r="17" fill="#1f8a6b"/><path d="M9 17.5l5.5 5.5L25 11.5" fill="none" stroke="#fff" stroke-width="4"/></svg>';
  make(answer, "span", "", s.answer);
  // Steps have no times of their own, so they are spread evenly over the run.
  const long = D.run * (s.seconds && D.sides.every(x => x.seconds) ? s.seconds / Math.max(...D.sides.map(x => x.seconds)) : (s.sheets.length + 1) / (Math.max(...D.sides.map(x => x.sheets.length)) + 1));
  return { sheets, groups, one, b, i, u, answer, total: PILE * s.tokens / most, starts: groups.map(g => D.start + long * g.first / (s.sheets.length + 1)), end: D.start + long };
});

// The first moment clears away the finished picture, so the last frame runs into the first without a jump.
window.draw = t => {
  const clear = ease(t / D.clear), clearing = t < D.clear, put = [];
  for (const s of sides) {
    const done = clearing ? 1 - clear : ease((t - s.end) / .3);
    s.sheets.forEach((e, k) => {
      const x = clearing ? 1 : ease((t - s.starts[k]) / .3);
      put.push([e, x, clearing ? s.total * clear : (x - 1) * 26]);
    });
    for (const e of [s.b, s.i, s.answer]) put.push([e, done, 0]);
    const seen = s.groups.reduce((sum, g, k) => sum + (clearing || t >= s.starts[k] ? g.steps : 0), 0);
    s.u.textContent = seen + (seen == 1 ? " step" : " steps");
    put.push([s.u, clearing ? 1 - clear : Math.min(1, seen), 0]);
  }
  for (const [e, o, y] of put) { e.style.opacity = o; e.style.transform = `translateY(${y}px)` }
  return JSON.stringify(put.map(([e, o, y]) => [o.toFixed(3), y.toFixed(1)])) + sides.map(s => s.u.textContent);
};
window.ready = document.fonts.ready.then(() => Promise.all([400, 600, 700].map(w => document.fonts.load(w + ' 20px "Libre Franklin"')).concat(document.fonts.load('700 20px "Courier Prime"')))).then(() => {
  shrink(words, 48, 30, () => words.offsetHeight <= 100);
  for (const s of sides) for (const [k, e] of s.sheets.entries()) {
    const fits = () => e.what.scrollWidth <= e.what.clientWidth;
    shrink(e, LARGE, SMALL, fits);
    if (fits() || s.one * s.groups[k].steps < 2.5 * LARGE) continue;
    e.classList.add("tall");  // room for two lines: what it did, and under it to what
    const others = [...e.children].slice(2).reduce((sum, x) => sum + (x.offsetWidth ? x.offsetWidth + 16 : 0), 0);
    e.what.style.maxWidth = `calc(100% - ${others}px)`;
    shrink(e, LARGE, SMALL, fits);
  }
  document.querySelectorAll("#notes div").forEach(e => { e.style.width = "max-content"; shrink(e, 36, 32, () => e.offsetWidth <= 1112) });
});
</script>"""

DRIVER = r"""
const [,, page, out, width, height, fps, seconds] = process.argv, fs = require("fs");
(async () => {
  const browser = await require("playwright").chromium.launch();
  const p = await browser.newPage({ viewport: { width: +width, height: +height } });
  await p.goto(require("url").pathToFileURL(page).href);
  await p.evaluate(() => window.ready);
  let last, frames = [];
  for (let n = 0; n < fps * seconds; n++) {
    const now = await p.evaluate(t => window.draw(t), n / fps);
    if (now === last) { frames.at(-1).ticks++; continue }  // nothing moved: hold the frame before
    last = now;
    const file = String(n).padStart(4, "0") + ".png";
    await p.screenshot({ path: `${out}/${file}` });
    frames.push({ file, ticks: 1 });
  }
  await p.evaluate(() => document.querySelector("#corners").remove());
  await p.screenshot({ path: `${out}/still.png`, omitBackground: true });
  await browser.close();
  // ffmpeg times the last picture only when it is named again
  fs.writeFileSync(`${out}/frames.txt`, frames.map(f => `file ${f.file}\nduration ${f.ticks / fps}\n`).join("") + `file ${frames.at(-1).file}\n`);
})().catch(e => { console.error(e); process.exit(1) });
"""


def see_through(gif):
    """Make the corner colour transparent in the first frame. Later frames only paint what changed, which never is a corner.
    ffmpeg can do this too, but then it stores every frame whole, and the file is twenty times larger."""
    gif, key = bytearray(gif), bytes.fromhex(CORNER[1:])
    control = gif.index(b"\x21\xf9\x04", 13 + 3 * (2 << (gif[10] & 7)))  # the first frame's settings, after the shared colours
    own = gif[control + 17]  # says whether this frame has colours of its own, which then count instead
    table, size = (control + 18, 2 << (own & 7)) if own & 128 else (13, 2 << (gif[10] & 7))
    nearest = min(range(size), key=lambda n: sum(abs(x - y) for x, y in zip(gif[table + 3 * n:table + 3 * n + 3], key)))
    gif[control + 3] |= 1
    gif[control + 6] = nearest
    return bytes(gif)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("results", help="rows written by benchmark/run.py"), ap.add_argument("--questions", required=True)
    ap.add_argument("--out", default=str(pathlib.Path(__file__).with_name("clip")), help="where to write, without .gif or .png")
    ap.add_argument("--idle", type=int, default=10961, help="tokens of a session that does nothing, as run.py prints it")
    ap.add_argument("--before", default="messy"), ap.add_argument("--after", default="refreshed"), ap.add_argument("--fonts")
    a = ap.parse_args()
    rows = [json.loads(x) for x in pathlib.Path(a.results).read_text("utf-8").splitlines() if x.strip()]
    rows = [r for r in rows if "error" not in r and r["version"] in (a.before, a.after)]
    both = set.intersection(*({r["id"] for r in rows if r["version"] == v} for v in (a.before, a.after)))
    rows = [r for r in rows if r["id"] in both]  # so the averages are over the same questions
    question = {str(q["id"]): q["question"] for q in json.loads(pathlib.Path(a.questions).read_text("utf-8"))}
    pair, saving, typical = choose(rows, a.before, a.after, a.idle)
    q = str(pair[0]["id"])
    run, start, clear, length, fps = 5.5, 1.2, .5, 11, 25
    data = dict(question=question[q], sides=[side(pair[0], "Messy folder", a.idle), side(pair[1], "Same folder, with a map", a.idle)],
                notes=notes(rows, pair, a.before, a.after, a.idle, run), run=run, start=start, clear=clear)
    print(f"Question {q}: {question[q]}\nIt saves {saving:.0%}. The median question saves {typical:.0%}.")
    for r, s in zip(pair, data["sides"]):
        print(f"\n{r['version']}, run {r['rep']}: {s['tokens']:,} tokens, {len(s['sheets'])} steps, {r['answer']}")
        for raw, sheet in zip(r.get("steps") or [], s["sheets"]):  # so a person can check the labels
            print(f"  {sheet['verb']} {sheet['what']} {sheet['rest']}\n      {raw[:150]!r}")
    if not all(r.get("steps") for r in pair):
        print("\nThese rows don't say what each step did, so the sheets are only numbered.")
    node = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True, shell=os.name == "nt").stdout.strip()
    out = pathlib.Path(a.out).resolve()
    with tempfile.TemporaryDirectory(prefix="clip-") as tmp:
        tmp = pathlib.Path(tmp)
        page = PAGE.replace("/*FONTS*/", fonts(a.fonts)).replace("/*CORNER*/", CORNER).replace("/*DATA*/", json.dumps(data).replace("<", "\\u003c"))
        (tmp / "clip.html").write_text(page, "utf-8"), (tmp / "drive.js").write_text(DRIVER, "utf-8")
        paths = os.pathsep.join(x for x in (os.environ.get("NODE_PATH"), node) if x)
        subprocess.run(["node", tmp / "drive.js", tmp / "clip.html", tmp, *map(str, SIZE), str(fps), str(length)], check=True, env={**os.environ, "NODE_PATH": paths})
        # No dithering: the colours are flat, and speckle would triple the size
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-i", tmp / "frames.txt", "-fps_mode", "vfr", "-filter_complex",
                        "split[a][b];[a]palettegen=reserve_transparent=0[p];[b][p]paletteuse=dither=none:diff_mode=rectangle",
                        "-loop", "0", out.with_suffix(".gif")], check=True)
        out.with_suffix(".gif").write_bytes(see_through(out.with_suffix(".gif").read_bytes()))
        out.with_suffix(".png").write_bytes((tmp / "still.png").read_bytes())
    print(f"\n{out.with_suffix('.gif')}: {out.with_suffix('.gif').stat().st_size / 1e6:.2f} MB, {length} seconds")


if __name__ == "__main__":
    main()
