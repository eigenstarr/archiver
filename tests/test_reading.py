"""What `folders` reads inside Excel, email, Word, PowerPoint and OpenDocument files, and what it says about the rest."""
import base64
import email.message
import email.policy
import gzip
import io
import json
import os
import shutil
import time
import unittest
import zipfile
from xml.sax.saxutils import escape

import test_folders
from test_edges import tool

RELS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


def pack(parts):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in parts.items():
            z.writestr(name, data)
    return out.getvalue()


def rels(targets):
    return "<Relationships>" + "".join(f'<Relationship Id="{i}" Type="{RELS}/{kind}" Target="{to}"/>' for i, (kind, to) in targets.items()) + "</Relationships>"


def cell(ref, value, style=0):
    """A cell the way openpyxl writes it: words in place, numbers as they are."""
    if isinstance(value, str) and value.startswith("<"):
        return value
    if isinstance(value, str):
        return f'<c r="{ref}" t="inlineStr"><is><t>{escape(value)}</t></is></c>'
    return f'<c r="{ref}" s="{style}"><v>{value}</v></c>'


def book(*sheets, shared="", formats=(), workbook="", more={}):
    """An Excel file. A sheet is (name, rows). A cell is a value, (value, style number), None, or its own XML."""
    parts = {"xl/workbook.xml": f"<workbook>{workbook}<sheets>" + "".join(f'<sheet name="{escape(n)}" sheetId="{i}" r:id="r{i}"/>' for i, (n, _) in enumerate(sheets, 1)) + "</sheets></workbook>",
             "xl/_rels/workbook.xml.rels": rels({f"r{i}": ("worksheet", f"worksheets/sheet{i}.xml") for i in range(1, len(sheets) + 1)}),
             "xl/styles.xml": "<styleSheet><numFmts>" + "".join(f'<numFmt numFmtId="{200 + i}" formatCode="{escape(f, {chr(34): "&quot;"})}"/>' for i, f in enumerate(formats) if isinstance(f, str)) + "</numFmts>"
             '<cellStyleXfs><xf numFmtId="14"/></cellStyleXfs><cellXfs><xf numFmtId="0"/>' + "".join(f'<xf numFmtId="{200 + i if isinstance(f, str) else f}"/>' for i, f in enumerate(formats)) + "</cellXfs></styleSheet>"}
    for i, (_, rows) in enumerate(sheets, 1):
        xml = ""
        for r, row in enumerate(rows, 1):
            xml += f'<row r="{r}">' + "".join(cell(f"{chr(65 + c)}{r}", *(v if isinstance(v, tuple) else (v,))) for c, v in enumerate(row) if v is not None) + "</row>"
        parts[f"xl/worksheets/sheet{i}.xml"] = f"<worksheet><cols><col min='1'/></cols><sheetData>{xml}</sheetData></worksheet>"
    if shared:
        parts["xl/sharedStrings.xml"] = f"<sst>{shared}</sst>"
    return pack({**parts, **more})


RATES = book(("Rates", [["Client", "Day rate"], ["Bolt", 1250.5], ["Acme", 845]]))


class Case(test_folders.Case):
    def save(self, path, data):
        f = self.root / path
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(data)

    def read(self, data, name="a.xlsx"):
        """What `folders read` prints for one file, without its name."""
        self.save(name, data)
        if not (self.root / ".archiver").exists():
            self.run_tool("init")
        return self.run_tool("read", name).partition("\n")[2].strip("\n")

    def stored(self):
        return json.loads(gzip.decompress((self.root / ".archiver/state.json.gz").read_bytes()))


