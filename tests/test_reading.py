"""What `folders` reads inside Excel, email, Word, PowerPoint and OpenDocument files, and what it says about the rest."""
import base64
import email.message
import email.policy
import gzip
import io
import json
import os
import re
import shutil
import subprocess
import sys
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
        self.assertEqual(self.read(book(("S", [cells]), formats=formats)), "845 | 0.3 | 1250.5 | 4930170123456 | 19% | 63.34 days | 01067 | 12345.678 | €5880.6")

    def test_dates_and_times_by_their_format(self):
        formats = [14, "dd/mm/yyyy", '[$-409]d\\ mmmm\\ yyyy;@', "yyyy-mm-dd hh:mm", "h:mm", "[h]:mm", "mmm", '#,##0.00\\ "days"']
        cells = [(46082, 1), (46082, 2), (46082, 3), (46082.60416666666, 4), (0.5625, 5), (1.5625, 6), (46082, 7), (46082, 8), 46082, '<c r="J1" t="d"><v>2026-03-01T00:00:00</v></c>']
        self.assertEqual(self.read(book(("S", [cells]), formats=formats)),
                         "2026-03-01 | 2026-03-01 | 2026-03-01 | 2026-03-01 14:30 | 13:30 | 37:30 | 2026-03-01 | 46082 days | 46082 | 2026-03-01")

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

    def test_a_format_that_belongs_to_a_colour_rule_is_not_mixed_up_with_a_cells_own(self):
        styles = ('<styleSheet><numFmts><numFmt numFmtId="164" formatCode="yyyy-mm-dd"></numFmt><numFmt numFmtId="165" formatCode="[&gt;9]0.0;0.00"></numFmt></numFmts><cellXfs><xf numFmtId="14"/><xf numFmtId="164"/><xf numFmtId="165"/></cellXfs>'
                  '<dxfs><dxf><numFmt numFmtId="14" formatCode="0.00%"/></dxf></dxfs></styleSheet>')
        self.assertEqual(self.read(book(("S", [[46082, (46082, 1), (845.26, 2)]]), more={"xl/styles.xml": styles})), "2026-03-01 | 2026-03-01 | 845.3")

    def test_letters_in_a_number_format_do_not_make_it_a_date(self):
        formats = ["#,##0.00 CHF", "0.00 USD", "General USD", "mm:ss.0", "[<1]0.0%;0", "000\\-00\\-0000", "(000) 000-0000", "0.0,"]
        cells = [(845, 1), (845, 2), (845, 3), (0.5, 4), (5, 5), (0.5, 5), (12345678, 6), (301234567, 7), (1250000, 8)]
        self.assertEqual(self.read(book(("S", [cells]), formats=formats)), "845 CHF | 845 USD | 845 USD | 12:00 | 5 | 50% | 012-34-5678 | (030) 123-4567 | 1250000")

    def test_money_and_units_stand_around_the_figure(self):
        formats = {"[$£-809]#,##0.00": "£1250.5", "#,##0.00 [$€-40C]": "1250.5 €", '"$"#,##0.00_);\\("$"#,##0.00\\)': "$1250.5", '0"%"': "1251%", '0" months"': "1251 months", '0.0,,"M"': "1250.5", '"INV-"00000': "INV-01251",
                   "[$USD] #,##0.00": "USD 1250.5", "0.0 %": "125050 %", '_-[$£-809]* #,##0.00_-;-[$£-809]* #,##0.00_-;_-[$£-809]* "-"??_-;_-@_-': "£1250.5", '"EUR"* 0.0': "EUR 1250.5", '"Yes";"Minus; no";"No"': "Yes", ";;;": "1250.5", "[$-409]0.0": "1250.5"}
        self.assertEqual(self.read(book(("S", [[(1250.5, i)] for i in range(1, len(formats) + 1)]), formats=[*formats])).split("\n"), [*formats.values()])
        minus = {'"$"#,##0.00_);[Red]\\("$"#,##0.00\\)': "-$1250.5", '#,##0.00 €;[Red]-#,##0.00 €': "-1250.5 €", '0;"owed "0': "-owed 1251"}
        self.assertEqual(self.read(book(("S", [[(-1250.5, i)] for i in range(1, 4)]), formats=[*minus]), "b.xlsx").split("\n"), [*minus.values()])
        self.assertEqual(self.read(book(("S", [[(0, 1), (0, 2)]]), formats=['"Yes";;"No"', '_-[$£-809]* 0.0_-;0;_-[$£-809]* "-"??_-']), "c.xlsx"), "No | £0")
        self.assertEqual(self.read(book(("S", [[(-0.5, 1), (0, 1), (-0.5, 2)]]), formats=["dd/mm/yyyy", "h:mm"]), "d.xlsx"), "-0.5 | 0 | -0.5")
        for word in ("£1250.5", "1250.5", "£1,250.50", "-1250.5", "(1,250.50)", "1251%", "1251.0%", "$1250.5", "125050%"):
            self.assertIn("a.xlsx |", self.run_tool("find", word), word)

    def test_dates_are_found_the_way_people_write_them(self):
        self.save("a.xlsx", book(("S", [["Start", (46082, 1)]]), formats=[14])), self.put("b.txt", "It may take 3 years, says March & Co."), self.run_tool("init")
        for words in (["1 March 2026"], ["1", "march", "2026"], ["March", "2026"], ["1", "Mar", "2026"], ["March 1, 2026"], ["1st March 2026"], ["01/03/2026"], ["1.3.2026"], ["3/1/2026"]):
            out = self.run_tool("find", *words)
            self.assertTrue(out.startswith("a.xlsx |"), (words, out))
            self.assertIn("    Start | 2026-03-01", out)
        for word in ("02/03/2026", "May", "March"):
            self.assertNotIn("a.xlsx", self.run_tool("find", word), word)

    def test_dates_written_out_keep_their_time(self):
        c = '<c t="d"><v>{}</v></c>'.format
        self.assertEqual(self.read(book(("S", [[c("2026-03-01T14:30:00"), c("2026-03-01T00:00:00"), c("2026-03-01"), c("T09:15:00"), c("09:15:30.000"), c("PT37H30M")]]))),
                         "2026-03-01 14:30 | 2026-03-01 | 2026-03-01 | 09:15 | 09:15:30 | PT37H30M")

    def test_a_formula_that_was_never_calculated(self):
        rows = [["Fee", 100], ["Total", '<c r="B2"><f>B1*2</f><v></v></c>', '<c r="C2"><f>B1*2</f></c>', '<c r="D2" t="str"><f>IF(1,"")</f><v></v></c>', '<c r="E2"><f>B1*2</f><v>0</v></c>']]
        self.assertEqual(self.read(book(("S", rows)), "a.xlsx"), "Fee | 100\nTotal | (formula, not calculated) | (formula, not calculated) | | 0")
        out = self.read(book(("S", rows), ("T", rows), workbook='<calcPr calcId="1" fullCalcOnLoad="1"/>'), "b.xlsx")
        self.assertEqual(out.count("may be out of date"), 1)
        self.assertNotIn("out of date", self.read(book(("S", [["x", 1]]), workbook='<calcPr fullCalcOnLoad="1"/>'), "c.xlsx"))
        self.assertIn("b.xlsx", self.run_tool("find", "total"))

    def test_other_ways_to_write_a_cell(self):
        cells = ['<c t="b"><v>true</v></c>', '<c t="b"/>', '<c t="inlineStr"><is><t><![CDATA[Smith & Co <x>]]></t></is></c>', '<c s="0" r="D1" t="n"><v>7</v></c>']
        self.assertEqual(self.read(book(("S", [cells])), "a.xlsx"), "TRUE | | Smith & Co <x> | 7")
        sheet = "<?xml version='1.0'?><!-- made by <b>X</b> --><x:worksheet><x:sheetData><x:row><x:c><x:v>845</x:v></x:c></x:row></x:sheetData></x:worksheet>"
        self.assertEqual(self.read(book(("S", []), more={"xl/worksheets/sheet1.xml": sheet}), "b.xlsx"), "845")

    def test_a_damaged_style_does_not_hide_the_sheet(self):
        self.assertEqual(self.read(book(("S", [[(845, 0), (46082, 1)]]), more={"xl/styles.xml": '<styleSheet><cellXfs><xf numFmtId="x"/><xf numFmtId="14"/></cellXfs></styleSheet>'})), "845 | 2026-03-01")

    def test_a_hidden_sheet_is_marked(self):
        data = book(("Now", [["x"]]), ("Old", [["y"]]), more={"xl/workbook.xml": '<workbook><sheets><sheet name="Now" r:id="r1"/><sheet name="Old" state="veryHidden" r:id="r2"/></sheets></workbook>'})
        self.assertEqual(self.read(data), "Sheet: Now\nx\nSheet: Old (hidden sheet)\ny")

    def test_a_file_with_a_password_is_not_called_a_picture(self):
        out = self.read(b"\xd0\xcf\x11\xe0" + b"\0" * 600 + "EncryptedPackage".encode("utf-16-le") + b"\0" * 600)
        self.assertIn("password", out)
        self.assertNotIn("image", out)

    def test_the_passage_from_a_wide_row_shows_the_match_and_the_first_cell(self):
        self.save("a.xlsx", book(("S", [["Client", "Notes", "Rate"], ["Acme", "A long note about the client. " * 8, 8451]]))), self.run_tool("init")
        line = self.run_tool("find", "8451").splitlines()[1]
        self.assertRegex(line, r"^    Acme \| .*\| 8451$")
        self.assertLess(len(line), 170)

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


