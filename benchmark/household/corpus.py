#!/usr/bin/env python3
"""Build the "household" folder: one family's untidy Documents folder at two moments.

Everything is invented. Output is deterministic: same bytes, same modification times.

    pip install -r ../requirements.txt
    python3 corpus.py OUT_DIR

  OUT_DIR/before/       the folder on 30 June 2026
  OUT_DIR/after/        the same folder on 20 August 2026
  OUT_DIR/changes.json  every difference between the two, and what it overrules

Show a test agent only the folder and the questions, and tell it today's date: 20 August 2026.
The family's papers are in papers.py; writers.py turns them into files. Needs Python 3.12 or later.
"""
import collections
import json
import os
import pathlib
import sys

from papers import (BALANCE, BEFORE, BUDGET, D, ENERGY_NAMES, HEIM, HEIM_AUG, HOME, JOINT_NOW, KATRIN, KITCHEN, LAST_BALANCE, MARTIN, OWED, SCHOOL, STEFAN, US, File, add,
                    bank, budget_2026, energy_bill, gbp, heim, kitchen, make, monthly, payslip)
from writers import company, make_docx, make_pdf, make_receipt, stamp

AFTER = dict(BEFORE)
CHANGES = []


def log(kind, path, day, what, overrules=(), old="", new=""):
    for p in [path, *overrules]:
        assert p in AFTER or p in BEFORE, p
    CHANGES.append({k: v for k, v in dict(kind=kind, file=path, date=f"{day}", what=what, overrules=list(overrules), before=old, after=new).items() if v})


def new(path, when, text, kind, what, overrules=(), old="", now="", **opt):
    """when: (month, day, hour, minute) in 2026."""
    month, d, *clock = when
    day = D(2026, month, d)
    add(path, day, text, tree=AFTER, mtime=stamp(day, *clock), **opt)
    log(kind, path, day, what, overrules, old, now)


def rewrite(path, when, data, kind, what, overrules=(), old="", now=""):
    month, d, *clock = when
    day = D(2026, month, d)
    assert data != AFTER[path].data, path
    AFTER[path] = File(data, stamp(day, *clock))
    log(kind, path, day, what, overrules, old, now)


# ------------------------------------------------------------------ what quietly overrules an older paper

new("Emails saved/Important information about your crossing.eml", (7, 30, 15, 6), f"""
From: Norrland Ferries <bookings@example.com>
To: {KATRIN}
Subject: Important information about your crossing

Booking NF-6KQ27

Dear guest,

Because of work on the harbour lock, the times of some evening crossings change in August.

Port Merrow to Oosterhaven, Saturday 22 August 2026
New departure: 18.45
Check-in closes: 18.00
Arrival: Sunday 07.10

Your return crossing stays as booked. You do not need to do anything. If the new time does not suit you, you can move to another day free of charge until 15 August.

We wish you a pleasant crossing.
Norrland Ferries
""", "overrules", "Email in HTML from the ferry company: the crossing on 22 August leaves earlier. The calendar file and three copies of the booking (one of them inside an email) still have the old time. The return crossing is unchanged.",
    ["Holidays/NF-6KQ27.pdf", "Downloads/NF-6KQ27.pdf", "Emails saved/Your booking NF-6KQ27.eml", "Holidays/ferry.ics"],
    "leaves 20.30, check-in closes 19.45", "leaves 18.45, check-in closes 18.00", html=True, clock="14:58")