class Excel(Case):
    def test_numbers_are_found_and_the_passage_is_the_row(self):
        self.save("rates.xlsx", RATES), self.run_tool("init")
        out = self.run_tool("find", "845")
        self.assertIn("rates.xlsx | ", out)
        self.assertIn("\n    Acme | 845\n", out)

    def test_the_passage_is_the_row_in_a_sheet_of_one_column_and_with_full_stops(self):
        self.save("a.xlsx", book(("S", [["Rates"], [845], [900]]))), self.save("b.xlsx", book(("S", [["Client"], ["Acme Inc. Ltd.", 777]]))), self.run_tool("init")
        self.assertIn("\n    845\n", self.run_tool("find", "845"))
        self.assertIn("\n    Acme Inc. Ltd. | 777\n", self.run_tool("find", "777"))

    def test_words_kept_in_a_shared_list(self):
        shared = '<si><t>Client</t></si><si/><si><r><t>Ac</t></r><r><rPr><b/></rPr><t xml:space="preserve">me &amp; Co</t></r><rPh><t>phonetic</t></rPh></si>'
        out = self.read(book(("S", [['<c r="A1" t="s"><v>0</v></c>', '<c r="B1" t="s"><v>2</v></c>']]), shared=shared))
        self.assertEqual(out, "Client | Acme & Co")

    def test_formula_results_and_yes_or_no(self):
        out = self.read(book(("S", [['<c r="A1" t="str"><f>A2&amp;"x"</f><v>Total due</v></c>', '<c r="B1"><f>SUM(A2:A9)</f><v>1690.0000000000002</v></c>',
                                     '<c r="C1" t="b"><v>1</v></c>', '<c r="D1" t="b"><v>0</v></c>', '<c r="E1" t="e"><v>#N/A</v></c>']])))
        self.assertEqual(out, "Total due | 1690 | TRUE | FALSE | #N/A")

    def test_numbers_as_a_person_sees_them(self):
        formats = ["0%", '#,##0.00\\ "days"', "00000", "0.00E+00", '[$€-407]#,##0.00;[Red]-0.00']
        cells = [845.0, 0.30000000000000004, 1250.50, 4930170123456, (0.19, 1), (63.335, 2), (1067, 3), (12345.678, 4), (5880.6, 5)]
        self.assertEqual(self.read(book(("S", [cells]), formats=formats)), "845 | 0.3 | 1250.5 | 4930170123456 | 19% | 63.34 | 01067 | 12345.678 | 5880.6")

    def test_dates_and_times_by_their_format(self):
        formats = [14, "dd/mm/yyyy", '[$-409]d\\ mmmm\\ yyyy;@', "yyyy-mm-dd hh:mm", "h:mm", "[h]:mm", "mmm", '#,##0.00\\ "days"']
        cells = [(46082, 1), (46082, 2), (46082, 3), (46082.60416666666, 4), (0.5625, 5), (1.5625, 6), (46082, 7), (46082, 8), 46082, '<c r="J1" t="d"><v>2026-03-01T00:00:00</v></c>']
        self.assertEqual(self.read(book(("S", [cells]), formats=formats)),
                         "2026-03-01 | 2026-03-01 | 2026-03-01 | 2026-03-01 14:30 | 13:30 | 37:30 | 2026-03-01 | 46082 | 46082 | 2026-03-01")

    def test_dates_counted_from_1904(self):
        self.assertEqual(self.read(book(("S", [[(44620, 1)]]), formats=[14], workbook='<workbookPr date1904="1"/>')), "2026-03-01")

    def test_the_first_days_of_1900(self):
        self.assertEqual(self.read(book(("S", [[(1, 1), (59, 1), (61, 1)]]), formats=[14])), "1900-01-01 | 1900-02-28 | 1900-03-01")

    def test_every_sheet_by_name_in_the_order_of_the_tabs(self):
        parts = {"xl/_rels/workbook.xml.rels": rels({"r1": ("worksheet", "/xl/worksheets/sheet10.xml"), "r2": ("worksheet", "worksheets/sheet2.xml")}),
                 "xl/worksheets/sheet10.xml": '<x:worksheet xmlns:x="u"><x:sheetData><x:row><x:c t="inlineStr"><x:is><x:t>first</x:t></x:is></x:c><x:c><x:v>7</x:v></x:c></x:row></x:sheetData></x:worksheet>'}
        out = self.read(book(("Rates & fees", []), ("Old", [["second"]]), more=parts))
        self.assertEqual(out, "Sheet: Rates & fees\nfirst | 7\nSheet: Old\nsecond")

    def test_a_blank_cell_keeps_its_place(self):
        self.assertEqual(self.read(book(("S", [["Client", "Old", "New"], ["Acme", None, 845], [None, None, None]]))), "Client | Old | New\nAcme | | 845")

    def test_comments_on_cells(self):
        more = {"xl/worksheets/_rels/sheet1.xml.rels": rels({"r1": ("comments", "../comments1.xml")}),
                "xl/comments1.xml": '<comments><authors><author>Bo</author></authors><commentList><comment ref="B2" authorId="0"><text><r><t>agreed </t></r><r><t>by phone</t></r></text></comment></commentList></comments>'}
        self.assertEqual(self.read(book(("S", [["Acme", 845]]), more=more)), "Acme | 845\nComment on B2: agreed by phone")

    def test_a_comment_from_a_new_excel_without_its_note_to_older_ones(self):
        note = "[Threaded comment]&#10;&#10;Your version of Excel allows you to read this. https://go.test&#10;&#10;Comment:&#10;    ask Bo"
        more = {"xl/worksheets/_rels/sheet1.xml.rels": rels({"r1": ("comments", "/xl/comments1.xml")}), "xl/comments1.xml": f'<comments><commentList><comment ref="A1"><text><t>{note}</t></text></comment></commentList></comments>'}
        self.assertEqual(self.read(book(("S", [["Acme"]]), more=more)), "Acme\nComment on A1: ask Bo")

    def test_a_table_that_starts_further_to_the_right(self):
        sheet = "<worksheet><dimension ref=\"C2:D3\"/><sheetData><row r='2'>" + cell("C2", "Acme") + cell("D2", 845) + "</row><row r='3'>" + cell("D3", 900) + "</row></sheetData></worksheet>"
        self.assertEqual(self.read(book(("S", []), more={"xl/worksheets/sheet1.xml": sheet})), "Acme | 845\n| 900")

    def test_a_file_with_macros(self):
        self.assertEqual(self.read(RATES, "a.xlsm"), "Client | Day rate\nBolt | 1250.5\nAcme | 845")

    def test_figures_stay_out_of_the_index(self):
        rows = [["Name", "Salary", "From"], ["Maud", 61234, (46082, 1)], ["Ben", "€ 58,500", "2026-04-01"], ["Total", '<c r="B4" t="str"><v>is 119734</v></c>']]
        self.save("pay.xlsx", book(("S", rows), formats=[14])), self.run_tool("init")
        self.assertIn("* [Name | Salary | From; Maud; Ben; Total](pay.xlsx)", self.index())
        self.assertEqual(self.stored()["files"]["pay.xlsx"]["head"], ["Name | Salary | From", "Maud", "Ben", "Total"])

    def test_a_sheet_of_only_numbers_is_not_called_unread(self):
        self.save("n.xlsx", book(("S", [[61234, 2]])))
        self.assertNotIn("n.xlsx", self.run_tool("init"))
        self.assertIn("* [Only numbers](n.xlsx)", self.index())

    def test_a_password_in_a_cell_stays_out_of_the_index(self):
        self.save("a.xlsx", book(("S", [["Site", "Password"], ["Bank", "hunter2"]]))), self.save("b.xlsx", book(("S", [["API key", "hunter2"]]))), self.run_tool("init")
        self.assertNotIn("hunter2", self.index() + json.dumps(self.stored()))
        self.assertIn("* [a.xlsx, may hold a password or key](a.xlsx)", self.index())

    def test_a_damaged_one_stops_nothing(self):
        self.save("cut.xlsx", RATES[:len(RATES) // 2]), self.save("odd.xlsx", pack({"xl/worksheets/sheet1.xml": "<worksheet><sheetData><row><c t='s'><v>9</v></c><c><v>x</v></c><c><v>1e999</v></c></row><row"})), self.save("good.xlsx", RATES)
        self.run_tool("init")
        out = self.run_tool("find", "845")
        self.assertIn("Acme | 845", out)
        self.assertIn("cut.xlsx", out)

    def test_awkward_ones_do_not_hang_or_stop_the_run(self):
        long = "a" * 300_000
        self.save("a.xlsx", book(("S", [["_xD800_ zebra"]]), workbook=f"<sheet {long}>", more={"xl/worksheets/sheet2.xml": "<row>" * 100_000}))
        self.save("b.xlsx", book(("S", []), more={"xl/worksheets/sheet1.xml": f"<sheetData><row><c {long}/>" + "<row><c><is>" * 100_000}))
        self.save("c.docx", pack({"word/document.xml": "<w:moveFrom><v:textpath <w:t <a:fld " * 50_000}))
        self.save("d.eml", b"From: a@b.test\nTo: c@d.test\nSubject: x" + b" " * 300_000 + b"y\n\n" + b"<!-- <style " * 20_000)
        start = time.time()
        self.run_tool("init"), self.run_tool("find", "845"), self.run_tool("read", "a.xlsx")
        self.assertIn("a.xlsx", self.run_tool("find", "zebra"))
        self.assertLess(time.time() - start, 20)

    def test_says_when_only_part_of_a_huge_one_was_read(self):
        t = tool()
        self.save("a.xlsx", book(("S", [["word " * 50]] * 50)))
        self.assertTrue(t.look(self.root / "a.xlsx", 1000)[2])
        self.assertFalse(t.look(self.root / "a.xlsx")[2])
        t.BIG = 2000  # the unpacked size counts, so that a small file can't fill the memory
        self.assertTrue(t.look(self.root / "a.xlsx")[2])


def mail(body="Hello", subject="Rates", files=(), html=None, **more):
    m = email.message.EmailMessage(policy=email.policy.SMTP)
    m["Subject"], m["From"], m["To"], m["Date"] = subject, "Bo <bo@acme.test>", "maud@finch.test", "Tue, 03 Mar 2026 10:00:00 +0100"
    for k, v in more.items():
        m[k] = v
    if body is not None:
        m.set_content(body, cte="base64")
    if html:
        m.add_alternative(html, subtype="html") if body is not None else m.set_content(html, subtype="html")
    for name, data, kind in files:
        m.add_attachment(data, *kind.split("/"), **({"filename": name} if name else {}))
    return m


class Email(Case):
    def test_a_packed_one_is_found_and_read(self):
        self.save("Mail/a.eml", bytes(mail("The day rate is 845 from May.\n", "Änderung für Acme", Cc="Zoë <z@x.test>"))), self.run_tool("init")
        self.assertIn("    The day rate is 845 from May.", self.run_tool("find", "845"))
        self.assertIn("Mail/a.eml", self.run_tool("find", "änderung"))
        self.assertEqual(self.run_tool("read", "Mail/a.eml"), "=== Mail/a.eml\nSubject: Änderung für Acme\nFrom: Bo <bo@acme.test>\nTo: maud@finch.test\nCc: Zoë <z@x.test>\n"
                         "Date: Tue, 03 Mar 2026 10:00:00 +0100\nThe day rate is 845 from May.\n")

    def test_words_split_over_lines_and_other_alphabets(self):
        raw = "From: a@b.test\nTo: c@d.test\nSubject: =?koi8-r?B?8NLJ18XU?=\nContent-Type: text/plain; charset={}\nContent-Transfer-Encoding: quoted-printable\n\n{}\n"
        out = self.read(raw.format("utf-8", "The agreed con=\ntract is g=C3=BCltig.").encode(), "a.eml")
        self.assertIn("The agreed contract is gültig.", out)
        self.assertIn("Subject: Привет\n", out)
        self.assertIn("Договор", self.read(raw.format("koi8-r", "=E4=CF=C7=CF=D7=CF=D2").encode(), "b.eml"))
        self.assertIn("costs 5 €", self.read(raw.format("iso-8859-1", "costs 5 =80").encode(), "c.eml"))
        self.assertIn("grün", self.read(raw.format("no-such-charset", "gr=C3=BCn").encode(), "d.eml"))

    def test_a_subject_that_was_never_encoded(self):
        self.assertIn("Subject: Grüße aus Köln", self.read("From: a@b.test\nTo: c@d.test\nSubject: Grüße\n aus Köln\n\nHallo".encode(), "a.eml"))

    def test_the_plain_version_wins_and_a_web_page_is_read_without_tags(self):
        page = "<html><head><style>p {color: red}</style></head><body><!--[if mso]><b>junk</b><![endif]--><p>Day&nbsp;rate <b>845</b></p><p>Bye</p></body></html>"
        both = self.read(bytes(mail("Rate is 845", html="<p>Rate is <b>999</b></p>")), "a.eml")
        self.assertIn("Rate is 845", both)
        self.assertNotIn("999", both)
        self.assertEqual(self.read(bytes(mail(None, html=page)), "b.eml").partition("+0100\n")[2], "Day rate 845\nBye")

    def test_attachments_are_read_with_the_same_readers(self):
        files = [("rates.xlsx", RATES, "application/octet-stream"), ("note.txt", "Zebra crossing".encode(), "application/octet-stream"),
                 (None, pack({"word/document.xml": "<w:p><w:t>LEASE of Unit 4</w:t></w:p>"}), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")]
        self.save("Mail/a.eml", bytes(mail(files=files))), self.run_tool("init")
        self.assertIn("\n    Acme | 845\n", self.run_tool("find", "845"))
        out = self.run_tool("read", "Mail/a.eml")
        self.assertIn("Hello\nAttachment: rates.xlsx\nClient | Day rate\nBolt | 1250.5\nAcme | 845\nAttachment: note.txt\nZebra crossing\nAttachment: unnamed ", out)
        self.assertIn("\nLEASE of Unit 4", out)
        self.assertNotIn("Not searchable", out + self.run_tool("find", "zzz"))

    @unittest.skipUnless(shutil.which("pdftotext"), "needs pdftotext")
    def test_an_attached_pdf(self):
        stream = b"BT /F1 12 Tf 20 100 Td (Lease 845) Tj ET"
        pdf = (b"%%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
               b"3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 200 200]/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>endobj\n"
               b"4 0 obj<</Length %d>>stream\n%s\nendstream endobj\n5 0 obj<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>endobj\ntrailer<</Root 1 0 R>>\n%%%%EOF" % (len(stream), stream))
        self.assertIn("Attachment: lease.pdf\nLease 845", self.read(bytes(mail(files=[("lease.pdf", pdf, "application/pdf")])), "a.eml"))

    def test_a_forwarded_message_and_what_was_attached_to_it(self):
        inner = mail("Zebra terms", "Old terms", files=[("scan.jpg", b"\xff\xd8\0", "image/jpeg")])
        outer = mail("See below", "Fwd: terms")
        outer.add_attachment(inner)
        out = self.read(bytes(outer), "a.eml")
        self.assertIn("See below\nAttachment: forwarded message\nSubject: Old terms\n", out)
        self.assertIn("Zebra terms\nAttachment: scan.jpg\n", out)
        self.assertIn("Not searchable inside: a.eml (scan.jpg)", out)

    def test_a_forwarded_message_that_was_packed_against_the_rules(self):
        inner = base64.encodebytes(bytes(mail("Zebra terms", "Old terms"))).decode()
        raw = f"From: a@b.test\nSubject: Fwd\nContent-Type: multipart/mixed; boundary=X\n\n--X\nContent-Type: message/rfc822\nContent-Transfer-Encoding: base64\n\n{inner}\n--X--\n"
        self.assertIn("Zebra terms", self.read(raw.encode(), "a.eml"))

    def test_says_which_attachments_it_could_not_read(self):
        files = [("scan.jpg", b"\xff\xd8\0", "image/jpeg"), ("old.doc", b"\xd0\xcf\0", "application/msword"), ("bad.xlsx", b"PK", "application/octet-stream")]
        self.save("Mail/a.eml", bytes(mail(files=files))), self.save("b.eml", bytes(mail("Other", files=[(None, b"\xff\xd8\0", "image/jpeg")]))), self.run_tool("init")
        self.run_tool("describe", "Mail/a.eml", "Rates of Pell")
        inside = "Not searchable inside: Mail/a.eml (scan.jpg, old.doc, bad.xlsx)"
        self.assertIn(f"{inside}, b.eml (unnamed image/jpeg)\n", self.run_tool("find", "zebra"))
        self.assertNotIn("Mail/a.eml (", self.run_tool("find", "pell"))
        self.assertIn("b.eml (", self.run_tool("find", "pell"))
        self.assertIn(inside, self.run_tool("read", "Mail/a.eml"))

    def test_attached_files_are_named_before_pictures_in_the_text(self):
        logo = mail(None, html="<p>Hi <img src=cid:x></p>")
        logo.add_related(b"\x89PNG\0", "image", "png", cid="<x>", filename="logo.png", disposition="inline")
        self.save("a.eml", bytes(logo)), self.save("b.eml", bytes(mail(files=[("scan.jpg", b"\xff\xd8\0", "image/jpeg")]))), self.run_tool("init")
        self.assertIn("Not searchable inside: b.eml (scan.jpg), a.eml (logo.png)", self.run_tool("find", "zebra"))

    def test_the_index_line_starts_with_the_subject(self):
        self.save("a.eml", b"Received: from x\r\n" * 400 + bytes(mail("The rate goes up.", "New rate for Acme", files=[("pay.xlsx", RATES, "application/octet-stream")]))), self.run_tool("init")
        self.assertRegex(self.index(), r"\* \[New rate for Acme; From: Bo ")
        self.assertNotIn("845", json.dumps({k: v for k, v in self.stored()["files"]["a.eml"].items() if k not in ("hash", "stamp")}))  # those two can hold any digits
        self.assertIn("The rate goes up.", self.stored()["files"]["a.eml"]["head"])

    def test_a_password_that_was_packed_stays_out_of_the_index(self):
        self.save("a.eml", bytes(mail("Your password: hunter2"))), self.run_tool("init")
        self.assertNotIn("hunter2", self.index() + json.dumps(self.stored()))
        self.assertIn("* [a.eml, may hold a password or key](a.eml)", self.index())

    def test_something_else_with_that_ending_is_still_read(self):
        self.assertEqual(self.read(b"Notes: call Bo\nThe rent is 900", "a.eml"), "Notes: call Bo\nThe rent is 900")

    def test_a_mail_cut_off_halfway_is_read_as_far_as_it_goes(self):
        data = bytes(mail("The rate is 845", files=[("rates.xlsx", book(("S", [[f"row {i * 7919 % 1000}"] for i in range(400)])), "application/octet-stream")]))
        out = self.read(data[:len(data) // 2], "a.eml")
        self.assertIn("The rate is 845", out)
        self.assertIn("Not searchable inside: a.eml (rates.xlsx)", out)


class WordFiles(Case):
    def test_headers_come_first_and_once_then_the_body_and_the_notes(self):
        p = "<w:p><w:r><w:t>{}</w:t></w:r></w:p>".format
        mark = '<w:p><w:pict><v:shape><v:textpath style="font-size:1pt" string="DRAFT &amp; VOID"/></v:shape></w:pict></w:p>'
        data = pack({"word/document.xml": p("LEASE"), "word/header1.xml": p("SUPERSEDED") + mark, "word/header2.xml": p("SUPERSEDED") + mark, "word/header10.xml": p("Unit 4"), "word/footnotes.xml": p("a footnote"),
                     "word/endnotes.xml": p("an endnote"), "word/comments.xml": f'<w:comments><w:comment w:id="0" w:author="Bo">{p("too high")}</w:comment></w:comments>', "word/footer1.xml": p("Acme Ltd"), "word/footer2.xml": p("Acme Ltd")})
        self.assertEqual(self.read(data, "a.docx"), "SUPERSEDED\nDRAFT & VOID\nUnit 4\nLEASE\na footnote\nan endnote\nComment: too high\nAcme Ltd")
        self.assertIn("* [SUPERSEDED; DRAFT & VOID; Unit 4; LEASE", self.index())
        self.assertEqual(self.read(data, "b.docm").split("\n")[0], "SUPERSEDED")

    def test_deleted_text_and_field_codes_are_left_out(self):
        body = ('<w:p><w:r><w:t xml:space="preserve">day rate </w:t></w:r><w:del w:id="1"><w:r><w:delText>700</w:delText></w:r></w:del><w:ins w:id="2"><w:r><w:t>750</w:t></w:r></w:ins></w:p>'
                '<w:p><w:r><w:instrText xml:space="preserve"> PAGE \\* MERGEFORMAT </w:instrText></w:r><w:r><w:t>5</w:t></w:r></w:p>'
                '<w:p><w:pPr><w:rPr><w:moveFrom w:id="3"/></w:rPr></w:pPr><w:moveFrom w:id="4"><w:r><w:t>moved away</w:t></w:r></w:moveFrom><w:r><w:t>stays</w:t></w:r></w:p>')
        self.assertEqual(self.read(pack({"word/document.xml": body}), "a.docx"), "day rate 750\n5\nstays")

    def test_tabs_breaks_and_drawings(self):
        body = ('<w:p><w:pPr><w:tabs><w:tab w:val="left" w:pos="720"/></w:tabs></w:pPr><w:r><w:t>Rent:</w:t><w:tab/><w:t>900</w:t><w:br/><w:t>10</w:t><w:noBreakHyphen/><w:t>12</w:t></w:r>'
                '<w:drawing><wp:posOffset>-914400</wp:posOffset></w:drawing></w:p>')
        self.assertEqual(self.read(pack({"word/document.xml": body}), "a.docx"), "Rent: 900\n10-12")


class Slides(Case):
    def test_slides_in_order_with_their_notes(self):
        p = "<a:p><a:r><a:t>{}</a:t></a:r></a:p>".format
        parts = {f"ppt/slides/slide{n}.xml": p(f"slide {n}") + '<a:p><a:fld id="x" type="slidenum"><a:rPr/><a:t>77</a:t></a:fld></a:p>' for n in (1, 10, 2)}
        parts["ppt/slides/_rels/slide2.xml.rels"] = rels({"r1": ("notesSlide", "../notesSlides/notesSlide1.xml")})
        parts["ppt/notesSlides/notesSlide1.xml"] = p("say thanks")
        self.assertEqual(self.read(pack(parts), "a.pptx"), "slide 1\nslide 2\nNotes: say thanks\nslide 10")


class OpenDocument(Case):
    def test_headers_headings_and_footers(self):
        styles = '<style:header-style/><style:master-page><style:header><text:p>SUPERSEDED</text:p></style:header><style:header-left><text:p>SUPERSEDED</text:p></style:header-left><style:footer><text:p>Acme Ltd</text:p></style:footer></style:master-page>'
        content = ('<text:tracked-changes><text:p>700</text:p></text:tracked-changes><text:h text:outline-level="1">LEASE</text:h><text:p>Unit<text:s/>4<text:tab/>rent <text:span>9</text:span>00<text:line-break/>paid</text:p>')
        self.assertEqual(self.read(pack({"content.xml": content, "styles.xml": styles}), "a.odt"), "SUPERSEDED\nLEASE\nUnit 4 rent 900\npaid\nAcme Ltd")


class OldFormats(Case):
    def test_says_how_to_convert_them(self):
        for name, to in (("a.doc", "docx"), ("b.XLS", "xlsx"), ("c.ppt", "pptx")):
            out = self.read(b"\xd0\xcf\x11\xe0\0" + name.encode(), name)
            self.assertEqual(out, "An older Office or Outlook file, which this can't read. If LibreOffice is installed, convert a copy outside this folder: "
                             f"soffice --headless --convert-to {to} --outdir TEMP FILE")
        self.assertEqual(self.read(b"\xd0\xcf\x11\xe0\0", "d.msg"), "An older Office or Outlook file, which this can't read. Ask for it saved as .eml or PDF.")
        out = self.run_tool("find", "zebra")
        for name in ("a.doc", "b.XLS", "c.ppt", "d.msg"):
            self.assertIn(name, out)


class Accents(Case):
    def test_are_ignored_both_ways(self):
        self.put("a.txt", "Der Vertrag ist Gu\u0308ltig"), self.put("b.txt", "Gultig"), self.put("é.txt", "x"), self.run_tool("init")
        for word in ("gultig", "gültig", "GU\u0308LTIG"):
            out = self.run_tool("find", word)
            self.assertIn("a.txt", out, word)
            self.assertIn("b.txt", out, word)
        self.assertIn("é.txt", self.run_tool("find", "e.txt"))

    def test_other_scripts_keep_working(self):
        self.put("a.txt", "한국 계약서"), self.put("b.txt", "ガス料金"), self.put("c.txt", "καλημέρα"), self.run_tool("init")
        for word, file in (("계약", "a.txt"), ("ガス", "b.txt"), ("καλημερα", "c.txt")):
            self.assertIn(file, self.run_tool("find", word), word)
        self.assertIn("Nothing found", self.run_tool("find", "하"))  # not a part of 한
        self.assertIn("Nothing found", self.run_tool("find", "カス"))
        self.assertIn("Nothing found", self.run_tool("find", "\u0301"))


class Upgrade(Case):
    def test_files_read_badly_before_are_read_again_and_nothing_else_changes(self):
        self.save("rates.xlsx", RATES), self.save("mail.eml", bytes(mail("Hello"))), self.save("pin.eml", bytes(mail("Your password: hunter2"))), self.save("a.docx", pack({"word/document.xml": "<w:p><w:t>LEASE</w:t></w:p>"}))
        self.put("c.txt", "text"), self.run_tool("init")
        self.run_tool("describe", "rates.xlsx", "Rates of Acme", "in force")
        page = self.root / "index.md"
        page.write_text(self.index().replace("* [LEASE](a.docx)", "* [My lease](a.docx) - ask Bo"), "utf-8")
        self.run_tool("update")
        state, f = self.stored(), self.root / ".archiver/state.json.gz"
        self.assertEqual(state.pop("reader"), 2)
        for e in state["files"].values():
            e.update(head=["as 0.1.0 read it"], stamp=[*e["stamp"][:1], *(x - 60_000_000_000 for x in e["stamp"][1:])])
            e.pop("private", None)
        for p in state["files"]:  # old enough to be taken as unchanged by their stamp alone
            os.utime(self.root / p, ns=(time.time_ns(), state["files"][p]["stamp"][1]))
            st = os.stat(self.root / p)
            state["files"][p]["stamp"] = [st.st_size, st.st_mtime_ns, st.st_ctime_ns]
        f.write_bytes(gzip.compress(json.dumps(state).encode()))
        out = self.run_tool("update")
        self.assertEqual(out.strip(), "Up to date: 5 files in 1 folder.")
        new = self.stored()
        self.assertEqual(new["reader"], 2)
        self.assertEqual(new["files"]["rates.xlsx"]["head"], ["Client | Day rate", "Bolt", "Acme"])
        self.assertEqual(new["files"]["pin.eml"]["head"], [])
        self.assertEqual(new["files"]["c.txt"]["head"], ["as 0.1.0 read it"])  # read the same way as before, so left alone
        for p, e in state["files"].items():
            self.assertEqual({k: e.get(k) for k in ("title", "note", "by", "at", "hash")}, {k: new["files"][p].get(k) for k in ("title", "note", "by", "at", "hash")}, p)
        self.assertIn("* [Rates of Acme](rates.xlsx) - in force\n", self.index())
        self.assertIn("* [My lease](a.docx) - ask Bo\n", self.index())
        self.assertIn("* [Rates; From: Bo", self.index())

    def test_one_that_could_not_be_opened_is_tried_again_next_time(self):
        self.save("rates.xlsx", RATES), self.run_tool("init")
        t = tool()
        f = t.Folder(self.root)
        del f.state["reader"]
        f.state["files"]["rates.xlsx"].update(head=["old"], title="Rates", at="x")
        f.state["ran"] += 10_000_000_000
        f.stale, look = True, t.digest

        def locked(*a):
            raise PermissionError
        t.digest = locked
        f.scan(), f.sync()
        t.digest, f.stale = look, False
        f.state["ran"] += 10_000_000_000
        f.sync()
        e = f.state["files"]["rates.xlsx"]
        self.assertEqual((e["head"], e["title"], e["at"]), (["Client | Day rate", "Bolt", "Acme"], "Rates", "x"))


if __name__ == "__main__":
    unittest.main()
