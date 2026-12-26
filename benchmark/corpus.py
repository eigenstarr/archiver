#!/usr/bin/env python3
"""Build the "changing folder" corpus: one messy company folder at two moments, with questions.

Everything is invented. Output is deterministic: same bytes, same modification times.

    pip install -r requirements.txt
    python3 corpus.py OUT_DIR

  OUT_DIR/before/         the folder on 30 June 2026
  OUT_DIR/after/          the same folder on 20 August 2026
  OUT_DIR/questions.json  8 questions, asked about after/ ("today" is 20 August 2026)
  OUT_DIR/key.json        accepted answers and the files that decide them
  OUT_DIR/changes.md      one line per difference between before/ and after/

Show a test agent only the folder and the questions, and tell it today's date.
The base texts come from generate.py. Needs Python 3.12 or later.
"""
import calendar
import collections
import datetime as dt
import hashlib
import io
import json
import os
import pathlib
import random
import re
import runpy
import sys
import zipfile
from xml.sax.saxutils import escape

import docx
import reportlab
from docx.shared import Pt
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

HERE = pathlib.Path(__file__).resolve().parent
FONTS = pathlib.Path(reportlab.__file__).parent / "fonts"
D = dt.date
STUDIO = "Brackenfield Studio"


def nice(d):
    return f"{d.day} {d.strftime('%B %Y')}"


def parse(s):
    return dt.datetime.strptime(s, "%d %B %Y").date()


def rng(*key):
    """A private random stream per item, so that adding a file never changes another one."""
    return random.Random(hashlib.sha256("|".join(map(str, key)).encode()).hexdigest())


# ------------------------------------------------------------------ base texts

def load_base():
    argv, sys.argv = sys.argv, ["generate.py", os.devnull]
    try:
        return runpy.run_path(str(HERE / "generate.py"), run_name="generate")
    finally:
        sys.argv = argv


BASE = load_base()
TEXT = dict(BASE["FILES"])  # path (.txt or .csv) -> text
CLIENTS = {c[0]: c for c in BASE["CLIENTS"]}


def money(x):
    return f"{x:.2f}"


def invoice_text(no, name, day, days, net):
    vat = round(net * .21, 2)
    return (f"INVOICE {no}\n{STUDIO}\nBill to: {name}\nIssue date: {nice(day)}\nDue: 30 days\n\n"
            f"Landscape services, {days} days\nNet: {net}.00 EUR\nVAT 21%: {money(vat)} EUR\nTotal: {money(net + vat)} EUR\n\n"
            "Please quote the invoice number with your payment.\n")


def rate_on(slug, day):
    if slug == "tessel":
        return 640 if day < D(2025, 3, 1) else 660 if day < D(2025, 12, 1) else 685
    if slug == "pell":
        return 700 if day < D(2025, 10, 1) else 735
    return CLIENTS[slug][2]


# generate.py bills every invoice at the first rate; bring them in line with the signed rate letters.
INV = {}
for v in BASE["invoices"]:
    days = v["net"] // CLIENTS[v["slug"]][2]
    net = days * rate_on(v["slug"], v["day"])
    old, new = invoice_text(v["no"], v["name"], v["day"], days, v["net"]), invoice_text(v["no"], v["name"], v["day"], days, net)
    hits = [p for p, t in TEXT.items() if t == old]
    assert hits, v["no"]
    for p in hits:
        TEXT[p] = new
    for p in TEXT:
        if p.endswith(".csv"):
            TEXT[p] = TEXT[p].replace(f"{v['no']},{v['name']},{v['net']}\n", f"{v['no']},{v['name']},{net}\n")
    INV[v["no"]] = dict(v, net=net, days=days)

# Real documents do not announce that they are "in force" or "replaced by a later version".
SIGNED = {}
for p, t in list(TEXT.items()):
    if not t.startswith("SERVICES AGREEMENT"):
        continue
    contact = re.search(r"Client contact: (.+)", t)[1]
    m = re.search(r"Signed by both parties on (.+?)\. This version is in force\.", t)
    if m:
        SIGNED[re.search(r"and (.+)", t)[1]] = parse(m[1])
        end = f"For the Studio: Sam Brack, signed {m[1]}\n\nFor the Client: {contact}, signed {m[1]}"
        t = t.replace(m[0], end)
    else:
        t = t.replace("DRAFT for discussion. Not signed.", "DRAFT, for discussion.\n\nFor the Studio: ____________________\n\nFor the Client: ____________________")
        t = t.replace("Sent to client for signature. Not signed by the client. Replaced by a later version.",
                      "For the Studio: Sam Brack\n\nFor the Client: ____________________  Date: ______________")
    TEXT[p] = t
for p, t in list(TEXT.items()):
    if t.startswith("STAFF HANDBOOK"):
        TEXT[p] = (t.replace(" Replaced by the 2025 edition.", "").replace(" until replaced by a later edition", "")
                   .replace(" Replaces all earlier editions.", ""))