class Tables(Case):
    """No figures from a table in an index, whatever the file."""
    ROWS = [["Name", "Salary (gross)", "From"], ["Maud", "61,234 EUR gross per year"], ["Ben", "EUR 58,500 p.a."], ["Al", "70000 euros"], ["Di", "£61"], ["Bo", "52k p.a."], ["Cy", "61k EUR"], ["Flo", "EUR 61k"], ["Gus", "61k per year"], ["Hal", "95 per hour"], ["Ida", "95/day"], ["Eve", "all 12 months"]]
    HEAD = ["Name | Salary (gross) | From", "Maud", "Ben", "Al", "Di", "Bo", "Cy", "Flo", "Gus", "Hal", "Ida", "Eve | all 12 months"]

    def ods(self, rows):
        xml = "".join("<table:table-row>" + "".join(f'<table:table-cell office:value-type="{"string" if isinstance(c, str) else "float"}"><text:p>{escape(str(c))}</text:p></table:table-cell>' for c in row) + "</table:table-row>" for row in rows)
        return pack({"content.xml": f'<office:spreadsheet><table:table table:name="S">{xml}</table:table></office:spreadsheet>'})

    def test_salaries_stay_out(self):
        rows = [*self.ROWS, [61234, 700]]
        self.save("a.xlsx", book(("S", rows))), self.save("b.ods", self.ods(rows))
        self.save("c.csv", "\n".join(",".join(f'"{x}"' for x in r) for r in rows).encode()), self.save("d.tsv", "\n".join("\t".join(map(str, r)) for r in rows).encode())
        self.save("e.csv", "Name;Salary\nMaud;61234,50\n".encode()), self.run_tool("init")
        for name in ("a.xlsx", "b.ods", "c.csv", "d.tsv"):
            self.assertEqual(self.stored()["files"][name]["head"], self.HEAD, name)
        self.assertEqual(self.stored()["files"]["e.csv"]["head"], ["Name | Salary", "Maud"])
        for name in ("a.xlsx", "b.ods", "c.csv"):
            self.assertIn("61,234 EUR", self.run_tool("read", name))

    def test_other_cells_with_a_figure_may_stay(self):
        self.save("a.csv", b"Name,Where\nNed,Unit 4 Leeds\nEve,all 12 months\nJo,2 kids\nMia,Chf 95 rate\n"), self.run_tool("init")
        self.assertEqual(self.stored()["files"]["a.csv"]["head"], ["Name | Where", "Ned | Unit 4 Leeds", "Eve | all 12 months", "Jo | 2 kids", "Mia"])
        for sum_ in ("19 % more", "80 euros", "1.5m dollars", "95 an hour", "95 pro Stunde"):
            self.assertFalse(tool().wordy(sum_), sum_)

    def test_an_open_document_sheet_is_read_in_rows(self):
        xml = ('<office:body><table:table table:name="Rates"><table:table-row><table:table-cell><office:annotation><dc:creator>Bo</dc:creator><text:p>ask me</text:p></office:annotation><text:p>Acme</text:p></table:table-cell>'
               '<table:table-cell table:number-columns-repeated="2"/><table:table-cell office:value-type="float"><text:p>1,250.50</text:p></table:table-cell><table:table-cell table:number-columns-repeated="16000"/></table:table-row></table:table>'
               '<table:table table:name="Old"><table:table-row><table:table-cell><text:p>x</text:p></table:table-cell></table:table-row></table:table></office:body>')
        self.assertEqual(self.read(pack({"content.xml": xml}), "a.ods"), "Sheet: Rates\n(comment: ask me) Acme | | | 1,250.50\nSheet: Old\nx")

    def test_a_heading_that_names_a_secret_keeps_the_file_out(self):
        for i, heading in enumerate(("API key", "Pwd", "PIN", "Token", "Client secret", "Passwort")):
            rows = [["Service", heading], ["Stripe", "hunterZZ"]]
            self.save(f"{i}.xlsx", book(("S", rows))), self.save(f"{i}.ods", self.ods(rows)), self.save(f"{i}.csv", f"Service,{heading}\nStripe,hunterZZ\n".encode())
            self.save(f"{i}.docx", pack({"word/document.xml": "<w:tbl>" + "".join(f"<w:tr>{''.join(f'<w:tc><w:p><w:t>{c}</w:t></w:p></w:tc>' for c in r)}</w:tr>" for r in rows) + "</w:tbl>"}))
        self.save("fine.csv", b"Secret Santa,Pinboard\nMaud,x\n"), self.run_tool("init")
        for name, words in {"trade.txt": "Trade secrets\nWhat we know stays with us.", "tokens.html": "<h1>Design tokens</h1><p>Overview</p>", "pin.txt": "Pin\nTurn it left", "last.txt": "Notes on the\nsecret"}.items():
            self.put(name, words)
        for name, words in {"pin2.txt": "Bank\nPin\n4471", "tok.txt": "Notes\nAccess key\nAKIAfoo7Bar", "tok2.txt": "Token:\nabc-def-ghi"}.items():
            self.put(name, words)
        self.run_tool("update")
        for name in ("trade.txt", "tokens.html", "pin.txt", "last.txt"):
            self.assertNotRegex(self.index(), rf"password or key\]\({name}")
        for name in ("pin2.txt", "tok.txt", "tok2.txt"):
            self.assertRegex(self.index(), rf"password or key\]\({name}")
        self.assertNotIn("hunterZZ", self.index() + json.dumps(self.stored()))
        self.assertEqual(self.index().count("may hold a password or key]"), 27)
        self.assertIn("[Secret Santa | Pinboard; Maud | x](fine.csv)", self.index())


