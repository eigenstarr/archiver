"""Turn short marked-up texts into the kinds of file a family has: PDF, Word, Excel, email, scans, phone photos.

The markup, one block per paragraph:

    @ Firm; address; phone     letterhead (first block)
    # Title     ## Heading     - list item     > line on the right     ^ small print
    a | b | c                  table row; a table whose first row starts with "!" has a header
    ~ Name; printed name       signature     ---  rule     ===  new page

In Word, [-old-]{+new+} is a tracked change.
"""
import calendar
import datetime as dt
import email.message
import email.policy
import email.utils
import hashlib
import importlib.util
import io
import pathlib
import re
import zipfile
from xml.sax.saxutils import escape

import docx
import openpyxl
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor
from openpyxl.comments import Comment
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from PIL import Image, ImageDraw
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import HRFlowable, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

# The scans, photos and pinned dates come from the company folder's generator, one level up.
_spec = importlib.util.spec_from_file_location("company", pathlib.Path(__file__).resolve().parent.parent / "corpus.py")
company = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(company)
D, nice, stamp = dt.date, company.nice, company.stamp


def rng(*key):
    return company.rng("household", *key)


# ------------------------------------------------------------------ markup


def blocks(text):
    """Split a marked-up text into (kind, value) pairs."""
    for b in re.split(r"\n\s*\n", text.strip()):
        lines = [x.strip() for x in b.strip().split("\n")]
        one = lines[0]
        if one.startswith("@ "):
            yield "firm", [x.strip() for x in one[2:].split(";")]
        elif one in ("---", "==="):
            yield {"---": "rule", "===": "page"}[one], None
        elif one.startswith("## "):
            yield "heading", one[3:]
        elif one.startswith("# "):
            yield "title", one[2:]
        elif one.startswith("~ "):
            name, _, printed = one[2:].partition("; ")
            yield "sign", (name, printed or name)
        elif one.startswith("> "):
            yield "right", [x.removeprefix("> ") for x in lines]
        elif one.startswith("^ "):
            yield "small", " ".join(x.removeprefix("^ ") for x in lines)
        elif all(x.startswith("- ") for x in lines):
            yield "list", [x[2:] for x in lines]
        elif all(" |" in x for x in lines):
            yield ("grid" if one.startswith("! ") else "table"), [[c.strip() for c in x.removeprefix("! ").split("|")] for x in lines]
        else:
            yield "body", lines


MARK = re.compile(r"(\[-.*?-\]|\{\+.*?\+\})")


# ------------------------------------------------------------------ PDF