SWITCH = make_pdf(f"""
@ Cresswick Building Society; 1 Mutual Square, Lindon Cross LX1 2CB; Account 88-20417-6

> 22 July 2026

{US}

# CONFIRMATION OF YOUR NEW RATE

Balance on 1 September 2026, about | {gbp(OWED)}
New rate | 4.09% fixed
From | 1 September 2026
Until | 31 August 2031
Monthly payment | {gbp(monthly(OWED, 4.09, 276))}
First payment | 1 October 2026
Time left | 23 years
Fee | £0

## Paying back early

In each calendar year you may pay back up to 10% of the balance without a charge. Above that the charge is 4% until 31 August 2028, 3% until 31 August 2029, 2% until 31 August 2030 and 1% until 31 August 2031.

~ Ruth Osterley; Head of lending
""", D(2026, 7, 22))
new("Emails saved/all done.eml", (7, 22, 19, 12), f"""
From: Callum Verrey <callum.verrey@example.com>
To: {MARTIN}, {KATRIN}
Subject: all done

Hi both,

That went through this afternoon. Waiting paid off, they cut the longer ones again on Monday. Paper copy comes by post, the PDF is attached, have a look at page one and shout if anything is wrong.

You don't have to change the direct debit, Cresswick does that.

Have a good trip,
Callum
""", "overrules", "Email from the mortgage adviser. The message gives no figures; the attached PDF does: the family took a five-year fix, not the two years at 4.29% that Martin leaned towards in June, and at a lower rate than the 4.18% in the letter of May. The old rate still applies until 31 August 2026. The budget still has the old payment after August.",
    ["House/mortgage/new rates from Sept.pdf", "Emails saved/Re_ mortgage.eml", "House/mortgage/Mortgage offer 88-20417.pdf"],
    "4.64% until 31 August 2026; afterwards undecided, leaning towards two years at 4.29%", f"4.09% fixed from 1 September 2026 to 31 August 2031, {gbp(monthly(OWED, 4.09, 276))} a month",
    clock="18:54", attach=[("88-20417-6_conf.pdf", SWITCH)])

new("Downloads/schedule_8834120.pdf", (8, 4, 20, 33), f"""
@ Orrin Home Insurance; 60 Mast Street, Port Merrow PM2 8OH; Policy 8834120

# YOUR SCHEDULE

> 4 August 2026

Policy holders | Martin Aldous, Katrin Aldous
Property | {HOME}
Cover starts | 30 August 2026, 00.01
Cover ends | 29 August 2027
Building | £450,000
Contents | £70,000
Accidental damage | extended
Bicycles away from home | yes, up to £1,000 each
Claims in the last five years | 1, escape of water, January 2026
Premium | £341.75, paid in full by card on 4 August 2026

! You pay the first part of each claim | 
Any claim | £200
Escape of water | £600
Subsidence | £1,000

Building work above £30,000 must be reported to us before it starts.
""", "overrules", "New home insurance with another firm from 30 August 2026. Fernhill stays the insurer until 29 August 2026. The file name does not say what it is.",
    ["House/insurance/home insurance schedule.pdf", "sort me/home insurance schedule (1).pdf"],
    "Fernhill, excess £250, escape of water £450, £324.15 a year", "from 30 August 2026 Orrin, excess £200, escape of water £600, £341.75 a year")

rows, due = heim(HEIM_AUG, 50)
new("Phone photos/IMG_20260703_174855.jpg", (7, 3, 17, 48), f"""
{HEIM}

> Wernsbach, 29. Juni 2026

Frau Ingeborg Brehme
Zimmer 107

# Neue Entgelte ab 1. August 2026

Sehr geehrte Frau Brehme,

die Personalkosten sind erneut gestiegen. Ab dem 1. August 2026 gilt:

{rows}

Sie haben das Recht, den Vertrag zum 1. August 2026 zu kündigen.

~ Renate Kolbow; Renate Kolbow, Hausleitung
""", "overrules", "Phone photo of a German letter: the care home's prices go up for the second time this year.", ["sort me/Wehr_Schreiben_Entgelt.pdf", "Katrin/Mama/Rechnung April.pdf", "Emails saved/WG_ Rechnung Juni.eml", "Katrin/Mama/Kosten Mama 2026.xlsx"],
    "own share 2.112,65 EUR a month (since 1 March 2026)", f"own share {f'{due:,.2f}'.translate(str.maketrans(',.', '.,'))} EUR a month from 1 August 2026", look="photo", w=1080, size=25, clock="17:48:55")