class Rows(Case):
    """Tables in text: a row is a line, and an empty cell keeps its place, so that a sum stays under its heading."""
    ROWS = [["Client", "Old rate", "New rate"], ["Acme", "", "845"], ["Bolt", "700", ""], ["", "", "9"], ["", "", ""]]
    SEEN = "Before\nClient | Old rate | New rate\nAcme | | 845\nBolt | 700\n| | 9\nAfter"

    def word(self, rows):
        return "<w:tbl><w:tblPr/>" + "".join('<w:tr w:rsidR="1"><w:trPr/>' + "".join(f"<w:tc><w:tcPr/><w:p><w:r><w:t>{c}</w:t></w:r></w:p></w:tc>" for c in r) + "</w:tr>" for r in rows) + "</w:tbl>"

    def docx(self, body, name="a.docx"):
        return self.read(pack({"word/document.xml": f"<w:p><w:t>Before</w:t></w:p>{body}<w:p><w:t>After</w:t></w:p>"}), name)

    def page(self, rows, cell="td"):
        return "<p>Before</p><table class=x>\n<tbody>" + "\n".join("<TR>" + "".join(f"<{cell}><p>{c}</p></{cell}>" for c in r) + "</TR>" for r in rows) + "</tbody></table><p>After</p>"

    def test_in_word(self):
        self.assertEqual(self.docx(self.word(self.ROWS)), self.SEEN)

    def test_in_slides(self):
        table = "<a:tbl>" + "".join('<a:tr h="1">' + "".join(f"<a:tc><a:txBody><a:p><a:r><a:t>{c}</a:t></a:r></a:p></a:txBody><a:tcPr/></a:tc>" for c in r) + "</a:tr>" for r in self.ROWS) + "</a:tbl>"
        self.assertEqual(self.read(pack({"ppt/slides/slide1.xml": f"<a:p><a:t>Before</a:t></a:p>{table}<a:p><a:t>After</a:t></a:p>"}), "a.pptx"), self.SEEN)

    def test_in_open_document_text(self):
        rows = "".join("<table:table-row>" + "".join(f"<table:table-cell><text:p>{c}</text:p></table:table-cell>" if c else "<table:table-cell/>" for c in r) + "</table:table-row>" for r in self.ROWS)
        self.assertEqual(self.read(pack({"content.xml": f'<text:p>Before</text:p><table:table table:name="T"><table:table-column/>{rows}</table:table><text:p>After</text:p>'}), "a.odt"), self.SEEN)

    def test_in_web_pages_and_mail(self):
        self.assertEqual(self.read(self.page(self.ROWS).encode(), "a.html"), self.SEEN)
        self.assertEqual(self.read(self.page(self.ROWS, "th").replace("</th>", "").replace("</TR>", "").encode(), "b.html"), self.SEEN)
        self.assertTrue(self.read(bytes(mail(None, html=self.page(self.ROWS))), "a.eml").endswith(self.SEEN))

    def test_in_rich_text(self):
        rows = "".join(r"\trowd\cellx1\cellx2\pard\intbl " + "".join(c + r"\cell " for c in r) + r"\row" for r in self.ROWS).replace("Acme", r"Acme\par Ltd")
        self.assertEqual(self.read((r"{\rtf1 Before\par " + rows + r"\pard After\par}").encode(), "a.rtf"), self.SEEN.replace("Acme", "Acme Ltd"))

    def test_find_shows_the_row(self):
        self.docx("<w:p><w:t>terms</w:t></w:p>" * 20 + self.word(self.ROWS))
        self.assertIn("\n    Acme | | 845\n", self.run_tool("find", "845"))

    def test_merged_cells_keep_the_columns_in_step(self):
        c = "<w:tc>{}<w:p><w:t>{}</w:t></w:p></w:tc>".format
        self.assertEqual(self.docx("<w:tbl><w:tr>" + c("", "a") + c("", "b") + c("", "c") + "</w:tr><w:tr>" + c('<w:tcPr><w:gridSpan w:val="2"/></w:tcPr>', "wide") + c("", "1") + "</w:tr>"
                                   '<w:tr><w:trPr><w:gridBefore w:val="2"/></w:trPr>' + c("", "2") + "</w:tr></w:tbl>"), "Before\na | b | c\nwide | | 1\n| | 2\nAfter")
        html = b"<table><tr><td>a<td>b<td>c<tr><td colspan=2 rowspan='2'>wide<td>1<tr><td>2<tr><td>x<td>y<td>3</table>"
        self.assertEqual(self.read(html, "a.html"), "a | b | c\nwide | | 1\n| | 2\nx | y | 3")

    def test_a_table_for_the_layout_stays_text(self):
        inner = self.page(self.ROWS)
        out = self.read(f"<table><tr><td>&nbsp;</td><td>{inner}</td><td></td></tr><tr><td></td><td><p>Bye</p><p>Bo</p></td></tr><tr><td> </td></tr></table>".encode(), "a.html")
        self.assertEqual(out, self.SEEN + "\nBye\nBo")
        out = self.read(f"<table><tr><td>Menu</td><td>{inner}</td></tr></table>".encode(), "b.html")
        self.assertEqual(out, "Menu\n" + self.SEEN)

    def test_in_a_pdf(self):
        t = tool()
        page = ("     Rates\n\n     Client                    Old rate                New rate\n\n     Acme                                              845\n     Bolt                      700\n     Unit                                              9\n"
                "     This is a long line of text that runs over the whole width of the page, from left to right.\n")
        self.assertEqual(t.narrow(page).replace(t.GAP, " "), "Rates\n\nClient    Old rate    New rate\n\nAcme                  845\nBolt      700\nUnit                  9\n"
                         "This is a long line of text that runs over the whole width of the page, from left to right.\n")

    @unittest.skipUnless(shutil.which("pdftotext"), "needs pdftotext")
    def test_in_a_real_pdf(self):
        at = "".join(f"BT /F1 10 Tf {60 + 150 * x} {700 - 20 * y} Td ({c}) Tj ET\n" for y, r in enumerate(self.ROWS) for x, c in enumerate(r) if c)
        pdf = ("%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]/Contents 4 0 R"
               f"/Resources<</Font<</F1<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>>>>>>>endobj\n4 0 obj<</Length {len(at)}>>stream\n{at}endstream endobj\ntrailer<</Root 1 0 R>>\n").encode()
        for name, data in (("a.pdf", pdf), ("a.eml", bytes(mail(files=[("a.pdf", pdf, "application/pdf")])))):
            out = self.read(data, name).splitlines()
            head, acme, bolt = (next(x for x in out if w in x) for w in ("Client", "Acme", "Bolt"))
            self.assertTrue("845" in acme and "700" in bolt and "New" in head, out)
            self.assertLess(abs(acme.index("845") - head.index("New")), 4, out)
            self.assertLess(abs(bolt.index("700") - head.index("Old")), 4, out)
            self.assertLess(len(head), 45)