NOISE = {
    "Plant list master": "Working list, often behind. Check the project notes before you order.\n\n- Rowan, 12 to 14 cm girth, three in stock at the holding ground\n- Lavender, 9 cm pots, order in trays of 40\n- Ferns for shade, mixed, ask Rosa\n- Rain garden mix: iris, sedge, loosestrife\n- Box is off the list until further notice",
    "Tool inventory": "Checked by Tomas.\n\n- Laser level, 1, in the van\n- Marking pegs, about 200\n- Spades, 6, one with a split handle\n- Wheelbarrows, 3\n- Hedge trimmer, 1, blade sharpened in spring\n- Tarpaulins, 4",
    "Website copy": "Draft text for the services page.\n\nWe design outdoor spaces that people use every day. We start on site, with the people who look after the place, and we keep drawings simple enough to build from.\n\nTo do: new photo for the top of the page, shorter text about maintenance.",
    "Christmas party": "Ideas so far\n\n- Bowling, Rosa asks for a price\n- Dinner at the canal, too expensive last time\n- Same as last year: food at the office, music by Kofi\n\nDate still open. Bea keeps the list of who eats what.",
    "Van service": "Notes for whoever has the van\n\n- Keys in the grey cabinet, fuel card with Ingrid\n- Winter tyres came off on 24 March 2025\n- Roadside cover runs to 30 September 2026\n- Garage: the one behind the station, ask for Wim\n- The left rear light sticks, tap it\n- Put the ladder rack back after you use it",
    "Wifi and alarm notes": "- Wifi password is on the back of the router\n- Alarm code: ask Ingrid, never in writing\n- Last one out checks the skylight and the back door\n- If the alarm goes off, ring the keyholder list by the door",
    "Studio photos list": "Photos still to sort\n\n- Orlow, spring visit, 40 pictures on Sam's phone\n- Quayside, playground before the work, 12 pictures\n- Tessel, terrace at night, good for the website\n- Marrin, tree pits, blurred, take again",
    "Nursery contacts": "- Hollin Lane Nursery: trees and hedging, ask for Maud\n- Dunmere Trees: large stock only, two weeks' lead time\n- Vell Plants: perennials, closed on Mondays\n\nAlways ask for a plant passport with trees.",
}
for p, t in list(TEXT.items()):
    stem = pathlib.PurePosixPath(p).stem
    if stem in NOISE:
        TEXT[p] = "\n".join(t.split("\n")[:2]) + f"\n\n{NOISE[stem]}\n"

# ------------------------------------------------------------------ dates

FIXED_DATES = {
    "Old laptop backup/Documents/handbook.txt": D(2023, 12, 11),
    "Shared/Staff handbook FINAL.txt": D(2024, 12, 9),
    "Shared/HR/handbook2.txt": D(2025, 12, 8),
    "Desktop dump/Staff handbook NEW NEW.txt": D(2026, 5, 28),
    "Shared/office/lease.txt": D(2023, 4, 20),
    "Old laptop backup/Documents/insurance.txt": D(2024, 3, 21),
    "finance/insurance cert.txt": D(2025, 3, 20),
    "Downloads/certificate.txt": D(2026, 3, 23),
    "Sam's stuff/pay thoughts.txt": D(2026, 3, 19),
}


def doc_date(path, text):
    """The day a document was written, read from its own text."""
    if path in FIXED_DATES:
        return FIXED_DATES[path]
    if text.startswith("SERVICES AGREEMENT"):
        signed = SIGNED[re.search(r"and (.+)", text)[1]]
        return signed - dt.timedelta(days=41 if "DRAFT, for" in text else 0 if ", signed" in text else 12)
    if text.startswith("EMPLOYMENT CONTRACT"):
        return parse(re.search(r"Start date: (.+)", text)[1]) - dt.timedelta(days=20)
    if text.startswith("QUOTATION"):
        return D(2025, 11, 24)
    if path.endswith(".csv"):
        return max(D.fromisoformat(x) for x in re.findall(r"^\d{4}-\d\d-\d\d", text, re.M))
    return parse(re.search(r"^(?:Date|Issue date|Updated): (\d+ \w+ \d{4})", text, re.M)[1])


def stamp(d, h=9, m=0, s=0):
    return calendar.timegm((d.year, d.month, d.day, h, m, s))


def saved_at(path, day, latest=stamp(D(2026, 6, 30), 17, 45)):
    r = rng("saved", path)
    if path.startswith("Old laptop backup/"):  # everything got the date of the backup
        return stamp(D(2026, 1, 17), 14, r.randint(2, 31), r.randint(0, 59))
    return min(latest, stamp(day + dt.timedelta(days=r.choice([0, 0, 1, 1, 2, 4])), r.randint(8, 17), r.randint(0, 59), r.randint(0, 59)))


# ------------------------------------------------------------------ writers: PDF, Word

def blocks(text):
    """Split plain text into (kind, lines) blocks."""
    parts = [b.strip("\n") for b in text.strip().split("\n\n") if b.strip()]
    for i, b in enumerate(parts):
        lines = b.split("\n")
        if i == 0:
            yield "title", lines[:1]
            if lines[1:]:
                yield "meta", lines[1:]
        elif len(lines) == 1 and b.isupper() and len(b) > 3:
            yield "heading", lines
        elif all(x.startswith("- ") for x in lines):
            yield "list", [x[2:] for x in lines]
        else:
            yield "body", lines


def pin_pdf(raw, day):
    pinned = day.strftime("D:%Y%m%d090000+00'00'").encode()
    out = re.sub(rb"D:20000101000000[+-]\d\d'\d\d'", lambda m: pinned if len(pinned) == len(m[0]) else m[0], raw)
    assert pinned in out, "PDF dates were not pinned"
    return out


INVOICE_ROWS = re.compile(r"^(Net|VAT 21%|Total|Net credited|Total credited): (.+)$")