new("Phone photos/DOC-20260714-WA0003.pdf", (7, 14, 21, 25), """
@ Pflegekasse Mittelland; Postfach 11 20, 00420 Wernsbach

> 8. Juli 2026
> Versichertennummer M 440 217 731

Frau Ingeborg Brehme

# Bescheid

Sehr geehrte Frau Brehme,

das Seniorenhaus Am Wehr hat für Sie am 27. Mai 2026 eine neue Begutachtung beantragt. Die Gutachterin war am 23. Juni 2026 bei Ihnen. Sie hat 71,75 Punkte ermittelt.

Ab dem 1. Mai 2026 gilt für Sie der Pflegegrad 4.

Der Leistungsbetrag, den wir an das Heim zahlen, steigt entsprechend. Ihr eigener Anteil an den Pflegekosten ändert sich dadurch nicht.

Gegen diesen Bescheid können Sie innerhalb eines Monats Widerspruch einlegen.

~ M. Harms; Pflegekasse Mittelland
""", "overrules", "German decision, sent on by phone, with a meaningless name: the care grade goes up. It counts from 1 May 2026.", ["Scans/scan0011.pdf", "Katrin/Mama/Scan Pflegekasse.pdf", "Katrin/Mama/Heimvertrag.pdf"], "Pflegegrad 3", "Pflegegrad 4")

new("Emails saved/Year 7, one more thing.eml", (8, 13, 16, 40), f"""
From: St Aldhelm's Academy Office <office@example.com>
To: {KATRIN}
Subject: Year 7, one more thing

Dear parents of our new Year 7,

I hope you are all having a good summer.

The roof of the main hall is not finished. The builders need the first days of September, and we do not want 180 new children between the diggers. The older years start as planned. Year 7 now comes on Monday 7 September, at 8.55, through the side gate on Friars Walk and not the main door. The canteen is open from that day.

If this causes you trouble with work, the school library is open for Year 7 from Thursday 3 September. Please book a place by email.

The uniform shop asks me to say that all orders have arrived.

Kind regards,
Annette Birch
School office
""", "overrules", "Email from the secondary school: Jonah's first day moves. The other years are not affected, and Elsie's school still starts on 3 September.", ["Kids/Jonah/st aldhelms welcome.pdf"],
    "Wednesday 2 September 2026, 8.40, main hall", "Monday 7 September 2026, 8.55, side gate on Friars Walk", clock="16:22")

rewrite(BUDGET, (8, 2, 21, 15), make(BUDGET, D(2026, 8, 2), budget_2026(savings=[400] * 7 + [250] * 5, mama=[392, 409] + [245] * 4 + [231] + [285] * 5, saving_note="250 from Aug, until the kitchen is paid")), "overrules",
        "Cells changed in the family budget, same file name: the monthly saving goes down from August and the share for Mama goes up. The mortgage row was not brought up to date. The what-if copy in Downloads (300) was never agreed.",
        ["Downloads/budget 2026 (Martin what if).xlsx"], "savings £400 a month, Mama £245", "savings £250 a month from August 2026, Mama £285")

rewrite(KITCHEN, (8, 12, 19, 40), make_docx(**kitchen(price="[-£14,380-]{+£15,145+}", start="[-14 September 2026-]{+5 October 2026+}", balance="[-£5,752-]{+£6,517+}", extra="- {+own circuit for the induction hob, with certificate+}\n",
        rev="Revision D, 11 August 2026", when=D(2026, 8, 11), units="dark blue, D-14", comment=("A change counts", "Martin Aldous", "Fine with both of us, price and date. Go ahead.", D(2026, 8, 12)))), "overrules",
        "Tracked changes in the kitchen agreement, same file name: a new price and a later start. Martin agrees in a comment. The page header says revision D.", ["House/kitchen/Re_ kitchen.eml"],
        "£14,380, work starts on 14 September 2026", "£15,145, work starts on 5 October 2026")

new("Phone photos/IMG_20260810_100926.jpg", (8, 10, 10, 9), """
Moss Aldous          10.8.26

Liver values a little high.

From tomorrow only HALF a tablet of Artiflex in the morning (25 mg), with food.

Blood test again on 21 September, 9.15.

~ S. Lindgren; Beck End Vets
""", "overrules", "Phone photo of the vet's handwritten note: half the dose.", ["Moss/tablets.docx", "Downloads/invoice 4688.pdf", "Moss/dog sitter.txt"], "Artiflex, one 50 mg tablet each morning", "half a tablet (25 mg) each morning from 11 August 2026",
    look="photo", family="hand", w=860, size=46, clock="10:09:26")