class Limits(Case):
    """Small files made to take all the time or memory there is."""
    SHEET = "xl/worksheets/sheet1.xml"

    def quick(self, data, name="a.xlsx", seconds=8, size=None):
        t = tool()
        self.save(name, data)
        start = time.process_time()
        out = t.look(self.root / name)
        t.head(self.root / name)
        self.assertLess(time.process_time() - start, seconds)
        return out

    def test_a_row_of_countless_empty_cells(self):
        self.assertTrue(self.quick(pack({self.SHEET: "<worksheet><sheetData><row>" + "<c/>" * 400_000 + "</row>"}))[2])
        self.assertTrue(self.quick(pack({self.SHEET: "<worksheet><sheetData><row>" + '<c r="A1"/>' * 4_000_000 + "</row>"}))[2])

    def test_awkward_number_formats(self):
        styles = '<styleSheet><numFmts><numFmt numFmtId="200" formatCode="{}"/></numFmts><cellXfs>' + '<xf numFmtId="200"/>' * 5000 + "</cellXfs></styleSheet>"
        for code in ("[" * 100_000, "0" * 1_000_000, "[h" * 50_000, "0-" * 50_000):
            self.assertIn("0" if "h" in code else "1", self.quick(pack({"xl/styles.xml": styles.format(code), self.SHEET: "<row>" + '<c><v>1</v></c>' * 900 + "</row>"}))[0])

    def test_a_cell_far_out_to_the_right(self):
        self.assertEqual(self.quick(pack({self.SHEET: '<row><c r="' + "A" * 400_000 + '1"><v>845</v></c></row>'}))[0].strip(), "845")

    def test_a_long_string_used_by_many_cells(self):
        shared = "<sst><si><t>" + "word " * 2_000_000 + "</t></si></sst>"
        out = self.quick(pack({"xl/sharedStrings.xml": shared, self.SHEET: "<row>" + '<c t="s"><v>0</v></c>' * 2000 + "</row>"}))
        self.assertTrue(out[2])
        self.assertLessEqual(len(out[0]), 20_000_000)
        out = self.quick(pack({"xl/sharedStrings.xml": shared, self.SHEET: '<row><c t="s"><v>0</v></c></row>'}))
        self.assertLessEqual(len(out[0].strip()), 32_767)

    def test_alphabets_that_are_not_alphabets(self):
        for name in ("punycode", "idna", "unicode_escape", "zlib_codec"):
            out = self.quick(f"From: a@b.test\nTo: c@d.test\nContent-Type: text/plain; charset={name}\n\n".encode() + b"a" * 400_000 + b"-" + b"aaaaaaaaab" * 40_000, "a.eml")
            self.assertIn("aaaa", out[0])

    def test_mail_in_mail_in_mail(self):
        head = b"From: a@b.test\nTo: c@d.test\nSubject: zebra\nContent-Type: multipart/mixed; boundary=b0\n\n"
        nest = b"".join(b"--b%d\nContent-Type: multipart/mixed; boundary=b%d\n\n" % (i, i + 1) for i in range(300))
        self.assertIn("zebra", self.quick(head + nest + b"--b300\n\n" + b"\n" * 1_000_000, "a.eml")[0])
        many = b"".join(b"--b0\nContent-Type: text/plain\n\nword %d\n" % i for i in range(3000))
        out = self.quick(head + many + b"--b0--\n", "b.eml")
        self.assertIn("word 2999", out[0])
        self.assertFalse(out[2])

    def test_a_long_line_in_the_report_of_a_mail_server(self):
        head = b"From: a@b.test\nTo: c@d.test\nContent-Type: multipart/report; boundary=X\n\n--X\nContent-Type: message/delivery-status\n\nReporting-MTA: dns; x.test\n\n"
        out = self.quick(head + b"Final-Recipient: zebra\nStatus: \xe9" + b" long text" * 40_000 + b"\n\n--X--\n", "a.eml")
        self.assertIn("Final-Recipient: zebra\nStatus: ", out[0])

    def test_a_file_that_takes_too_long_counts_as_partly_read(self):
        t = tool()
        t.PATIENCE = 0
        self.save("a.xlsx", RATES), self.save("a.eml", bytes(mail(files=[("a.xlsx", RATES, "application/octet-stream")])))
        self.assertTrue(t.look(self.root / "a.xlsx")[2])
        self.assertTrue(t.look(self.root / "a.eml")[2])
        self.assertIn("Hello", t.look(self.root / "a.eml")[0])

    def test_find_names_a_file_it_read_only_in_part(self):
        self.save("a.xlsx", pack({self.SHEET: "<row><c><v>845</v></c></row><row>" + "<c/>" * 20_000 + "</row>"})), self.run_tool("init")
        self.assertRegex(self.run_tool("find", "zebra"), r"(?m)^Searched only in part.*: a\.xlsx$")
        self.assertIn("only a part", self.run_tool("read", "a.xlsx"))
        out = self.run_tool("find", "845")
        self.assertIn("a.xlsx | ", out)
        self.assertRegex(out, r"(?m)^Searched only in part.*: a\.xlsx$")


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
        both = self.read(bytes(mail("Rate is 845", html="<p>The rate is <b>845</b></p>")), "a.eml")
        self.assertIn("Rate is 845", both)
        self.assertNotIn("The rate", both)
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

    def test_attached_files_are_named_before_pictures_in_the_text_and_small_logos_not_at_all(self):
        logo = mail(None, html="<p>Hi <img src=cid:x></p>")
        logo.add_related(b"\x89PNG\0" * 5000, "image", "png", cid="<x>", filename="logo.png", disposition="inline")
        self.save("a.eml", bytes(logo)), self.save("b.eml", bytes(mail(files=[("scan.jpg", b"\xff\xd8\0", "image/jpeg")]))), self.run_tool("init")
        small = mail(None, html="<p>Hi <img src=cid:x></p>")
        small.add_related(b"\x89PNG\0", "image", "png", cid="<x>")
        self.save("c.eml", bytes(small))
        self.assertIn("Not searchable inside: b.eml (scan.jpg), a.eml (logo.png)\n", self.run_tool("find", "zebra"))

    def alternative(self, *parts):
        head = "From: a@b.test\nTo: c@d.test\nSubject: S\nContent-Type: multipart/alternative; boundary=X\n\n"
        return (head + "".join(f"--X\nContent-Type: {kind}\n\n{body}\n" for kind, body in parts) + "--X--\n").encode()

    def test_an_invitation_keeps_its_time_and_place(self):
        event = ("BEGIN:VCALENDAR\nBEGIN:VTIMEZONE\nBEGIN:STANDARD\nDTSTART:19701025T030000\nEND:STANDARD\nEND:VTIMEZONE\nBEGIN:VEVENT\nSUMMARY:Rates\\, again\nDTSTART;TZID=Europe/Berlin:20260301T140000\nDTEND:20260301T150000Z\n"
                 "LOCATION:Room Ze\n bra\nDESCRIPTION:Bring the\\nlease\nBEGIN:VALARM\nDESCRIPTION:Reminder\nEND:VALARM\nEND:VEVENT\nEND:VCALENDAR")
        out = self.read(self.alternative(("text/plain", "You are invited."), ("text/html", "<p>You are invited.</p>"), ("text/calendar; method=REQUEST", event)), "a.eml")
        self.assertTrue(out.endswith("\nYou are invited.\nSummary: Rates, again\nStart: 2026-03-01 14:00 Europe/Berlin\nEnd: 2026-03-01 15:00 UTC\nLocation: Room Zebra\nDescription: Bring the lease"), out)
        for gone in (event.replace("BEGIN:VCALENDAR", "BEGIN:VCALENDAR\nMETHOD:CANCEL"), event.replace("BEGIN:VEVENT", "BEGIN:VEVENT\nSTATUS:CANCELLED")):
            self.assertIn("\nCANCELLED\nSummary: Rates, again\n", self.read(self.alternative(("text/plain", "x"), ("text/calendar", gone)), "b.eml"))

    def test_a_web_page_that_says_more_wins_from_the_plain_version(self):
        out = self.read(self.alternative(("text/plain", "This mail needs an HTML viewer."), ("text/html", "<table><tr><td>Acme</td><td>845</td></tr></table>")), "a.eml")
        self.assertIn("Acme | 845", out)
        self.assertNotIn("viewer", out)
        self.assertIn("ends in May", self.read(self.alternative(("text/plain", "See the web version"), ("text/html", "<p>The contract with Acme ends in May unless we both sign</p>")), "b.eml"))

    def test_the_version_for_google_is_left_out(self):
        amp = ("text/x-amp-html", "<style>x{}</style><p>dynamic 999 one two three four five six seven</p>")
        out = self.read(self.alternative(("text/plain", "See the web version"), amp, ("text/html", "<p>Rate 845</p>")), "a.eml")
        self.assertIn("Rate 845", out)
        self.assertNotIn("999", out)
        self.assertNotIn("999", self.read(self.alternative(("text/plain", "Rate 845"), amp), "b.eml"))

    def test_words_are_not_split_by_their_looks(self):
        out = self.read(b"From: a@b.test\nTo: c@d.test\nContent-Type: text/html\n\n<p>Day ra<b>te</b> 8<span class=x>45</span></p><p>Zah&shy;lung</p>", "a.eml")
        self.assertIn("Day rate 845\nZahlung", out)
        self.put("p.html", "<p>Day ra<b>te</b></p>")
        self.assertIn("Day rate", self.run_tool("read", "p.html"))

    def test_files_that_are_not_what_their_name_says(self):
        files = [("photo.txt", b"\xff\xd8\xff\xe0\0\x10JFIF" * 9, "image/jpeg"), ("rates.pdf", self.excel(RATES), "application/pdf"), ("rates.xls", self.excel(RATES), "application/vnd.ms-excel"),
                 ("page.xls", b"<html><table><tr><td>Pell</td><td>77</td></tr></table>", "application/vnd.ms-excel"), ("a.zip", pack({"x.txt": "y"}), "application/zip"), ("b.csv", pack({"x.txt": "y"}), "text/csv")]
        out = self.read(bytes(mail(files=files)), "a.eml")
        self.assertIn("Not searchable inside: a.eml (photo.txt, a.zip, b.csv)", out)
        self.assertEqual(out.count("Acme | 845"), 2)
        self.assertIn("Pell | 77", out)
        self.save("x.txt", b"\x89PNG\0\1"), self.save("y.csv", pack({"x.txt": "y"}))
        self.assertRegex(self.run_tool("find", "zebra"), r"Not searchable, look if it matters: x\.txt, y\.csv")

    @staticmethod
    def excel(data):
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            return pack({"[Content_Types].xml": "<Types/>", **{n: z.read(n) for n in z.namelist()}})

    def test_a_body_that_could_not_be_decoded_is_named(self):
        head = "From: a@b.test\nTo: c@d.test\nSubject: S\n"
        part = "--X\nContent-Type: text/plain\nContent-Transfer-Encoding: base64\n\nUmF0ZSBpcyA4NDU=\n--X--\n"
        bodies = [head + "Content-Type: multipart/mixed\n\n" + part, head + "Content-Type: multipart/mixed; boundary=Y\n\n" + part, head + "Content-Transfer-Encoding: x-zoo\n\nabc",
                  head + "Content-Transfer-Encoding: base64\n\nabcde", head + "Content-Type: text/plain; charset=no-such\n\ngr\xfcn", head + "\n\0\1\2"]
        for i, body in enumerate(bodies):
            self.assertIn(f"Not searchable inside: {i}.eml (the message itself)", self.read(body.encode("latin-1"), f"{i}.eml"))

    def test_several_mails_in_one_file(self):
        one = "From b@x.test Tue Mar  3 10:00:00 2026\nFrom: a@b.test\nTo: c@d.test\nSubject: {}\nContent-Transfer-Encoding: base64\n\n{}\n".format
        data = one("one", base64.b64encode(b"first rate 845").decode()) + one("two", base64.b64encode(b"second rate 999").decode())
        for name in ("a.eml", "b.mbox"):
            out = self.read(data.encode(), name)
            self.assertIn("Subject: one", out)
            self.assertIn("first rate 845", out)
            self.assertIn("Subject: two", out)
            self.assertIn("second rate 999", out)

    def test_letters_labelled_as_another_alphabet(self):
        head = "From: a@b.test\nTo: c@d.test\nContent-Type: text/plain; charset=iso-8859-1\n\n"
        self.assertIn("Gültig ab 1. März", self.read((head + "Gültig ab 1. März").encode(), "a.eml"))

    def test_a_very_long_list_of_people(self):
        to = ",\n ".join(f"=?utf-8?Q?J=C3=B6rg{i}?= <p{i}@x.test>" for i in range(600))
        self.assertIn("Jörg599 <p599@x.test>", self.read(f"From: a@b.test\nTo: {to}\n\nbody".encode(), "a.eml"))

    @unittest.skipUnless(os.name == "posix", "needs a shell script")
    def test_attached_pdfs_share_one_time_limit_and_leave_nothing_behind(self):
        fake, seen = self.root / "bin/pdftotext", self.root / "seen"
        self.save("bin/pdftotext", b'#!/bin/sh\nif [ "$1" = - ]; then exit 1; fi\ndirname "$1" > "$SEEN"\nexec sleep 30\n'), fake.chmod(0o755)
        self.save("docs/a.eml", bytes(mail(files=[(f"{i}.pdf", b"%%PDF-1.4\n%d" % i, "application/pdf") for i in range(9)])))
        env = {**os.environ, "PATH": f"{fake.parent}{os.pathsep}{os.environ['PATH']}", "SEEN": str(seen)}
        code = "import importlib.machinery as m, sys; t = m.SourceFileLoader('t', sys.argv[1]).load_module(); t.PDF_PATIENCE = 2; print(t.look(sys.argv[2])[1])"
        start = time.time()
        out = subprocess.run([sys.executable, "-W", "ignore", "-B", "-c", code, str(test_folders.TOOL), str(self.root / "docs/a.eml")], env=env, capture_output=True, text=True)
        self.assertLess(time.time() - start, 15)
        self.assertIn("8.pdf", out.stdout, out.stderr)
        self.run_tool("init", "docs")
        seen.unlink()
        run = subprocess.Popen([sys.executable, str(test_folders.TOOL), "find", "zebra"], cwd=self.root / "docs", env=env, stdout=subprocess.DEVNULL)
        while not (seen.exists() and seen.read_text().strip()) and time.time() - start < 30:
            time.sleep(0.05)
        self.assertTrue(os.path.isdir(seen.read_text().strip()))
        run.terminate()
        self.assertNotEqual(run.wait(10), 0)
        self.assertFalse(os.path.exists(seen.read_text().strip()))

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
        body = ('<w:p><w:pPr><w:tabs><w:tab w:val="left" w:pos="720"/></w:tabs></w:pPr><w:r><w:t>Rent:</w:t><w:tab/><w:t>900</w:t><w:br/><w:t>10</w:t><w:noBreakHyphen/><w:t>12</w:t><w:ptab w:alignment="right"/><w:t>no\u00adte</w:t></w:r>'
                '<w:drawing><wp:posOffset>-914400</wp:posOffset></w:drawing></w:p>')
        self.assertEqual(self.read(pack({"word/document.xml": body}), "a.docx"), "Rent: 900\n10-12 note")


    def test_a_text_box_is_read_once(self):
        box = "<w:txbxContent><w:p><w:t>boxed</w:t></w:p></w:txbxContent>"
        body = f"<w:p><mc:AlternateContent><mc:Choice>{box}</mc:Choice><mc:Fallback>{box}</mc:Fallback></mc:AlternateContent></w:p><w:p><w:t>after</w:t></w:p>"
        self.assertEqual(self.read(pack({"word/document.xml": body}), "a.docx"), "boxed\nafter")