def make_pdf(text, day):
    parts = list(blocks(text))
    firm = parts[0][1][0] if parts[0][0] == "firm" else ""
    r = rng("firm", firm or text)
    plain, bold = r.choice([("Helvetica", "Helvetica-Bold"), ("Helvetica", "Helvetica-Bold"), ("Times-Roman", "Times-Bold")])
    size = r.choice([9.5, 10, 10.5])
    ink = r.choice(["#1f3b57", "#5a1f2e", "#22543d", "#333333", "#6b3f12", "#3d2c66"])
    body = ParagraphStyle("b", fontName=plain, fontSize=size, leading=size * 1.42, spaceAfter=8)
    right = ParagraphStyle("r", parent=body, alignment=TA_RIGHT)
    head = ParagraphStyle("h", parent=body, fontName=bold, spaceBefore=8, spaceAfter=4, keepWithNext=1)
    title = ParagraphStyle("t", parent=body, fontName=bold, fontSize=size + 4, leading=(size + 4) * 1.3, spaceBefore=4, spaceAfter=10)
    bullet = ParagraphStyle("u", parent=body, leftIndent=14, bulletIndent=2, spaceAfter=3)
    small = ParagraphStyle("s", parent=body, fontSize=7.5, leading=10, textColor="#666666")
    brand = ParagraphStyle("f", parent=body, fontName=bold, fontSize=size + 7, leading=(size + 7) * 1.25, textColor=ink, spaceAfter=2, alignment=r.choice([0, 0, 1, 2]))
    under = ParagraphStyle("g", parent=small, alignment=brand.alignment)
    pen = ParagraphStyle("p", parent=body, fontName="Times-Italic", fontSize=size + 6, leading=size + 10, spaceBefore=8, spaceAfter=0, textColor="#203080")
    story = []
    for kind, v in parts:
        if kind == "firm":
            story += [Paragraph(escape(v[0]), brand), Paragraph(escape(" \u00b7 ".join(v[1:])), under), HRFlowable(width="100%", color=ink, thickness=.8, spaceAfter=14)]
        elif kind == "rule":
            story.append(HRFlowable(width="100%", color="#999999", thickness=.5, spaceBefore=4, spaceAfter=8))
        elif kind == "page":
            story.append(PageBreak())
        elif kind == "list":
            story += [Paragraph(escape(x), bullet, bulletText="\u2022") for x in v] + [Spacer(1, 6)]
        elif kind == "sign":
            story += [Paragraph(escape(v[0]), pen), Paragraph(escape(v[1]), body)]
        elif kind in ("table", "grid"):
            wide = max(len(x) for x in v)
            cell = ParagraphStyle("c", parent=body, fontSize=size - (.5 if wide < 5 else 1.5), leading=(size - .5) * 1.25, spaceAfter=0)
            num = ParagraphStyle("n", parent=cell, alignment=TA_RIGHT)
            is_num = lambda s: re.fullmatch(r"[-+\u00a3\u20ac ]*[\d.,]+ ?(p|%|kWh|EUR|\u20ac|CR)?", s) is not None
            rows = [[Paragraph(escape(c), num if j and is_num(c) else cell) for j, c in enumerate(x + [""] * (wide - len(x)))] for x in v]
            share = [min(44, max(11, *(len(x[j]) for x in v if j < len(x)))) for j in range(wide)]  # wide columns for long words
            widths = [471 * n / sum(share) for n in share]
            style = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, -1), .3, "#cccccc"), ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5)]
            style += [("BACKGROUND", (0, 0), (-1, 0), "#ececec")] if kind == "grid" else []
            story += [Table(rows, colWidths=widths, style=TableStyle(style), repeatRows=int(kind == "grid")), Spacer(1, 10)]
        else:
            style = {"title": title, "heading": head, "small": small, "right": right}.get(kind, body)
            story.append(Paragraph("<br/>".join(map(escape, v if isinstance(v, list) else [v])), style))

    def footer(c, d):
        c.setFont(plain, 7.5)
        c.setFillColor("#777777")
        c.drawString(62, 30, firm)
        c.drawRightString(A4[0] - 62, 30, str(d.page))

    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=62, rightMargin=62, topMargin=52, bottomMargin=54, invariant=1,
                      title=r.choice(["", "Document", "Letter", "print", "Microsoft Word - Document1"]), author=firm).build(story, onFirstPage=footer, onLaterPages=footer)
    return company.pin_pdf(buf.getvalue(), day)


# ------------------------------------------------------------------ Word


def tidy_zip(raw, fix=lambda name, data: data):
    """The same archive without the time of writing."""
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(raw)) as a, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as b:
        for name in a.namelist():
            b.writestr(zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0)), fix(name, a.read(name)), zipfile.ZIP_DEFLATED, 6)
    return out.getvalue()


def add_tracked(par, text, who, when, ids):
    """Write text into a paragraph; [-old-] and {+new+} become tracked changes."""
    for bit in MARK.split(text):
        if not bit:
            continue
        run = par.add_run(bit[2:-2] if MARK.fullmatch(bit) else bit)
        if not MARK.fullmatch(bit):
            continue
        gone = bit.startswith("[-")
        wrap = OxmlElement("w:del" if gone else "w:ins")
        for k, v in (("id", str(next(ids))), ("author", who), ("date", when)):
            wrap.set(qn("w:" + k), v)
        run._r.addprevious(wrap)
        wrap.append(run._r)
        if gone:
            for t in run._r.findall(qn("w:t")):
                t.tag = qn("w:delText")
                t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")