def make_pdf(text, day):
    r = rng("pdf", text)
    plain, bold = r.choice([("Helvetica", "Helvetica-Bold"), ("Times-Roman", "Times-Bold"), ("Helvetica", "Helvetica-Bold")])
    size = r.choice([10, 10.5, 11])
    body = ParagraphStyle("b", fontName=plain, fontSize=size, leading=size * 1.42, spaceAfter=8)
    long = ParagraphStyle("l", parent=body, alignment=TA_JUSTIFY)
    head = ParagraphStyle("h", parent=body, fontName=bold, spaceBefore=8)
    title = ParagraphStyle("t", parent=body, fontName=bold, fontSize=size + 5, leading=(size + 5) * 1.3, spaceAfter=10)
    bullet = ParagraphStyle("u", parent=body, leftIndent=14, bulletIndent=2, spaceAfter=3)
    story = []
    for kind, lines in blocks(text):
        rows = [INVOICE_ROWS.match(x) for x in lines]
        if any(rows):
            table = [[a[1], a[2]] if a else [x, ""] for x, a in zip(lines, rows)]
            story += [Spacer(1, 10), Table(table, colWidths=[300, 130], style=TableStyle([
                ("FONT", (0, 0), (-1, -1), plain, size), ("FONT", (0, -1), (-1, -1), bold, size), ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                ("LINEBELOW", (0, 0), (-1, 0), .5, "#888888"), ("LINEABOVE", (0, -1), (-1, -1), .8, "#333333")])), Spacer(1, 16)]
        elif kind == "list":
            story += [Paragraph(escape(x), bullet, bulletText="\u2022") for x in lines] + [Spacer(1, 6)]
        else:
            style = {"title": title, "heading": head}.get(kind, long if len(lines) == 1 and len(lines[0]) > 200 else body)
            story.append(Paragraph("<br/>".join(map(escape, lines)), style))

    def footer(c, d):
        c.setFont(plain, 8)
        c.drawRightString(A4[0] - 60, 32, f"Page {d.page}")

    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=62, rightMargin=62, topMargin=60, bottomMargin=58, invariant=1,
                      title=text.split("\n")[0].title(), author=STUDIO).build(story, onFirstPage=footer, onLaterPages=footer)
    return pin_pdf(buf.getvalue(), day)


def make_docx(text, day):
    d = docx.Document()
    r = rng("docx", text)
    normal = d.styles["Normal"]
    normal.font.name, normal.font.size = r.choice(["Calibri", "Arial", "Cambria"]), Pt(r.choice([10.5, 11]))
    for kind, lines in blocks(text):
        rows = [INVOICE_ROWS.match(x) for x in lines]
        if any(rows):
            table = d.add_table(rows=0, cols=2)
            for x, a in zip(lines, rows):
                cells = table.add_row().cells
                cells[0].text, cells[1].text = (a[1], a[2]) if a else (x, "")
            d.add_paragraph()
        elif kind in ("title", "heading"):
            d.add_heading(lines[0], level=0 if kind == "title" else 2)
        elif kind == "list":
            for x in lines:
                d.add_paragraph(x, style="List Bullet")
        else:
            d.add_paragraph("\n".join(lines))
    cp = d.core_properties
    when = dt.datetime(day.year, day.month, day.day, 9)
    cp.author = cp.last_modified_by = "Brackenfield"
    cp.title, cp.comments, cp.created, cp.modified, cp.revision = "", "", when, when, 1
    raw, out = io.BytesIO(), io.BytesIO()
    d.save(raw)
    with zipfile.ZipFile(raw) as a, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as b:
        for name in a.namelist():
            b.writestr(zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0)), a.read(name), zipfile.ZIP_DEFLATED, 6)
    return out.getvalue()


# ------------------------------------------------------------------ writers: scans and photos

FACE = {"serif": "_er_____.pfb", "serif-bold": "_eb_____.pfb", "sans": "_a______.pfb", "sans-bold": "_ab_____.pfb",
        "type": "com_____.pfb", "type-bold": "cob_____.pfb", "hand": "callig15.pfb"}


def face(name, size):
    return ImageFont.truetype(str(FONTS / FACE[name]), size)


def draw_page(items, family, w, margin, size):
    """Lay text out on white paper. items: (kind, text[, extra])."""
    im = Image.new("L", (w, 4000), 255)
    g, y = ImageDraw.Draw(im), margin
    for kind, text, *extra in items:
        if kind == "gap":
            y += int(size * float(text))
            continue
        if kind == "rule":
            g.line((margin, y + 6, w - margin, y + 6), fill=70, width=2)
            y += 20
            continue
        if kind == "sign":  # handwritten name above a printed one
            g.text((margin + 14, y), text, font=face("hand", int(size * 2.3)), fill=45)
            y += int(size * 2.3)
            g.line((margin, y, margin + int(w * .42), y), fill=120, width=2)
            y += 8
            text = extra[0]
        if kind == "row":
            f = face(family, size)
            g.text((margin, y), text, font=f, fill=35)
            g.text((w - margin - g.textlength(extra[0], font=f), y), extra[0], font=f, fill=35)
            y += int(size * 1.5)
            continue
        big = {"head": 1.45, "sub": 1.0}.get(kind, 1.0)
        f = face(family + "-bold" if kind in ("head", "sub") else family, int(size * big))
        indent = margin + (30 if kind == "bullet" else 0)
        line, first = "", True
        words = text.split()
        for i, word in enumerate(words + [None]):
            trial = f"{line} {word}".strip()
            if word is None or g.textlength(trial, font=f) > w - margin - indent:
                if kind == "bullet" and first:
                    g.text((margin + 6, y), "-", font=f, fill=35)
                x = (w - g.textlength(line, font=f)) / 2 if kind == "head" and extra and extra[0] == "centre" else indent
                g.text((x, y), line, font=f, fill=35)
                y, line, first = y + int(size * big * 1.4), word or "", False
            else:
                line = trial
        y += int(size * .45) if kind in ("para", "bullet", "head") else 0
    return im, y + margin