class Clauses(Case):
    """The numbers that Word counts itself, so that "see clause 11.2" can be followed."""
    LEVELS = [("decimal", "%1."), ("decimal", "%1.%2"), ("lowerLetter", "(%3)"), ("lowerRoman", "%4)"), ("upperRoman", "%5"), ("bullet", "\uf0b7")]
    NUM = '<w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num>'

    def abstract(self, levels=LEVELS, more={}, start=1):
        return '<w:abstractNum w:abstractNumId="0">' + "".join(f'<w:lvl w:ilvl="{i}" w:tplc="1"><w:start w:val="{start}"/><w:numFmt w:val="{kind}"/>{more.get(i, "")}<w:lvlText w:val="{text}"/><w:rPr/></w:lvl>' for i, (kind, text) in enumerate(levels)) + "</w:abstractNum>"

    def doc(self, paragraphs, abstract=None, nums=NUM, styles="", name="a.docx"):
        body = "".join(f"<w:p>{'<w:pPr>' + p + '</w:pPr>' if p else ''}<w:r><w:t>{text}</w:t></w:r></w:p>" for p, text in paragraphs) if isinstance(paragraphs, list) else paragraphs
        return self.read(pack({"word/document.xml": body, "word/numbering.xml": f"<w:numbering>{abstract or self.abstract()}{nums}</w:numbering>", "word/styles.xml": f"<w:styles>{styles}</w:styles>"}), name)

    @staticmethod
    def at(level, num=1):
        return f'<w:numPr><w:ilvl w:val="{level}"/><w:numId w:val="{num}"/></w:numPr>'

    def test_levels_letters_and_bullets(self):
        a = self.at
        paragraphs = [(a(0), "Term"), (a(1), "x"), (a(1), "x"), (a(2), "x"), (a(2), "x"), (a(3), "x"), ("", "Between"), (a(0, 0), "None"), (a(4), "x"), (a(5), "x"), (a(0), "Rate"), (a(1), "x"), (a(2), "x")]
        self.assertEqual(self.doc(paragraphs), "1. Term\n1.1 x\n1.2 x\n(a) x\n(b) x\ni) x\nBetween\nNone\nI x\n- x\n2. Rate\n2.1 x\n(a) x")

    def test_clause_eleven_from_a_style(self):
        level = {0: '<w:pStyle w:val="H1"/>', 1: '<w:pStyle w:val="H2"/>'}
        styles = ('<w:style w:type="paragraph" w:styleId="H1"><w:pPr><w:numPr><w:numId w:val="1"/></w:numPr></w:pPr></w:style><w:style w:type="paragraph" w:styleId="H2"><w:basedOn w:val="H1"/><w:pPr><w:numPr><w:ilvl w:val="1"/></w:numPr></w:pPr></w:style>'
                  '<w:style w:type="paragraph" w:styleId="Sub"><w:basedOn w:val="H2"/></w:style><w:style w:type="paragraph" w:styleId="Off"><w:basedOn w:val="H1"/><w:pPr><w:numPr><w:numId w:val="0"/></w:numPr></w:pPr></w:style>')
        s = '<w:pStyle w:val="{}"/>'.format
        out = self.doc([(s("H1"), f"Clause {i}") for i in range(1, 12)] + [(s("H2"), "Notice"), (s("Sub"), "Rate"), (s("Off"), "Plain")], self.abstract(more=level), styles=styles)
        self.assertTrue(out.endswith("10. Clause 10\n11. Clause 11\n11.1 Notice\n11.2 Rate\nPlain"), out)
        self.assertIn("11.2 Rate", self.run_tool("find", "11.2"))

    def test_starts_and_restarts(self):
        nums = self.NUM + '<w:num w:numId="2"><w:abstractNumId w:val="0"/><w:lvlOverride w:ilvl="0"><w:startOverride w:val="7"/></w:lvlOverride></w:num><w:num w:numId="3"><w:abstractNumId w:val="0"/></w:num>'
        a = self.at
        self.assertEqual(self.doc([(a(0), "x"), (a(0), "x"), (a(0, 2), "x"), (a(0, 2), "x"), (a(0, 3), "x")], nums=nums), "1. x\n2. x\n7. x\n8. x\n9. x")
        self.assertEqual(self.doc([(a(0), "x"), (a(1), "x"), (a(0), "x"), (a(1), "x")], self.abstract(more={1: '<w:lvlRestart w:val="0"/>'}, start=3), name="b.docx"), "3. x\n3.3 x\n4. x\n4.4 x")

    def test_legal_numbers_many_letters_and_a_level_of_its_own(self):
        abstract = self.abstract([("upperRoman", "Article %1."), ("decimalZero", "%1.%2"), ("upperLetter", "%3")], {1: "<w:isLgl/>"})
        nums = '<w:num w:numId="1"><w:abstractNumId w:val="0"/><w:lvlOverride w:ilvl="2"><w:lvl w:ilvl="2"><w:start w:val="26"/><w:numFmt w:val="upperLetter"/><w:lvlText w:val="%3:"/></w:lvl></w:lvlOverride></w:num>'
        a = self.at
        self.assertEqual(self.doc([(a(0), "x")] * 4 + [(a(1), "x"), (a(2), "x"), (a(2), "x"), (a(2), "x")], abstract, nums), "Article I. x\nArticle II. x\nArticle III. x\nArticle IV. x\n4.01 x\nZ: x\nAA: x\nBB: x")

    def test_no_number_rather_than_a_wrong_one(self):
        note = "\n[some numbers of clauses or lists are left out: they can't be told for certain]"
        a = self.at
        self.assertEqual(self.doc([(a(1), "x"), (a(0), "y"), (a(1), "z")]), "x\ny\nz" + note)
        self.assertEqual(self.doc([(a(0), "x"), (a(2), "x"), (a(1), "x"), (a(0), "x"), (a(1), "x")], name="e.docx"), "1. x\n(a) x\nx\n2. x\n2.1 x" + note)
        self.assertEqual(self.doc([(a(0), "x")], self.abstract([("chineseCounting", "%1.")]), name="b.docx"), "x" + note)
        self.assertEqual(self.doc([(a(0, 9), "x")], name="c.docx"), "x")
        self.assertEqual(self.doc([(a(0), "x"), (a("z"), "y")], self.abstract(start="z", more={0: '<w:lvlRestart w:val="-"/>'}), name="d.docx"), "0. x\ny")

    def test_a_number_made_to_be_huge_is_left_out(self):
        for i, abstract in enumerate((self.abstract([("decimal", "x" * 5000 + "%1")]), self.abstract([("upperLetter", "%1")], start=99999), self.abstract([("upperRoman", "%1" * 50)], start=3888))):
            out = self.doc([(self.at(0), "word")] * 50, abstract, name=f"h{i}.docx")
            self.assertLess(len(out), 500)
            self.assertIn("are left out", out)

    def test_legal_numbers_switched_off(self):
        abstract = self.abstract([("upperRoman", "%1."), ("decimal", "%1.%2")], {1: '<w:isLgl w:val="0"/>'})
        self.assertEqual(self.doc([(self.at(0), "x"), (self.at(1), "y")], abstract), "I. x\nI.1 y")

    def test_deleted_and_changed_paragraphs(self):
        a = self.at
        gone = a(0) + '<w:rPr><w:del w:id="1" w:author="Bo"/></w:rPr>'
        was = a(0) + '<w:pPrChange w:id="2"><w:pPr>' + a(1) + "</w:pPr></w:pPrChange>"
        self.assertEqual(self.doc([(a(0), "x"), (gone, ""), (was, "y")]), "1. x\n2. y")

    def test_in_a_table(self):
        self.assertEqual(self.doc(f"<w:tbl><w:tr><w:tc><w:p><w:pPr>{self.at(0)}</w:pPr><w:t>Rate</w:t></w:p></w:tc><w:tc><w:p><w:t>845</w:t></w:p></w:tc></w:tr></w:tbl>"), "1. Rate | 845")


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


    def test_slides(self):
        page = '<draw:page><draw:frame><draw:text-box><text:p>{}</text:p></draw:text-box></draw:frame></draw:page>'.format
        self.assertEqual(self.read(pack({"content.xml": page("Roof plan") + page("Costs 900<text:page-number>&lt;number&gt;</text:page-number>")}), "a.odp"), "Roof plan\nCosts 900")
        notes = '<presentation:notes draw:style-name="x"><draw:frame><draw:text-box><text:p>{}</text:p></draw:text-box></draw:frame></presentation:notes></draw:page>'.format
        self.assertEqual(self.read(pack({"content.xml": page("Roof").replace("</draw:page>", notes("say thanks")) + page("Costs").replace("</draw:page>", notes(""))}), "b.odp"), "Roof\nNotes: say thanks\nCosts")

    def test_one_with_a_password(self):
        out = self.read(pack({"content.xml": "\x01\x07zK\x90" * 99, "META-INF/manifest.xml": '<manifest:file-entry><manifest:encryption-data manifest:checksum="x"/></manifest:file-entry>'}), "a.ods")
        self.assertIn("password", out)
        self.assertNotIn("zK", out)