def make_docx(text, day, author="Katrin Aldous", header="", footer="", tracked=("", None), comment=None):
    """tracked: (author, day) of the tracked changes. comment: (words it hangs on, author, text, day)."""
    d = docx.Document()
    r = rng("docx", text[:60])
    normal = d.styles["Normal"]
    normal.font.name, normal.font.size = r.choice(["Calibri", "Arial", "Cambria"]), Pt(r.choice([10.5, 11]))
    ids = iter(range(101, 999))
    who, when = tracked[0], f"{tracked[1]}T16:12:00Z" if tracked[1] else ""
    if header:
        d.sections[0].header.paragraphs[0].text = header
    if footer:
        d.sections[0].footer.paragraphs[0].text = footer
    for kind, v in blocks(text):
        if kind == "firm":
            p = d.add_paragraph()
            run = p.add_run(v[0])
            run.bold, run.font.size, run.font.color.rgb = True, Pt(16), RGBColor(0x33, 0x44, 0x55)
            d.add_paragraph(", ".join(v[1:]))
        elif kind in ("title", "heading"):
            add_tracked(d.add_heading("", level=1 if kind == "title" else 2), v, who, when, ids)
        elif kind == "list":
            for x in v:
                add_tracked(d.add_paragraph(style="List Bullet"), x, who, when, ids)
        elif kind in ("table", "grid"):
            table = d.add_table(rows=0, cols=max(map(len, v)), style="Table Grid" if kind == "grid" else None)
            for row in v:
                for cell, x in zip(table.add_row().cells, row):
                    add_tracked(cell.paragraphs[0], x, who, when, ids)
            d.add_paragraph()
        elif kind == "page":
            d.add_page_break()
        elif kind == "sign":
            d.add_paragraph("\n" + v[1])
        elif kind != "rule":
            p = d.add_paragraph()
            if kind == "right":
                p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            add_tracked(p, "\n".join(v) if isinstance(v, list) else v, who, when, ids)
    if comment:
        words, name, note, on = comment
        cells = [p for t in d.tables for row in t.rows for c in row.cells for p in c.paragraphs]
        par = next(p for p in [*d.paragraphs, *cells] if words in "".join(t.text or "" for t in p._p.iter(qn("w:t"), qn("w:delText"))))
        c = d.add_comment(par.runs, text=note, author=name, initials=name[0])
        c._comment_elm.set(qn("w:date"), f"{on}T19:40:00Z")
    cp, moment = d.core_properties, dt.datetime(day.year, day.month, day.day, 9)
    cp.author = cp.last_modified_by = author
    cp.title, cp.comments, cp.created, cp.modified, cp.revision = "", "", moment, moment, 1
    raw = io.BytesIO()
    d.save(raw)
    return tidy_zip(raw.getvalue())


# ------------------------------------------------------------------ Excel


def value_of(sheet, ref, seen=()):
    """Work out a formula cell, because openpyxl saves formulas without the number that Excel would show."""
    v = sheet[ref].value
    if not (isinstance(v, str) and v.startswith("=")):
        return v if isinstance(v, (int, float)) else 0
    assert ref not in seen, ref
    get = lambda x: value_of(sheet, x, (*seen, ref))
    total = lambda m: str(sum(get(c.coordinate) for row in sheet[m[1]] for c in row))
    text = re.sub(r"SUM\(([A-Z]+\d+:[A-Z]+\d+)\)", total, v[1:])
    text = re.sub(r"\b[A-Z]{1,2}\d+\b", lambda m: f"({get(m[0])})", text)
    assert re.fullmatch(r"[\d.+\-*/() e]+", text), v
    return round(eval(text), 6)