new("Scans/scan0058.pdf", (7, 10, 18, 2), """
@ Tax Office; Self Assessment, Lindon Cross LX1 1TX

> 7 July 2026
> Reference 51820 77364

Mrs Katrin Aldous

# Payments on account, 2025 to 2026

Dear Mrs Aldous,

We have your adviser's request of 26 May. We agree to it.

First payment, due 31 January 2026, paid | £643.20
Second payment, due 31 July 2026 | £288.60

If your tax for the year turns out higher, you pay the rest by 31 January 2027, with interest.

~ G Whitlam; Self Assessment
""", "overrules", "Scanned letter: the Tax Office agrees to a lower second payment on account. The bank export of July shows that it was paid.", ["Katrin/Tax/calculation 2024-25.pdf", "Emails saved/Fwd_ payments on account.eml"],
    "£643.20 due on 31 July 2026", "£288.60 due on 31 July 2026, paid on 30 July", look="scan")

# ------------------------------------------------------------------ decoys: they look like news and change nothing

new("Emails saved/Re_ Mama.eml", (7, 1, 22, 19), f"""
From: {STEFAN}
To: {KATRIN}
Subject: Re: Mama

Hallo Kati,

ich war heute bei ihr, es geht ihr gut, sie hat beim Rommé gewonnen und es dreimal erzählt.

Frau Tietz meinte im Flur, dass es im Sommer wieder teurer wird. Sie glaubt, dass wir dann bei ungefähr 2.600 im Monat landen. Schriftlich habe ich noch nichts. Vielleicht sollten wir uns doch noch einmal das Haus Abendruh ansehen?

Gruß
Stefan
""", "decoy", "Hearsay about the care home's new price (about 2.600 EUR). The letter that came two days later has the real figure, 2.250,95 EUR.", clock="22:19")

new("House/insurance/renewal invitation FH-2207-5519.pdf", (7, 24, 8, 47), f"""
@ Fernhill Insurance; Fernhill House, Port Merrow PM3 3FH; Policy FH-2207-5519

# YOUR HOME INSURANCE RENEWS SOON

> 20 July 2026

{US}

Your policy ends on 29 August 2026. We have prepared the next year for you:

Period | 30 August 2026 to 29 August 2027
Building | £436,000
Contents | £67,000
Premium | £398.20, in 12 instalments of £33.18
Any claim, you pay | £250
Escape of water, you pay | £450

You do not need to do anything. Your policy renews by itself.

If you do not want to renew, tell us before 29 August 2026.
""", "decoy", "Official letter that says the Fernhill policy renews by itself for £398.20. It did not: the family took another insurer on 4 August and Fernhill confirmed the end on 6 August.")

new("Kids/school/school day proposal.docx", (7, 6, 17, 15), f"""
{SCHOOL}

# A new school day?

6 July 2026

Dear families,

The governors would like to hear what you think of a new school day from September 2026:

! | Now | Proposal
Gate opens | 8.35 | 8.20
Lessons start | 8.45 | 8.30
School ends | 15.15 | 14.50

After school club would start at 14.50 and cost £13.00 an afternoon.

Please send us your view by 17 July. Nothing is decided. If the governors choose the new times we will write to every family before the holidays.

Mrs Okonjo-Bell, Head teacher
""", "decoy", "Proposal for new school hours at Marlbeck Primary. No letter followed before the holidays, so the old hours (8.45 to 15.15) and the club's £11.50 stand.", author="Marlbeck Primary School")

# ------------------------------------------------------------------ ordinary life

new("Emails saved/Policy FH-2207-5519.eml", (8, 6, 9, 31), f"""
From: Fernhill Insurance <service@example.com>
To: {MARTIN}
Subject: Policy FH-2207-5519

Dear Mr Aldous,

We have your message of 5 August. Your policy will not be renewed and ends on 29 August 2026 at midnight. The last instalment was taken on 3 August.

You have one claim in the last five years: H-90817, £1,870.00. Your new insurer may ask for this.

We are sorry to see you go.
Fernhill Insurance
""", "new", "Fernhill confirms that the old home insurance ends on 29 August 2026.", clock="09:17", cte="base64")