class Siblings(Case):
    """The same files under the names for macros, shows and templates."""
    def test_are_read_too(self):
        word, slide = {"word/document.xml": "<w:p><w:t>lease</w:t></w:p>"}, {"ppt/slides/slide1.xml": "<a:p><a:t>lease</a:t></a:p>"}
        for name in ("a.docm", "a.dotx", "a.dotm"):
            self.assertEqual(self.read(pack(word), name), "lease", name)
        for name in ("a.pptm", "a.ppsx", "a.ppsm", "a.potx"):
            self.assertEqual(self.read(pack(slide), name), "lease", name)
        for name in ("a.xlsm", "a.xltx", "a.xltm"):
            self.assertEqual(self.read(book(("S", [["lease"]])), name), "lease", name)


class Charts(Case):
    def test_read_says_when_a_file_has_them(self):
        line = "[has charts, and their figures can't be read]"
        chart = ("<c:chart><c:title><c:tx><c:rich><a:p><a:r><a:t>Rates </a:t></a:r><a:r><a:t>&amp; fees</a:t></a:r></a:p></c:rich></c:tx></c:title><c:plotArea><c:ser><c:tx><c:strRef><c:f>A!B1</c:f><c:strCache><c:pt idx='0'><c:v>North</c:v></c:pt></c:strCache></c:strRef></c:tx>"
                 "<c:cat><c:strRef><c:strCache><c:pt><c:v>2025</c:v></c:pt><c:pt><c:v>Acme</c:v></c:pt></c:strCache></c:strRef></c:cat><c:val><c:numRef><c:numCache><c:pt><c:v>845</c:v></c:pt></c:numCache></c:numRef></c:val></c:ser></c:plotArea></c:chart>")
        files = {"a.docx": {"word/document.xml": "<w:p><w:t>lease</w:t></w:p>", "word/charts/chart1.xml": chart}, "a.pptx": {"ppt/slides/slide1.xml": "<a:p><a:t>lease</a:t></a:p>", "ppt/charts/chart3.xml": chart, "ppt/charts/chartEx1.xml": ""},
                 "a.xlsx": {"xl/worksheets/sheet1.xml": '<row><c t="inlineStr"><is><t>lease</t></is></c></row>', "xl/charts/chart1.xml": chart}}
        for name, parts in files.items():
            self.assertEqual(self.read(pack(parts), name), "lease\nChart: Rates & fees; North; 2025; Acme\n" + line, name)
        self.assertEqual(self.read(pack({"content.xml": "<text:p>lease</text:p>", "META-INF/manifest.xml": '<manifest:file-entry manifest:full-path="Object 1/" manifest:media-type="application/vnd.oasis.opendocument.chart"/>'}), "a.odt"), "lease\n" + line)
        self.assertNotIn("hart", self.index())
        self.assertNotIn("charts", self.read(pack({"word/document.xml": "<w:p><w:t>lease</w:t></w:p>"}), "b.docx"))