def make_xlsx(sheets, day, author="Katrin Aldous", notes={}):
    """sheets: {name: rows}; a cell is a value, a formula, or (value, number format). notes: {(sheet, cell): (author, text)}."""
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    shown = {}
    for n, (name, rows) in enumerate(sheets.items(), 1):
        ws = wb.create_sheet(name)
        for i, row in enumerate(rows, 1):
            for j, v in enumerate(row, 1):
                if v is None:
                    continue
                fmt = None
                if isinstance(v, tuple):
                    v, fmt = v
                c = ws.cell(i, j, v)
                if isinstance(v, dt.date):
                    c.number_format = fmt or "dd/mm/yyyy"
                elif isinstance(v, float) or isinstance(v, str) and v.startswith("="):
                    c.number_format = fmt or "#,##0.00"
                elif fmt:
                    c.number_format = fmt
                if row and i == 1 or j == 1 and str(row[0]).lower().startswith(("total", "left over", "summe")):
                    c.font = Font(bold=True)
                if i == 1:
                    c.fill = PatternFill("solid", fgColor="DDE6EE")
        for j in range(1, ws.max_column + 1):
            longest = max((len(str(c.value)) for c in ws[get_column_letter(j)] if c.value is not None and not str(c.value).startswith("=")), default=8)
            ws.column_dimensions[get_column_letter(j)].width = min(46, max(9, longest + 2))
        ws.freeze_panes = "B2"
        shown[f"xl/worksheets/sheet{n}.xml"] = {c.coordinate: value_of(ws, c.coordinate) for row in ws for c in row if isinstance(c.value, str) and c.value.startswith("=")}
    for (sheet, ref), (who, text) in notes.items():
        wb[sheet][ref].comment = Comment(text, who, height=90, width=220)
    wb.properties.creator = wb.properties.lastModifiedBy = author
    raw = io.BytesIO()
    wb.save(raw)
    moment = f"{day}T18:30:00Z".encode()

    def fix(name, data):
        if name == "docProps/core.xml":
            return re.sub(rb"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", moment, data)
        for ref, v in shown.get(name, {}).items():
            data, n = re.subn(rb'(<c r="%s"[^>]*><f>[^<]*</f>)<v\s*/?>(</v>)?' % ref.encode(), lambda m: m[1] + f"<v>{v}</v>".encode(), data)
            assert n == 1, (name, ref)
        return data

    return tidy_zip(raw.getvalue(), fix)


# ------------------------------------------------------------------ email


def make_eml(text, day, clock="09:00", cte="quoted-printable", html=False, attach=(), reply=""):
    """text: header lines, a blank line, the message. attach: (file name, bytes). html: send it as a web page only."""
    head, body = text.strip().split("\n\n", 1)
    body = re.sub(r"[ \t]*\n[ \t]*", "\n", body.strip()) + "\n"
    msg = email.message.EmailMessage(policy=email.policy.SMTP)
    summer = D(day.year, 3, 28) < day < D(day.year, 10, 26)
    when = dt.datetime.fromisoformat(f"{day}T{clock}:{rng(text).randint(0, 59):02d}").replace(tzinfo=dt.timezone(dt.timedelta(hours=int(summer))))
    unique = hashlib.sha256(text.encode()).hexdigest()
    msg["Received"] = f"from mail.example.com by mx.example.com with ESMTPS id {unique[:14]}; {email.utils.format_datetime(when)}"
    for line in head.split("\n"):
        k, v = line.strip().split(": ", 1)
        msg[k] = v
    msg["Date"] = when
    msg["Message-ID"] = f"<{unique[14:38]}@example.com>"
    if reply:
        msg["In-Reply-To"] = f"<{hashlib.sha256(reply.encode()).hexdigest()[:24]}@example.com>"
    if html:
        rows = "".join('<p style="margin:0 0 12px">' + "<br>".join(map(escape, p.split("\n"))) + "</p>\n" for p in body.strip().split("\n\n"))
        msg.set_content(f'<html><head><style>body{{font-family:Arial;color:#333}} .b{{background:#eef;padding:16px}}</style></head>\n<body><div class="b">\n{rows}</div>\n</body></html>\n', subtype="html", cte=cte)
    else:
        msg.set_content(body, cte=cte)
    for name, data in attach:
        kind = {"pdf": "application/pdf", "jpg": "image/jpeg", "png": "image/png", "txt": "text/plain",
                "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"}[name.rsplit(".", 1)[1]].split("/")
        msg.add_attachment(data, maintype=kind[0], subtype=kind[1], filename=name)
    if attach:
        msg.set_boundary(f"----=_Part_{unique[40:60]}")
    return msg.as_bytes()


# ------------------------------------------------------------------ scans, photos, screenshots