new("Bills/Halden june.pdf", (7, 9, 12, 20), energy_bill(len(ENERGY_NAMES), BALANCE)[0], "new", "Energy bill for April to June 2026.")
new("Downloads/payslip (2).pdf", (7, 28, 19, 3), payslip(D(2026, 7, 28), 41200)[0], "new", "Martin's payslip for July 2026.")
new("Downloads/transactions(4).csv", (8, 1, 10, 44), bank([(2026, 7)], LAST_BALANCE)[0], "new", "Joint account, July 2026. It shows the reduced tax payment of £288.60 on 30 July.")
new("Downloads/invoice 4801.pdf", (8, 10, 11, 32), """
@ Beck End Vets; 2 Beck End, Marlbeck MB5 2BE; Dr S Lindgren, Dr O Farrow

# INVOICE 4801

> 10 August 2026

Moss, owner K Aldous

Consultation | £51.00
Blood test, liver and kidney | £84.50
Total including VAT | £135.50

Weight 22.8 kg, well done. See the note from Dr Lindgren.
""", "new", "Vet's invoice for the blood test on 10 August. It points to the handwritten note and does not repeat the new dose.")
new("Phone photos/IMG_20260808_143327.jpg", (8, 8, 14, 33), make_receipt("THREADGOLD SCHOOL WEAR", D(2026, 8, 8), [("Blazer navy 34", "36.00"), ("Tie Priory", "7.50"), ("PE shirt x2", "28.00")], "Jonah", "uniform", "14:33:27"), "new", "Photo of the receipt for Jonah's uniform, £71.50.")
new("Downloads/NF-6KQ27 (1).pdf", (8, 17, 20, 58), BEFORE["Holidays/NF-6KQ27.pdf"].data, "copy", "The ferry booking of February downloaded again. Recent file date, old departure time (20.30).")

rewrite("to do.txt", (8, 16, 8, 20), """- MOT september
- blazer DONE
- mortgage DONE
- bus pass Jonah DONE (yearly one)
- fence: stain it, Birte has the tin
- easy saver, better rate somewhere?
- ring Loopline before October
- Moss: certificate at Beck End, Wed 19, 10.00
- euros
""".encode(), "edited", "The to do list brought up to date.")


def move(old, path, day, what):
    AFTER[path] = AFTER.pop(old)
    log("moved" if pathlib.PurePosixPath(old).name == pathlib.PurePosixPath(path).name else "renamed", path, day, f"Was `{old}`. {what}")


def delete(path, day, what):
    del AFTER[path]
    log("deleted", path, day, what)


move("sort me/Tailwind_renewal_doc3.pdf", "Moss/pet insurance 2026.pdf", D(2026, 7, 12), "Same content.")
move("Downloads/certificate (2).pdf", "Car/certificate (2).pdf", D(2026, 8, 16), "Same content.")
delete("House/kitchen/quote Aldgrove.pdf", D(2026, 7, 12), "Quote that was not chosen.")
delete("Downloads/Mortgage offer 88-20417 (1).pdf", D(2026, 7, 22), "Exact copy; the original is still in House/mortgage.")

# ------------------------------------------------------------------ write


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    out = pathlib.Path(sys.argv[1])
    for name in ("before", "after"):
        if (out / name).exists():
            sys.exit(f"{out / name} already exists. Remove it or choose another folder.")
    for name, tree in (("before", BEFORE), ("after", AFTER)):
        company.write_tree(out / name, tree)
        kinds = collections.Counter(p.rsplit(".", 1)[1] for p in tree)
        print(name, len(tree), "files", dict(sorted(kinds.items())), sum(len(f.data) for f in tree.values()) // 1024, "KB")
    path = out / "changes.json"
    path.write_text(json.dumps([dict(id=f"c{i}", **c) for i, c in enumerate(CHANGES, 1)], indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    os.utime(path, (stamp(D(2026, 8, 20)),) * 2)
    print(len(CHANGES), "changes", dict(collections.Counter(c["kind"] for c in CHANGES)))


if __name__ == "__main__":
    main()