class RichText(Case):
    def test_from_libreoffice(self):
        fonts = r"{\fonttbl" + "".join(r"{\f%d\froman\fcharset0 Liberation Serif{\*\falt Times New Roman};}" % i for i in range(200)) + "}"
        start = r"{\rtf1\ansi\ansicpg1252\deff4" + fonts + r"{\colortbl;\red0\green0\blue0;}{\stylesheet{\s0 Normal;}{\s1\sbasedon0 Heading 1;}}{\*\generator LibreOffice}{\info{\title T}{\author Bo}}"
        body = "\r\n".join((r"{\pard Lease for {\b Unit} 4 \u8211\'96 M\'fcller\par}", r"{\pict\pngblip 89504e47}Rent \u8364\'80900\tab paid\line \u321\'3f\'f3d\'9f? \{x\}\~y\par", r"Acme\cell 845\cell\row \u-10179?\u-8704?}"))
        self.save("a.rtf", (start + body).encode()), self.run_tool("init")
        self.assertIn("[Lease for Unit 4 – Müller; Rent €900 paid; ŁódŸ? {x} y;", self.index())
        self.assertEqual(self.read(self.root.joinpath("a.rtf").read_bytes(), "a.rtf"), "Lease for Unit 4 – Müller\nRent €900 paid\nŁódŸ? {x} y\nAcme | 845\n😀")


    def test_what_other_programs_write(self):
        out = self.read(rb"{\rtf1 G\'fcltig {\deleted old 700}{\revised\revdttm-2074015744 new} 845\par\trowd\intbl a\cell{\intbl\itap2 x\nestcell 845\nestcell{\nestrow}}\cell\row}" + b"\0", "a.rtf")
        self.assertIn("Gültig new 845\n", out)
        self.assertNotIn("700", out)
        self.assertRegex(out, r"x \| 845")
        fonts = rb"{\fonttbl{\f0\fcharset0 Arial;}{\f1\fnil\fcharset204{\*\fname Arial;}Arial CYR;}}"
        self.assertEqual(self.read(rb"{\rtf1\ansi\ansicpg1252" + fonts + rb"\f0 {\b \u8364 }845 {\f1\'c4\'ee\'e3} M\'fc\par}", "c.rtf"), "€845 Дог Mü")
        self.assertEqual(self.read(b"rate 845\n" + b"more words " * 20 + b"\0", "b.txt").split("\n")[0], "rate 845")