def page_items(text):
    """The same markup, laid out for company.draw_page."""
    items = []
    for kind, v in blocks(text):
        if kind == "firm":
            items += [("head", v[0]), *[("line", x) for x in v[1:]], ("rule", ""), ("gap", "1")]
        elif kind == "title":
            items += [("gap", ".4"), ("sub", v), ("gap", ".5")]
        elif kind == "heading":
            items += [("gap", ".3"), ("sub", v)]
        elif kind == "list":
            items += [("bullet", x) for x in v] + [("gap", ".3")]
        elif kind in ("table", "grid"):
            items += [("row", "   ".join(x[:-1]), x[-1]) for x in v] + [("gap", ".7")]
        elif kind == "sign":
            items += [("gap", ".8"), ("sign", *v), ("gap", ".6")]
        elif kind == "right":
            items += [("row", "", x) for x in v] + [("gap", ".8")]
        elif kind == "rule":
            items += [("rule", "")]
        elif kind == "small":
            items += [("gap", ".6"), ("line", v)]
        else:
            items += [("line", x) for x in v] + [("gap", ".6")]
    return items


def make_scan(text, day, seed, family="serif", size=26):
    return company.as_image_pdf(company.flat_scan(page_items(text), seed, family, size=size), day)


def jpeg(im, day, clock):
    exif = Image.Exif()
    exif[0x0110], exif[0x0132] = "Phone 6a", f"{day:%Y:%m:%d} {clock}"
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=80, exif=exif)
    return buf.getvalue()


def make_photo(text, day, seed, family="serif", w=1000, size=27, clock="12:00:00", png=False, margin=90):
    im = company.photo(page_items(text), seed, family, w=w, size=size, margin=margin)
    return company.as_png(im) if png else jpeg(im, day, clock)


def make_receipt(shop, day, lines, note, seed, clock="12:00:00"):
    r = rng("receipt", seed)
    total = f"{sum(float(b) for _, b in lines):.2f}"
    items = [(k, *[x.replace("EUR", "GBP") for x in rest]) for k, *rest in company.receipt_items(shop, day, lines, total, note, r)]
    return jpeg(company.photo(items, seed, "type", w=640, margin=50, size=25), day, clock)


def make_chat(name, lines, seed):
    """A phone screenshot of a chat. lines: (who, time, text); who is "me", "them" or "day"."""
    w, pad = 720, 22
    im = Image.new("RGB", (w, 2600), (236, 229, 221))
    g, f, tiny = ImageDraw.Draw(im), company.face("sans", 27), company.face("sans", 18)
    g.rectangle((0, 0, w, 112), fill=(38, 94, 84))
    g.text((24, 12), "9:41", font=tiny, fill="white")
    g.text((96, 50), name, font=company.face("sans-bold", 31), fill="white")
    g.ellipse((26, 46, 78, 98), fill=(180, 200, 196))
    y = 136
    for who, at, text in lines:
        if who == "day":
            g.text(((w - g.textlength(text, font=tiny)) / 2, y), text, font=tiny, fill=(90, 90, 90))
            y += 44
            continue
        rows, line = [], ""
        for word in text.split():
            if g.textlength(f"{line} {word}", font=f) > 470:
                rows, line = [*rows, line], word
            else:
                line = f"{line} {word}".strip()
        rows.append(line)
        wide = max(g.textlength(x, font=f) for x in rows) + 2 * pad + 60
        x0 = w - wide - 20 if who == "me" else 20
        g.rounded_rectangle((x0, y, x0 + wide, y + len(rows) * 36 + 40), 16, fill=(220, 248, 198) if who == "me" else "white")
        for i, x in enumerate(rows):
            g.text((x0 + pad, y + 10 + i * 36), x, font=f, fill=(25, 25, 25))
        g.text((x0 + wide - 60, y + len(rows) * 36 + 12), at, font=tiny, fill=(130, 130, 130))
        y += len(rows) * 36 + 56
    return company.as_png(im.crop((0, 0, w, max(y + 40, 1280))))


def make_rtf(text):
    code = lambda s: "".join(c if ord(c) < 128 else f"\\'{c.encode('cp1252')[0]:02x}" for c in s)
    body = "".join(f"{code(line)}\\par\n" for line in text.strip().split("\n"))
    return ("{\\rtf1\\ansi\\ansicpg1252\\deff0{\\fonttbl{\\f0 Arial;}}\\f0\\fs22\n" + body + "}\n").encode("ascii")