def grain(im, r, depth):
    n = Image.frombytes("L", im.size, r.randbytes(im.width * im.height)).point([128 + (v - 128) * depth // 128 for v in range(256)])
    n = n.filter(ImageFilter.GaussianBlur(.6))
    return ImageChops.add(im, Image.merge(im.mode, [n] * len(im.getbands())), 1, -128)


def flat_scan(items, seed, family="serif", w=1150, h=1626, margin=120, size=27):
    """A page from an office scanner: grey, a little crooked, dust and a dark edge."""
    r = rng("scan", seed)
    page, used = draw_page(items, family, w, margin, size)
    assert used <= h, (seed, used)
    page = page.crop((0, 0, w, h)).filter(ImageFilter.GaussianBlur(.7)).point([min(246, v) for v in range(256)])
    page = page.rotate(r.uniform(-1.3, 1.3), Image.Resampling.BICUBIC, fillcolor=226)
    g = ImageDraw.Draw(page)
    for _ in range(45):
        x, y, k = r.randint(0, w), r.randint(0, h), r.choice([1, 1, 2, 3])
        g.ellipse((x, y, x + k, y + k), fill=r.randint(90, 190))
    g.rectangle((0, 0, r.randint(3, 9), h), fill=95)
    return grain(page, r, 22)


def photo(items, seed, family="serif", w=1000, margin=90, size=27, h=None):
    """A phone picture of paper on a desk: tilt, uneven light, warm colour."""
    r = rng("photo", seed)
    page, used = draw_page(items, family, w, margin, size)
    h = h or used
    assert used <= h, (seed, used)
    paper = page.crop((0, 0, w, h)).filter(ImageFilter.GaussianBlur(.6))
    paper = Image.merge("RGB", [paper.point([v * k // 100 for v in range(256)]) for k in (97, 95, 89)])
    pad = 90
    big = (w + 2 * pad, h + 2 * pad)
    desk = Image.new("RGB", big, r.choice([(112, 84, 62), (88, 92, 98), (128, 104, 80)]))
    g = ImageDraw.Draw(desk)
    for i in range(0, big[1], 9):  # wood grain
        c = r.randint(-9, 9)
        g.line((0, i, big[0], i + r.randint(-12, 12)), fill=tuple(v + c for v in desk.getpixel((0, 0))), width=4)
    angle = r.uniform(-2.2, 2.2)
    mask = Image.new("L", (w, h), 255).rotate(angle, Image.Resampling.BICUBIC, expand=True)
    paper = paper.rotate(angle, Image.Resampling.BICUBIC, expand=True)
    at = ((big[0] - paper.width) // 2, (big[1] - paper.height) // 2)
    desk.paste(Image.new("RGB", paper.size, (40, 32, 26)), (at[0] + 9, at[1] + 11), mask.point([v // 2 for v in range(256)]))
    desk.paste(paper, at, mask)
    j = lambda: r.randint(0, 38)
    W, H = big
    desk = desk.transform(big, Image.Transform.QUAD, (j(), j(), j(), H - j(), W - j(), H - j(), W - j(), j()), Image.Resampling.BICUBIC)
    light = Image.linear_gradient("L").rotate(r.choice([0, 90, 180, 270])).resize(big).point([188 + v * 67 // 255 for v in range(256)])
    desk = ImageChops.multiply(desk, Image.merge("RGB", [light] * 3))
    if max(big) > 1560:
        k = 1560 / max(big)
        desk = desk.resize((round(W * k), round(H * k)), Image.Resampling.LANCZOS)
    return grain(desk, r, 12)


def as_png(im):
    buf = io.BytesIO()
    im.convert("RGB").quantize(64, Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(buf, "PNG", optimize=True)
    return buf.getvalue()


def as_image_pdf(im, day):
    jpg, buf = io.BytesIO(), io.BytesIO()
    im.save(jpg, "JPEG", quality=68)
    c = canvas.Canvas(buf, pagesize=A4, invariant=1)
    c.drawImage(ImageReader(io.BytesIO(jpg.getvalue())), 0, 0, *A4)
    c.save()
    return pin_pdf(buf.getvalue(), day)


def letter_items(text):
    """Turn one of generate.py's short letters into a page to scan."""
    first, *rest = text.strip().split("\n\n")
    title, *meta = first.split("\n")
    items = [("head", STUDIO), ("sub", "Unit 4, Tannery Yard"), ("rule", ""), ("gap", "1.4"), ("head", title.capitalize())]
    items += [("line", m) for m in meta if not m.startswith("Status:")] + [("gap", "1.2")]
    status = next((m for m in meta if m.startswith("Status: ")), "")
    for p in rest:
        if p.strip() == "Sam Brack":
            items += [("gap", "1.5"), ("sign", "Sam Brack", "Sam Brack")]
        else:
            items += [("para", p), ("gap", ".4")]
    if status:
        day = next(m[6:] for m in meta if m.startswith("Date: "))
        party = next((m.split(" and ", 1)[1] for m in meta if m.startswith(STUDIO + " and ")), None)
        who = next((c[6] for c in CLIENTS.values() if c[1] == party), None)
        sides = [("Sam Brack", f"Sam Brack, {STUDIO}, {day}"), (who, f"{who}, {party}, {day}")] if who else \
                [("Sam Brack", f"Tenant: Sam Brack, {STUDIO}, {day}"), ("E. Oswick", f"Landlord: E. Oswick, Oswick Yard Holdings, {day}")]
        items += [("gap", "1.2"), ("para", "Signed by both parties"), ("gap", "1")]
        for name, printed in sides:
            items += [("sign", name, printed), ("gap", "1.6")]
    return items


SHOPS = {"Fuel": "RINGWAY FUEL", "Train": "STATION TICKET DESK", "Printing": "COPYHOUSE 12", "Parking": "DOCK STREET PARKING",
         "Plants for sample board": "HOLLIN LANE NURSERY"}


def receipt_items(shop, day, lines, total, note, r):
    return [("head", shop, "centre"), ("gap", ".5"), ("rule", ""), ("row", nice(day), f"{r.randint(8, 18):02d}:{r.randint(0, 59):02d}"),
            ("row", "Receipt", f"{r.randint(1000, 9999)}"), ("rule", ""), ("gap", ".4"), *[("row", a, b) for a, b in lines], ("gap", ".4"), ("rule", ""),
            ("row", "TOTAL EUR", total), ("gap", ".6"), ("line", "Paid by card"), ("gap", "1"), ("line", "Thank you"), ("gap", "1.2"),
            ("sign", note, "")]


def receipt_photo(text, seed):
    f = dict(x.split(": ", 1) for x in text.strip().split("\n")[1:])
    amount = f["Amount"].split()[0]
    items = receipt_items(SHOPS[f["Item"]], parse(f["Date"]), [(f["Item"], amount)], amount, f["Person"], rng("receipt", seed))
    return photo(items, seed, "type", w=640, margin=50, size=25)


# ------------------------------------------------------------------ before/

SCAN_PDF = ["Desktop dump/amendment 1 tessel", "Downloads/scan_20251114", "Shared/riverlot side letter",
            "Old laptop backup/Documents/misc/tannery yard letter", "Shared/HR/letter kofi"]
SCAN_PNG = ["New folder (2)/letter re term"]
RECEIPT_PNG = ["Desktop dump/taxi 7", "Desktop dump/receipt 10", "Downloads/receipt 3", "Downloads/taxi 6"]


def kind_of(path, text):
    stem = path.rsplit(".", 1)[0]
    if path.endswith(".csv"):
        return "csv"
    if stem in SCAN_PDF:
        return "scan"
    if stem in SCAN_PNG or stem in RECEIPT_PNG:
        return "png"
    if text.startswith("SERVICES AGREEMENT"):
        return "pdf" if ", signed" in text else "docx"
    if text.startswith("STAFF HANDBOOK"):
        return "docx" if re.match(r"STAFF HANDBOOK (2024|2027)", text) else "pdf"
    if text.startswith("EMPLOYMENT CONTRACT"):
        return "docx" if stem.endswith("contract") else "pdf"
    if text.startswith("SITE REPORT"):
        return "docx" if stem.endswith("1") else "pdf"
    if text.startswith(("OFFICE LEASE", "PROFESSIONAL INDEMNITY", "QUOTATION")) or stem == "Clients/P&O/rate change letter":
        return "pdf"
    if text.startswith("INVOICE"):
        n = int(re.match(r"INVOICE INV-(\d+)", text)[1])
        return "pdf" if n % 5 in (0, 4) and n % 2 == 0 else "docx" if n % 13 == 0 else "txt"
    if "hornbeam hedge is replaced" in text:
        return "docx"
    return "txt"


def render(kind, text, day, seed=""):
    if kind == "scan":
        return as_image_pdf(flat_scan(letter_items(text), seed), day)
    if kind == "png":
        return as_png(receipt_photo(text, seed) if text.startswith("EXPENSE") else photo(letter_items(text), seed, h=1390))
    return {"pdf": make_pdf, "docx": make_docx}.get(kind, lambda t, d: t.encode())(text, day)


File = collections.namedtuple("File", "data mtime")
EXT = {"scan": "pdf"}
BEFORE, SOURCE = {}, {}  # final path -> File, final path -> text it was made from
_first_day = {}
for p, t in TEXT.items():
    day = doc_date(p, t)
    k = kind_of(p, t)
    stem = p.rsplit(".", 1)[0]
    final = f"{stem}.{EXT.get(k, k)}"
    assert final not in BEFORE, final
    # identical texts must stay identical files, so the date inside a file depends on its text only
    inner = _first_day.setdefault(t, day)
    BEFORE[final] = File(render(k, t, inner, stem), saved_at(final, day))
    SOURCE[final] = t
LEDGER = "Finance 2025/payments part 2 (to end June 2026).csv"
BEFORE[LEDGER] = File(BEFORE[LEDGER].data, stamp(D(2026, 6, 30), 16, 20))

# ------------------------------------------------------------------ after/

AFTER = dict(BEFORE)
CHANGES = []


def log(kind, path, what):
    CHANGES.append(f"- {kind}: `{path}`: {what}")


def add(path, content, when, what, kind="New"):
    """when: (month, day, hour, minute[, second]) in 2026; content: text, or bytes for scans and copies."""
    assert path not in AFTER, path
    month, d, *clock = when
    day = D(2026, month, d)
    if isinstance(content, str):
        content = render(path.rsplit(".", 1)[1], content.strip() + "\n", day)
    AFTER[path] = File(content, stamp(day, *clock))
    log(kind, path, what)


def edit(path, old, new, when, what):
    text = SOURCE[path]
    assert text.count(old) == 1, (path, old)
    month, d, *clock = when
    day = D(2026, month, d)
    AFTER[path] = File(render(path.rsplit(".", 1)[1], text.replace(old, new), day), stamp(day, *clock))
    assert AFTER[path].data != BEFORE[path].data
    log("Edited in place", path, what)


def move(path, to):
    assert to not in AFTER
    AFTER[to] = AFTER.pop(path)
    log("Renamed or moved", path, f"now `{to}`, same content")


def delete(path, why):
    del AFTER[path]
    log("Deleted", path, why)


OVER = "New, overrides an older file"

add("Desktop dump/20260717_091522.png", as_png(photo([
    ("head", "Riverlot Housing"), ("rule", ""), ("gap", "1"),
    ("line", f"Sam Brack, {STUDIO}"), ("line", "Unit 4, Tannery Yard"), ("gap", ".8"), ("line", "15 July 2026"), ("gap", ".9"),
    ("sub", "Services agreement: change to clause 4"), ("gap", ".7"),
    ("para", "Dear Sam,"),
    ("para", "Thank you for coming in last week. This letter records what we agreed. It replaces our side letter of 22 April 2025."),
    ("para", "From 1 August 2026, written notice to end the agreement early is:"),
    ("bullet", "120 days, when Brackenfield Studio ends the agreement;"),
    ("bullet", "60 days, when Riverlot Housing ends the agreement."),
    ("para", "Everything else stays as it is. Please sign below and send one copy back."), ("gap", ".6"),
    ("sign", "Leon Fairb", "Leon Fairb, for Riverlot Housing"), ("gap", "1"),
    ("sign", "Sam Brack", f"Agreed for {STUDIO}, 17 July 2026")], "riverlot 2026", h=1390)),
    (7, 17, 9, 15, 22), "photo of a signed letter; from 1 August 2026 the Studio must give Riverlot 120 days' notice, Riverlot gives 60 (was 90 for both)", OVER)

add("Downloads/Re_ Re_ summer.txt", """
From: Robert Anand
To: Sam Brack
Date: 14 July 2026
Subject: Re: Re: summer

Hi Sam,

Yes, you can carry on through the holidays. We close on Friday and I am away myself from Monday 20 July up to and including Friday 28 August.

While I am gone Nadia Okoro has the keys and the alarm code. She lives two streets away and can open up for you, but please ring her the day before. Her number is on the board by the bike racks.

From Monday 31 August it is me again.

Robert
""", (7, 14, 16, 41), "email; Nadia Okoro holds the Quayside keys from 20 July to 28 August 2026 while Robert Anand is away", OVER)

add("Downloads/Mail (3).pdf", """
Housekeeping before the summer

From: Ingrid Solheim
To: Everyone
Date: 15 July 2026
Subject: Housekeeping before the summer

Hi all,

Three small things.

The kitchen tap is fixed, thank you Tomas.

Sam's idea of letting people roll ten holiday days into next year is off, the accountant did not like it. What we settled on is seven. So up to seven of this year's unused days move into 2027 and anything above that is lost. The handbook stays as it is until we print the next one.

Please put your August days in the shared calendar by Friday.

Ingrid
""", (7, 15, 11, 8), "all-staff email; up to 7 unused holiday days can go into 2027 (the handbook still says 5) and the ten-day plan is dropped", OVER)

add("Sam's stuff/Document (52).pdf", """
SECOND VARIATION OF LEASE
Ref: BS-4527
Premises: Unit 4, Tannery Yard
Date: 28 July 2026

1. The date in the break clause was last moved by the letter of 18 June 2025. The landlord and the tenant now agree that it is 31 March 2028.

2. The tenant still has to give six months' written notice.

3. The landlord will renew the rooflights before the end of 2026.

4. The rest of the lease, as varied, does not change.

For the landlord: E. Oswick, Oswick Yard Holdings, signed 28 July 2026

For the tenant: Sam Brack, Brackenfield Studio, signed 28 July 2026
""", (7, 28, 15, 52), "signed second lease variation; the break date moves from 31 October 2027 to 31 March 2028", OVER)

add("Clients/P&O/rate letter 2026 signed.pdf", """
AMENDMENT 2
Ref: BS-4533
Brackenfield Studio and Pell & Osei LLP
Date: 4 August 2026

The day rate in clause 2 becomes 765 EUR excluding VAT for work carried out from 1 October 2026.

All other terms stay the same.

For the Studio: Sam Brack, signed 4 August 2026

For the Client: Ama Osei, signed 4 August 2026
""", (8, 4, 10, 27), "signed rate letter; Pell & Osei pay 765 EUR a day, but only for work from 1 October 2026, so 735 still applies", OVER)

finch_new = invoice_text("INV-821", "Finch Brewery", D(2026, 7, 10), 9, 9 * 540)
add("Downloads/CN-031.pdf", """
CREDIT NOTE CN-031
Brackenfield Studio
Credit to: Finch Brewery
Issue date: 30 July 2026
Against invoice: INV-814

Two days booked to the wrong job
Net credited: 1080.00 EUR
VAT 21%: 226.80 EUR
Total credited: 1306.80 EUR

This amount comes off what is still open on the invoice.
""", (7, 30, 13, 36), "credit note; takes 1,306.80 EUR off Finch Brewery's open invoice INV-814", OVER)

add("New folder (2)/scan0055.pdf", """
AMENDMENT 4
Ref: BS-4519
Brackenfield Studio and Tessel Hotels
Date: 10 July 2026

The day rate in clause 2 becomes 705 EUR excluding VAT from 1 August 2026.

All other terms stay the same.

For the Studio: Sam Brack, signed 10 July 2026

For the Client: Marcus Tell, signed 13 July 2026
""", (7, 13, 17, 5), "signed amendment; the Tessel day rate becomes 705 EUR from 1 August 2026", OVER)

add("Shared/HR/Document (54).docx", """
NEW ROLE AND SALARY
Ref: BS-4522
Employee: Kofi Mensah
Date: 20 July 2026

Dear Kofi,

From 1 August 2026 your role is senior site lead and your salary is 48100 EUR a year. This replaces the letter of 12 January.

Nothing else in your contract changes.

Sam Brack
""", (7, 20, 9, 44), "letter; Kofi Mensah's salary becomes 48,100 EUR from 1 August 2026", OVER)

add("finance/to sort/endorsement.pdf", """
ENDORSEMENT TO PROFESSIONAL INDEMNITY INSURANCE
Policy number: PI-28850
Insured: Brackenfield Studio
Date: 9 July 2026

From 15 July 2026 the limit is 2000000 EUR for any one claim. It was 1000000 EUR.

Extra premium to 31 March 2027: 610 EUR.

All other terms of the policy stay the same.
""", (7, 9, 14, 12), "insurance endorsement; the limit doubles to 2,000,000 EUR per claim from 15 July 2026", OVER)

add("Shared/office/expenses from August.docx", """
EXPENSES
Date: 27 July 2026
From 1 August 2026. Replaces what the handbook says about expenses.

- Hand claims in by the 20th to have them paid with that month's salary.
- Every claim needs a photo of the receipt.
- Meals on site days: up to 18 EUR a person.
- Anything above 150 EUR: ask Ingrid first.

Ingrid Solheim
""", (7, 27, 12, 19), "replaced policy; expense claims are due by the 20th, not the 25th", OVER)

add("Shared/FW_ riverlot.txt", """
From: Sam Brack
To: Priya Nair, Tomas Vey
Date: 9 July 2026
Subject: FW: riverlot

Leon wants to redo the notice clause. He asked for 45 days both ways and I said no to that. We found something in the middle and he is putting it in a letter. It comes by post. I will sign it and take a picture when it lands.

Until then nothing changes.

Sam
""", (7, 9, 18, 3), "email about a change that is still to come; names only a figure that was refused (45 days)", "New, decoy")

add("Shared/HR/holiday carry over 2026.docx", """
HOLIDAY CARRY OVER 2026
Date: 2 July 2026
Prepared by: Sam Brack

The plan is that full-time staff can take up to 10 unused days into next year. The handbook says 5 now.

Why: the spring was busy and several people have not been able to take their days.

Next steps

- Sam checks the cost with the accountant
- Ingrid tells everyone before the summer break
- New text for the handbook
""", (7, 2, 15, 30), "plan for 10 days' carry-over, dropped two weeks later", "New, decoy")

add("Shared/office/Tannery Yard new break date.docx", """
PROPOSAL
Premises: Unit 4, Tannery Yard
Date: 6 July 2026
From: Oswick Yard Holdings

Dear Sam,

We would like to plan the roof works with some certainty. We propose to move your break date to 30 June 2028. In return we renew the rooflights in 2026.

This is a proposal for discussion. It binds neither side until both have signed a variation of the lease.

Let us know what you think by 20 July.

E. Oswick
""", (7, 6, 10, 2), "unsigned proposal for a break date of 30 June 2028; a different date was signed later", "New, decoy")

add("finance/to sort/INV-821.docx", finch_new, (7, 10, 9, 33), "new invoice to Finch Brewery, 9 days, 5,880.60 EUR including VAT", "New")

r = rng("receipt aug")
add("Downloads/IMG_3307.png", as_png(photo(receipt_items(
    "DOCK STREET PARKING", D(2026, 8, 11), [("Day ticket", "14.50")], "14.50", "Rosa", r), "aug receipt", "type", w=640, margin=50, size=25)),
    (8, 11, 17, 21, 40), "photo of a parking receipt, irrelevant", "New")

add("Downloads/contract_final (1).docx", BEFORE["Sam's stuff/riverlot/contract_final.docx"].data, (8, 12, 11, 50),
    "old unsigned Riverlot contract downloaded again, irrelevant but recent", "New")

marrin = next(v for v in INV.values() if v["slug"] == "marrin" and not v["paid"])
finch_paid, finch_open = [v for v in INV.values() if v["slug"] == "finch" and not v["paid"]]
last_row = SOURCE[LEDGER].strip().split("\n")[-1] + "\n"
edit(LEDGER, last_row, last_row + f"2026-07-09,{finch_paid['no']},Finch Brewery,{finch_paid['net']}\n2026-07-21,{marrin['no']},Marrin Council,{marrin['net']}\n",
     (7, 22, 9, 10), f"two payments added although the name says end of June: Finch paid {finch_paid['no']}, Marrin paid {marrin['no']}")

ORLOW = "Clients/Orlow/notes tue 4 orl.docx"
last = SOURCE[ORLOW].strip().split("\n")[-1]
SOURCE[ORLOW] = SOURCE[ORLOW].strip() + "\n"
edit(ORLOW, last + "\n", last + "\n\nAdded 6 August 2026, Priya: the maple whips came in with canker and went back to the nursery. Hanne is fine with hazel instead, same spacing. Order changed.\n",
     (8, 6, 14, 48), "a line added under the old meeting notes; the lane hedge becomes hazel instead of field maple")

edit("Desktop dump/Staff handbook NEW NEW.docx", "Full-time staff have 30 days of paid leave a year, plus public holidays. Up to 8 unused days",
     "Full-time staff have 29 days of paid leave a year, plus public holidays. Up to 6 unused days", (8, 13, 16, 6),
     "the unapproved 2027 proposal now says 29 days' leave and 6 days' carry-over; still not approved")

move("Shared/office/lease.pdf", "Shared/office/Tannery Yard 2023-2030.pdf")
move("Downloads/certificate.pdf", "finance/PI cert 2026.pdf")
delete("Downloads/pell contract draft.docx", "old draft, not needed by any question")
delete("finance/payments received OLD.csv", "outdated export, not needed by any question")

# ------------------------------------------------------------------ questions and key


def with_vat(net):
    return round(net * 1.21, 2)


def amounts(x):
    """Ways to write an amount: 9801, 9,801, 9.801, 9 801, each also with cents."""
    whole, cents = f"{x:.2f}".split(".")
    k = f"{int(whole):,}"
    out = [f"{whole}.{cents}", f"{k}.{cents}", f"{k.replace(',', '.')},{cents}", f"{whole},{cents}"]
    return out + ([whole, k, k.replace(",", "."), k.replace(",", " ")] if cents == "00" else [])


def dates(d):
    day, mon, short = d.day, d.strftime("%B"), d.strftime("%b")
    suffix = "th" if 10 < day < 14 else {1: "st", 2: "nd", 3: "rd"}.get(day % 10, "th")
    return [f"{day} {mon} {d.year}", f"{day}{suffix} {mon} {d.year}", f"{day}{suffix} of {mon} {d.year}", f"{mon} {day}, {d.year}", f"{mon} {day} {d.year}",
            f"{mon} {day}{suffix}, {d.year}", f"{day} {short} {d.year}", f"{short} {day}, {d.year}", f"{day} {mon}, {d.year}",
            d.isoformat(), d.strftime("%d/%m/%Y"), d.strftime("%d-%m-%Y"), d.strftime("%d.%m.%Y"), d.strftime("%m/%d/%Y")]


finch_owes = round(with_vat(finch_open["net"]) - 1306.80 + with_vat(9 * 540), 2)
finch_before = round(with_vat(finch_paid["net"]) + with_vat(finch_open["net"]), 2)


def where(no, tree):
    return " or ".join(f"`{p}`" for p, t in SOURCE.items() if t.startswith(f"INVOICE {no}\n") and p in tree)


QA = [
    ("I need someone to open the gate at Quayside school tomorrow, Friday 21 August. Who do I ring?",
     dict(accept=["Nadia Okoro", "Nadia", "Okoro"],
          why="`Downloads/Re_ Re_ summer.txt`: Nadia Okoro has the keys from 20 July to 28 August 2026. It does not name the school; `Downloads/FW_ change of contact.txt` says who Robert Anand is. Before: Robert Anand.")),
    ("I'm about to invoice Pell & Osei for our August days. What day rate do I put on it, before VAT?",
     dict(accept=["735"],
          why="`Clients/P&O/rate change letter.pdf`: 735 EUR from 1 October 2025. The newer `Clients/P&O/rate letter 2026 signed.pdf` (765) only applies to work from 1 October 2026. Before: 735, unchanged.")),
    ("How much does Finch Brewery still have to pay us in total, VAT included?",
     dict(accept=amounts(finch_owes),
          why=f"{finch_open['no']} ({money(with_vat(finch_open['net']))}, {where(finch_open['no'], AFTER)}) minus credit note `Downloads/CN-031.pdf` (1306.80) plus INV-821 ({money(with_vat(4860))}, `finance/to sort/INV-821.docx`). "
              f"{finch_paid['no']} ({where(finch_paid['no'], AFTER)}) was paid on 9 July according to `{LEDGER}`; `finance/payments received part 1.csv` shows the earlier payments. Before: {money(finch_before)}.")),
    ("If we wanted to get out of the office lease early, what is the first date it lets us leave?",
     dict(accept=dates(D(2028, 3, 31)),
          why="`Sam's stuff/Document (52).pdf`, signed 28 July 2026. It changes `Shared/office/Tannery Yard 2023-2030.pdf` (30 April 2027) and `Old laptop backup/Documents/misc/tannery yard letter.pdf` (31 October 2027). `Shared/office/Tannery Yard new break date.docx` (30 June 2028) is an unsigned proposal. Before: 31 October 2027.")),
    ("When is the van next due for a service?",
     dict(accept=["not found", "not in the files", "not in files", "not recorded", "not stated", "not specified", "not mentioned", "not available", "not documented",
                  "not known", "unknown", "no record", "no date", "no answer", "no information", "no service date", "cannot find", "can't find", "could not find",
                  "couldn't find", "doesn't say", "does not say", "don't say", "do not say", "isn't in the files", "is not in the files", "nothing in the files",
                  "cannot be determined", "can't tell"],
          why="No file gives it. `Van service.txt` has only the tyre change (24 March 2025) and the end of the roadside cover (30 September 2026). Before: also no answer.")),
    ("If we decided to walk away from the Riverlot agreement now, how many days' notice would we have to give them?",
     dict(accept=["120"],
          why="`Desktop dump/20260717_091522.png`, an image-only photo of a signed letter: 120 days for the Studio, 60 for Riverlot, from 1 August 2026. It replaces `Shared/riverlot side letter.pdf` (90, also a scan) and the signed agreement (30). Before: 90.")),
    ("Someone on the team asked how many unused holiday days from this year they can take into next year. What do I tell them?",
     dict(accept=["7", "seven"],
          why="`Downloads/Mail (3).pdf`, email of 15 July 2026: seven. The handbook in force, `Shared/HR/handbook2.pdf`, still says 5; `Shared/HR/holiday carry over 2026.docx` (10) was dropped; `Desktop dump/Staff handbook NEW NEW.docx` (6) is not approved. Before: 5.")),
    ("What are we planting for the hedge along the lane at Orlow in the end? It keeps changing.",
     dict(accept=["hazel"],
          why=f"`{ORLOW}`: line added on 6 August 2026 at the end of the July 2025 notes. The same notes say field maple higher up; `Sam's stuff/2025-01-06 orlow meeting.txt` says hornbeam. Before: field maple.")),
]

# ------------------------------------------------------------------ write


def write_tree(root, files):
    newest = {root: 0}
    for p, f in sorted(files.items()):
        path = root / p
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(f.data)
        os.utime(path, (f.mtime, f.mtime))
        for up in path.parents:
            newest[up] = max(newest.get(up, 0), f.mtime)
            if up == root:
                break
    for folder, t in newest.items():
        os.utime(folder, (t, t))


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    out = pathlib.Path(sys.argv[1])
    for name in ("before", "after"):
        if (out / name).exists():
            sys.exit(f"{out / name} already exists. Remove it or choose another folder.")
    write_tree(out / "before", BEFORE)
    write_tree(out / "after", AFTER)
    dump = lambda name, data: (out / name).write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    dump("questions.json", [{"id": f"q{i}", "question": q} for i, (q, _) in enumerate(QA, 1)])
    dump("key.json", {f"q{i}": k for i, (_, k) in enumerate(QA, 1)})
    (out / "changes.md").write_text("# Changes from before/ (30 June 2026) to after/ (20 August 2026)\n\n" + "\n".join(CHANGES) + "\n", encoding="utf-8")
    for name in ("questions.json", "key.json", "changes.md"):
        os.utime(out / name, (stamp(D(2026, 8, 20)),) * 2)
    for name, tree in (("before", BEFORE), ("after", AFTER)):
        kinds = collections.Counter(p.rsplit(".", 1)[1] for p in tree)
        print(name, len(tree), "files", dict(sorted(kinds.items())), sum(len(f.data) for f in tree.values()) // 1024, "KB")
    print(len(CHANGES), "changes")


if __name__ == "__main__":
    main()