class WebPages(Case):
    def test_lines_and_comments(self):
        self.assertEqual(self.read(b"<title>Terms</title><!-- 5 > 3 left out --><h1>Rates</h1><p>One<br>two</p><ul><li>a < b and 5 > 3</li><li>x</li></ul>", "a.html"), "Terms\nRates\nOne\ntwo\na < b and 5 > 3\nx")

    def test_the_alphabet_it_names(self):
        self.assertEqual(self.read('<meta charset="iso-8859-2"><p>Zażółć</p>'.encode("iso-8859-2"), "a.html"), "Zażółć")
        self.assertEqual(self.read('<meta http-equiv="Content-Type" content="text/html; charset=windows-1251"><p>Договор</p>'.encode("cp1251"), "b.htm"), "Договор")
        self.assertEqual(self.read('<meta charset="iso-8859-2"><p>Zażółć</p>'.encode(), "c.html"), "Zażółć")

    def test_what_stands_side_by_side_is_not_glued_together(self):
        out = self.read(b"<p>845<sup>1</sup> $19<sup>99</sup> 1<sup>st</sup> <a>Home</a><a>Rates</a> <span>Rate</span><span>845</span> 8<span>45</span></p>", "a.html")
        self.assertEqual(out, "845 1 $19 99 1st Home Rates Rate 845 845")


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

    def test_letters_that_are_not_an_accent_away(self):
        self.put("a.txt", "Straße ılık Đường Łódź søt ΟΔΟΣ"), self.run_tool("init")
        for word in ("strasse", "STRAßE", "ilik", "duong", "lodz", "sot", "οδος", "ΟΔΟΣ", "οδοσ"):
            self.assertIn("a.txt", self.run_tool("find", word), word)


class Numbers(Case):
    def finds(self, *words):
        return set(re.findall(r"^(\w+)\.txt", self.run_tool("find", *words), re.M))

    def test_are_found_however_they_are_written(self):
        for name, text in {"plain": "costs 1250 a day", "comma": "costs 1,250 a day", "dot": "costs 1.250 a day", "space": "costs 1 250 a day", "thin": "costs 1\u202f250 a day", "swiss": "costs 1'250 a day", "euro": "costs €1,250.50 a day",
                           "cents": "costs 1250.5 a day", "german": "costs 1.250,50 a day", "round": "costs 1250.00"}.items():
            self.put(name + ".txt", text)
        self.run_tool("init")
        every = {"plain", "comma", "dot", "space", "thin", "swiss", "euro", "cents", "german", "round"}
        for typed in ("1250", "1,250", "1.250", "1 250", "€1250", "1'250", "1.250 €", "1250.00"):
            self.assertLessEqual(every - ({"euro", "cents", "german"} if typed.endswith(".00") else set()), self.finds(typed), typed)
        for typed in ("1,250.50", "1250.5", "1250.50", "1.250,50"):
            self.assertEqual(self.finds(typed), {"euro", "cents", "german"}, typed)

    def test_dates_and_phone_numbers_are_not_amounts(self):
        for name, text in {"date": "on 2.2026 and 01.02.2026", "phone": "call +49 151 234 567 or 030 123 456", "longer": "1 250 300 pieces", "list": "845,900,12"}.items():
            self.put(name + ".txt", text)
        self.run_tool("init")
        for typed in ("22026", "49151234567", "30123456", "1250"):
            self.assertEqual(self.finds(typed), set(), typed)
        self.assertEqual(self.finds("2.2026"), {"date"})
        self.assertEqual(self.finds("1250300"), {"longer"})
        self.assertEqual(self.finds("900"), {"list"})
        self.assertEqual(self.finds("-900"), {"list"})


class Upgrade(Case):
    def test_files_read_badly_before_are_read_again_and_nothing_else_changes(self):
        self.save("rates.xlsx", RATES), self.save("mail.eml", bytes(mail("Hello"))), self.save("pin.eml", bytes(mail("Your password: hunter2"))), self.save("a.docx", pack({"word/document.xml": "<w:p><w:t>LEASE</w:t></w:p>"}))
        self.put("c.txt", "text"), self.run_tool("init")
        self.run_tool("describe", "rates.xlsx", "Rates of Acme", "in force")
        page = self.root / "index.md"
        page.write_text(self.index().replace("* [LEASE](a.docx)", "* [My lease](a.docx) - ask Bo"), "utf-8")
        self.run_tool("update")
        state, f = self.stored(), self.root / ".archiver/state.json.gz"
        self.assertEqual(state.pop("reader"), 3)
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
        self.assertEqual(new["reader"], 3)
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
