#!/usr/bin/env python3
"""Generate the 'messy' corpus, the questions and the answer key.

Everything is invented. Output is deterministic (fixed seed).
Usage: python3 generate.py OUT_DIR
  OUT_DIR/messy/          the files, laid out the way a busy small company leaves them
  OUT_DIR/questions.md    what test agents are asked
  OUT_DIR/key.json        the answers, computed from the same data that wrote the files
"""
import datetime as dt
import json
import pathlib
import random
import sys

R = random.Random(20261225)
OUT = pathlib.Path(sys.argv[1])
ROOT = OUT / "messy"
FILES = {}
_ref = 4100


def ref():
    global _ref
    _ref += R.randint(1, 9)
    return f"BS-{_ref}"


def put(path, text):
    assert path not in FILES, f"duplicate path {path}"
    FILES[path] = text.strip() + "\n"


FILLER = {
    "contract": [
        "The Studio will carry out the Services with the skill and care reasonably expected of a competent landscape practice.",
        "The Client will provide access to the site during normal working hours and will tell the Studio about known underground services.",
        "Drawings and planting schedules remain the property of the Studio until all sums due have been paid, after which the Client has a licence to use them on the site.",
        "Neither party is liable for delay caused by weather, supplier failure or any other event outside its reasonable control.",
        "Expenses are charged at cost. Any single expense above 250 needs the Client's agreement in advance.",
        "Changes to the scope must be agreed in writing. The Studio is not required to start changed work until that agreement is in place.",
        "Each party will keep the other's confidential information private and use it only for the purposes of this agreement.",
        "Disputes will first be raised between the named contacts, who will try to settle them within 15 working days.",
        "The Studio will hold professional indemnity cover for the duration of the Services.",
        "Plant failures reported within the first growing season will be reviewed on site by both parties.",
    ],
    "notes": [
        "Drainage at the north end is still slow after heavy rain. Priya to look at the falls again.",
        "Discussed bin store screening. No decision, client will come back to us.",
        "Agreed that deliveries should avoid school run times.",
        "Lighting is out of our scope but we should show the cable route on the drawing.",
        "Client asked for a simpler maintenance sheet, one side of A4.",
        "Tomas to send the updated levels to the engineer.",
        "Some concern about the gravel spreading onto the path. Edging detail to be revised.",
        "Photos from the visit are on Sam's phone, to be uploaded.",
        "Bench positions agreed in principle, exact spots to be marked on site.",
        "Next visit depends on the scaffold coming down.",
        "Irrigation quote felt high. Ask for a version without the controller.",
        "Client happy with the overall direction.",
    ],
    "email": [
        "Thanks again for the time on site last week.",
        "Let me know if anything here looks wrong.",
        "I am in the office on Thursday if it is easier to talk.",
        "Sorry for the slow reply, it has been a busy fortnight.",
        "The drawings we discussed are with Tomas and should be ready soon.",
        "Could you also check whether the side gate will be unlocked.",
    ],
    "policy": [
        "If something in here does not fit your situation, talk to Ingrid before you act on it.",
        "Vehicles must be booked on the shared calendar by the afternoon before.",
        "Report accidents and near misses on the same day, however small they seem.",
        "Site boots, gloves and high visibility vests are provided and must be worn on active sites.",
        "Laptops must lock after five minutes and must not be left in vehicles overnight.",
        "Claim expenses by the 25th to have them paid with that month's salary.",
        "Training requests are welcome at any time and are reviewed each quarter.",
        "Tell your project lead as early as you can when you are unwell.",
    ],
}


def fill(kind, n):
    return R.sample(FILLER[kind], n)


SUBJ = ["The upper terrace", "The lane boundary", "The service yard", "The main entrance", "The lower lawn", "The delivery route", "The seating area", "The retaining wall", "The west path", "The rain garden", "The car park edge", "The courtyard", "The slope behind the building", "The cycle shelter", "The tree pits"]
VERB = ["was checked against the latest drawing", "needs a second look before work continues", "is settling as expected", "came up again and was left open", "will be finished in the next phase", "was photographed for the file", "is waiting on a decision about materials", "drains well except in one corner", "should be kept clear while other trades are on site", "was simplified after the last review", "has been marked out with pegs and line"]
TAIL = ["and nobody raised a concern.", "so the sequence of work may change.", "which matches what was agreed on the last visit.", "although the levels still have to be confirmed.", "and the team will report back once it has dried out.", "because access was limited on the day.", "and the detail will be added to the drawing set.", "so no action is needed for now.", "while the remaining items are carried over.", "and the maintenance team has been told."]
CS = ["The Studio", "The Client", "Each party", "A subcontractor appointed under this agreement", "Any person visiting the site for either party"]
CV = ["must keep reasonable records of work carried out", "must follow the site rules that apply at the time", "must tell the other promptly about anything likely to cause delay", "may not transfer its obligations without written consent", "remains responsible for the acts of its own staff", "must take reasonable care of materials stored on site", "must return borrowed documents and keys when asked", "will cooperate with other contractors working nearby"]
CT = ["and will do so at its own cost.", "unless the parties agree otherwise in writing.", "for as long as the Services continue.", "and this obligation continues after the Services are complete.", "to the extent that the law allows.", "provided that it has been given the information it needs.", "except where the other party has caused the problem."]
PS = ["Everyone", "Project leads", "Staff working on site", "Anyone working from home", "New starters", "Drivers"]
PV = ["should check the shared calendar before making plans", "need to keep their contact details up to date", "are expected to leave shared spaces as they found them", "should raise concerns early rather than wait", "must follow the instructions of the site lead", "should store project files in the shared drive", "need to complete the short safety briefing"]
PT = ["so that colleagues know what to expect.", "and can ask Ingrid for help.", "even when the job is a small one.", "before the work begins.", "unless a project lead has agreed something different.", "because it protects the whole team."]


def para(kind, sentences):
    a, b, c = {"site": (SUBJ, VERB, TAIL), "legal": (CS, CV, CT), "staff": (PS, PV, PT)}[kind]
    return " ".join(f"{R.choice(a)} {R.choice(b)} {R.choice(c)}" for _ in range(sentences))


def paras(kind, n, sentences=5):
    return "\n\n".join(para(kind, sentences) for _ in range(n))


def nice(d):
    return f"{d.day} {d.strftime('%B %Y')}"


D = dt.date

# slug, name, base rate, final rate, end date, notice days, contact
CLIENTS = [
    ("orlow", "Orlow Dairy", 560, 560, D(2027, 3, 31), 30, "Hanne Orlow"),
    ("tessel", "Tessel Hotels", 640, 685, D(2027, 9, 30), 60, "Marcus Tell"),
    ("quayside", "Quayside Primary School", 520, 520, D(2026, 8, 31), 30, "Delia Marsh"),
    ("marrin", "Marrin Council", 590, 590, D(2028, 1, 31), 90, "Joan Abara"),
    ("denholm", "Denholm Care Homes", 575, 575, D(2026, 11, 30), 45, "Piotr Wills"),
    ("pell", "Pell & Osei LLP", 700, 735, D(2027, 6, 30), 30, "Ama Osei"),
    ("riverlot", "Riverlot Housing", 550, 550, D(2027, 12, 31), 90, "Leon Fairb"),
    ("finch", "Finch Brewery", 540, 540, D(2027, 2, 28), 30, "Greta Finch"),
]

# Where each client's stuff ended up, and how badly it is named.
HOMES = {
    "orlow": ["Clients/Orlow", "Downloads", "Sam's stuff"],
    "tessel": ["Clients/Tessel Hotels", "Desktop dump", "Old laptop backup/Documents"],
    "quayside": ["Shared/school job", "Desktop dump", "Downloads"],
    "marrin": ["Clients/Marrin council", "Shared", "Old laptop backup/Documents/misc"],
    "denholm": ["Shared/care homes", "New folder (2)", "Sam's stuff"],
    "pell": ["Clients/P&O", "Downloads", "New folder (2)"],
    "riverlot": ["Sam's stuff/riverlot", "Shared", "Desktop dump"],
    "finch": ["Clients/Finch", "New folder (2)", "Old laptop backup/Documents"],
}
_vague = {"n": 0}


def vague(stem):
    """A name that says little, the way scans and downloads arrive."""
    _vague["n"] += 1
    n = _vague["n"]
    return R.choice([f"scan{n:04d}", f"Document ({n})", f"IMG_text_{n}", f"{stem} copy {n}", f"untitled {n}"])


KEY = {}
signed_refs = {}


def contract(name, rate, notice, end, contact, status, r):
    body = "\n\n".join(f"{i}. {s}" for i, s in enumerate(fill("contract", 7), 5))
    return f"""SERVICES AGREEMENT
Ref: {r}
Between Brackenfield Studio and {name}
Client contact: {contact}

{paras("legal", 3)}

2. Fees. The Studio charges a day rate of {rate} EUR excluding VAT.

3. Term. This agreement ends on {nice(end)} unless extended in writing.

4. Notice. Either party may end this agreement early with {notice} days' written notice.

{body}

SCHEDULE OF GENERAL TERMS

{paras("legal", 12)}

SIGNATURES

{status}"""


for slug, name, r0, r1, end, notice, contact in CLIENTS:
    main, alt, alt2 = HOMES[slug]
    start = D(2024, R.randint(2, 9), R.randint(1, 28))
    # drafts and signed contract
    d_ref = ref()
    put(f"{alt}/{slug} contract draft.txt",
        contract(name, r0 - 30, 30, end, contact, "DRAFT for discussion. Not signed.", d_ref))
    v2_ref = ref()
    put(f"{main}/contract_final.txt",
        contract(name, r0 - 10, notice, end, contact, "Sent to client for signature. Not signed by the client. Replaced by a later version.", v2_ref))
    s_ref = ref()
    signed_refs[slug] = s_ref
    signed_text = contract(name, r0, 30 if slug == "riverlot" else notice, end if slug != "denholm" else D(2027, 11, 30),
                           contact, f"Signed by both parties on {nice(start)}. This version is in force.", s_ref)
    signed_name = {"tessel": "contract_final_v2.txt", "pell": "scan of signed.txt",
                   "marrin": "FINAL FINAL agreement.txt"}.get(slug, f"{slug} agreement.txt")
    put(f"{main if slug not in ('pell', 'finch') else alt}/{signed_name}", signed_text)
    if slug in ("tessel", "denholm", "orlow"):  # byte-identical duplicate somewhere else
        put(f"{alt2}/{vague('contract')}.txt", signed_text)

    # meeting notes
    for i in range(5):
        day = start + dt.timedelta(days=40 + i * 95 + R.randint(0, 20))
        lines = fill("notes", 5)
        if slug == "orlow" and i == 3:
            lines.insert(2, "Decision: hornbeam hedge is replaced by field maple along the lane. Supplier could not guarantee hornbeam stock. Hanne agreed on the day.")
        if slug == "orlow" and i == 1:
            lines.insert(1, "Decision: hedge along the lane will be hornbeam, replacing the earlier idea of beech.")
        if slug == "quayside" and i == 2:
            lines.insert(1, "Site contact for keys and access is still Delia Marsh.")
        nm = R.choice([f"notes {day.strftime('%a').lower()} {i+1} {slug[:3]}", f"{day.isoformat()} {slug} meeting", f"mtg {slug} {i+1}"])
        folder = R.choice([main, main, alt, alt2])
        put(f"{folder}/{nm}.txt", f"Meeting notes, {name}\nDate: {nice(day)}\nPresent: {contact}, {R.choice(['Sam', 'Priya', 'Tomas'])}\n\n" + "\n".join("- " + s for s in lines[:3]) + "\n\n" + paras("site", 4) + "\n\n" + "\n".join("- " + s for s in lines[3:]))

    # general emails
    for i in range(3):
        day = start + dt.timedelta(days=70 + i * 140 + R.randint(0, 25))
        put(f"{R.choice([main, alt, alt2])}/{R.choice(['RE_', 'FW_', ''])}{slug} email {i+1}.txt",
            f"From: {R.choice(['Sam Brack', 'Priya Nair', 'Tomas Vey'])}\nTo: {contact}\nDate: {nice(day)}\nSubject: {name}\n\n" + "\n\n".join(fill("email", 2)) + "\n\n" + paras("site", 2, 4) + "\n\n" + "\n\n".join(fill("email", 2)))

    # site reports
    for i in range(2):
        day = start + dt.timedelta(days=120 + i * 200)
        put(f"{R.choice([main, alt])}/{slug} site visit {i+1}.txt",
            f"SITE REPORT\nRef: {ref()}\nClient: {name}\nDate: {nice(day)}\n\n" + paras("site", 10) + "\n\n" + "\n\n".join(fill("notes", 6)))

# --- amendments and side letters: the facts that override the contracts
def letter(title, name, date, body, status):
    return f"{title}\nRef: {ref()}\nBrackenfield Studio and {name}\nDate: {nice(date)}\nStatus: {status}\n\n{body}\n\nAll other terms stay the same."


put("Desktop dump/amendment 1 tessel.txt", letter("AMENDMENT 1", "Tessel Hotels", D(2025, 2, 3), "The day rate in clause 2 becomes 660 EUR excluding VAT from 1 March 2025.", "Signed by both parties"))
put("Downloads/scan_20251114.txt", letter("AMENDMENT 2", "Tessel Hotels", D(2025, 11, 14), "The day rate in clause 2 becomes 685 EUR excluding VAT from 1 December 2025.", "Signed by both parties"))
put("Clients/Tessel Hotels/amendment 3 LATEST.txt", letter("AMENDMENT 3", "Tessel Hotels", D(2026, 5, 20), "The day rate in clause 2 becomes 720 EUR excluding VAT from 1 July 2026.", "Draft. Client has declined this change. Not signed"))
put("Clients/P&O/rate change letter.txt", letter("AMENDMENT 1", "Pell & Osei LLP", D(2025, 9, 1), "The day rate in clause 2 becomes 735 EUR excluding VAT from 1 October 2025.", "Signed by both parties"))
put("Shared/riverlot side letter.txt", letter("AMENDMENT 1", "Riverlot Housing", D(2025, 4, 22), "The notice period in clause 4 becomes 90 days for either party.", "Signed by both parties"))
put("New folder (2)/letter re term.txt", letter("AMENDMENT 1", "Denholm Care Homes", D(2025, 10, 6), "The end date in clause 3 is brought forward to 30 November 2026.", "Signed by both parties"))
put("Downloads/FW_ change of contact.txt", "From: Delia Marsh\nTo: Sam Brack\nDate: 9 February 2026\nSubject: Change of contact at Quayside\n\nHi Sam,\n\nI am leaving at half term. From 16 February the person for keys, access and anything on site is Robert Anand, the new site manager. Please copy him in from now on.\n\nIt has been a pleasure.\n\nDelia")

KEY["1"] = {"accept": ["685"], "note": "Amendment 2 signed; amendment 3 is an unsigned draft"}
KEY["2"] = {"accept": ["90"], "note": "Side letter overrides the 30 days in the signed contract"}
KEY["3"] = {"accept": ["Robert Anand"]}
KEY["4"] = {"accept": ["field maple"]}
KEY["5"] = {"accept": [signed_refs["pell"]]}
KEY["6"] = {"accept_all": ["Quayside", "Denholm"], "reject": ["Orlow", "Tessel", "Marrin", "Pell", "Riverlot", "Finch"]}

# --- invoices
invoices, no = [], 700
for slug, name, r0, r1, *_ in CLIENTS:
    for i in range(6):
        no += R.randint(1, 4)
        day = D(2025, 1, 10) + dt.timedelta(days=i * 88 + R.randint(0, 18))
        net = r0 * R.randint(3, 19)
        invoices.append(dict(slug=slug, name=name, no=f"INV-{no}", day=day, net=net, vat=round(net * .21, 2)))
unpaid = {"finch": [3, 5], "marrin": [5], "orlow": [4]}
for slug, *_ in CLIENTS:
    mine = [v for v in invoices if v["slug"] == slug]
    for i, v in enumerate(mine):
        v["paid"] = i not in unpaid.get(slug, [])
        main, alt, alt2 = HOMES[slug]
        folder = R.choice(["Finance 2025", "finance/invoices", "finance", alt, "Downloads"])
        nm = R.choice([v["no"], f"invoice {slug} {v['day'].strftime('%b').lower()} {i}", f"{v['no']} {slug}", vague("invoice")])
        text = f"INVOICE {v['no']}\nBrackenfield Studio\nBill to: {v['name']}\nIssue date: {nice(v['day'])}\nDue: 30 days\n\nLandscape services, {v['net'] // dict((c[0], c[2]) for c in CLIENTS)[slug]} days\nNet: {v['net']}.00 EUR\nVAT 21%: {v['vat']:.2f} EUR\nTotal: {v['net'] + v['vat']:.2f} EUR\n\nPlease quote the invoice number with your payment."
        put(f"{folder}/{nm}.txt", text)
        if R.random() < .3:
            put(f"{R.choice(['Desktop dump', 'New folder (2)', 'finance/to sort'])}/{v['no']} (1).txt", text)
# payments ledger, split by half-year; an outdated export sits next to it
paid = sorted((v for v in invoices if v["paid"]), key=lambda v: v["day"])


def ledger(rows):
    return "payment_date,invoice,client,net_eur\n" + "\n".join(
        f"{(v['day'] + dt.timedelta(days=R.randint(12, 40))).isoformat()},{v['no']},{v['name']},{v['net']}" for v in rows)


half = len(paid) // 2
put("finance/payments received part 1.csv", ledger(paid[:half]))
put("Finance 2025/payments part 2 (to end June 2026).csv", ledger(paid[half:]))
put("finance/payments received OLD.csv", ledger(paid[:half - 9]))
f_unpaid = [v for v in invoices if v["slug"] == "finch" and not v["paid"]]
KEY["7"] = {"accept_all": [v["no"] for v in f_unpaid], "reject": [v["no"] for v in invoices if v["slug"] == "finch" and v["paid"]]}
den = [v for v in invoices if v["slug"] == "denholm" and v["day"].year == 2025]
KEY["8"] = {"accept": [str(sum(v["net"] for v in den))], "note": f"{len(den)} invoices; duplicates must not be counted twice"}
big = max((v for v in invoices if v["day"].year == 2025), key=lambda v: v["net"])
KEY["9"] = {"accept": [big["no"]], "note": f"net {big['net']}"}
assert sum(v["net"] == big["net"] for v in invoices if v["day"].year == 2025) == 1

# --- people
def handbook(year, days, carry, status):
    return f"STAFF HANDBOOK {year}\nRef: {ref()}\n\n\n{paras("staff", 8)}\n\nHolidays. Full-time staff have {days} days of paid leave a year, plus public holidays. Up to {carry} unused days can be carried into the next year.\n\n{paras("staff", 14)}\n\n" + "\n\n".join(fill("policy", 7)) + f"\n\nEdition status: {status}"


put("Old laptop backup/Documents/handbook.txt", handbook(2024, 24, 3, "In force from 1 January 2024. Replaced by the 2025 edition."))
put("Shared/Staff handbook FINAL.txt", handbook(2025, 25, 5, "In force from 1 January 2025 until replaced by a later edition."))
put("Shared/HR/handbook2.txt", handbook(2026, 27, 5, "In force from 1 January 2026. Replaces all earlier editions."))
put("Desktop dump/Staff handbook NEW NEW.txt", handbook(2027, 30, 8, "Proposal for 2027. Not approved."))
KEY["10"] = {"accept": ["27"]}

STAFF = [("Priya Nair", "Senior designer", 47200), ("Tomas Vey", "Technician", 38500), ("Ingrid Solheim", "Office manager", 41000),
         ("Bea Lindqvist", "Designer", 36800), ("Kofi Mensah", "Site lead", 43600), ("Rosa Delmar", "Junior designer", 31200)]
for i, (n, role, sal) in enumerate(STAFF):
    f = n.split()[0].lower()
    put(f"{['Shared/HR', 'Shared/HR', 'Sam' + chr(39) + 's stuff', 'New folder (2)', 'Shared/HR', 'Downloads'][i]}/{f} {['contract', 'employment', 'offer signed'][i % 3]}.txt",
        f"EMPLOYMENT CONTRACT\nRef: {ref()}\nEmployee: {n}\nRole: {role}\nStart date: {nice(D(2022 + i % 3, 1 + i, 3 + i))}\nSalary: {sal} EUR a year\n\n" + "\n\n".join(fill("policy", 5)) + "\n\n" + paras("staff", 8))
put("Shared/HR/letter kofi.txt", f"SALARY REVIEW\nRef: {ref()}\nEmployee: Kofi Mensah\nDate: 12 January 2026\n\nFrom 1 February 2026 your salary is 46900 EUR a year. Nothing else in your contract changes.\n\nSam Brack")
put("Sam's stuff/pay thoughts.txt", "Thinking out loud, nothing agreed\n\n- Kofi to 48500 next year?\n- Rosa needs a bump, maybe 33000\n- Priya wants four days a week, talk to Ingrid")
KEY["11"] = {"accept": ["46900", "46,900", "46.900"]}

# --- office, insurance, suppliers
put("Shared/office/lease.txt", f"OFFICE LEASE\nRef: {ref()}\nPremises: Unit 4, Tannery Yard\nTenant: Brackenfield Studio\nTerm: 1 May 2023 to 30 April 2030\n\n{paras("legal", 12)}\n\nBreak clause. The tenant may end the lease on 30 April 2027 by giving six months' written notice.\n\n" + "\n\n".join(fill("contract", 5)))
put("Old laptop backup/Documents/misc/tannery yard letter.txt", f"VARIATION OF LEASE\nRef: {ref()}\nPremises: Unit 4, Tannery Yard\nDate: 18 June 2025\nStatus: Signed by landlord and tenant\n\nThe tenant's break date moves from 30 April 2027 to 31 October 2027. The six months' notice requirement stays the same.")
KEY["12"] = {"accept": ["31 October 2027", "2027-10-31", "October 31, 2027"]}
for y, pol, prem, where in [(2024, "PI-20931", 2140, "Old laptop backup/Documents/insurance.txt"), (2025, "PI-24417", 2315, "finance/insurance cert.txt"), (2026, "PI-28850", 2480, "Downloads/certificate.txt")]:
    put(where, f"PROFESSIONAL INDEMNITY INSURANCE\nPolicy number: {pol}\nInsured: Brackenfield Studio\nPeriod: 1 April {y} to 31 March {y+1}\nPremium: {prem} EUR\nLimit: 1000000 EUR for any one claim")
KEY["13"] = {"accept": ["PI-28850"]}
SUP = [("Corrib Stone", 18400), ("Hallam Paving", 16950), ("Vantry Surfaces", 17600)]
for n, p in SUP:
    put(f"{R.choice(['Downloads', 'Desktop dump', 'Shared/school job'])}/quote {n.split()[0].lower()}.txt", f"QUOTATION\nFrom: {n}\nTo: Brackenfield Studio\nFor: Permeable paving, Quayside Primary School playground\nPrice: {p} EUR excluding VAT\nValid for 60 days")
put("Sam's stuff/RE_ paving.txt", "From: Sam Brack\nTo: Priya Nair\nDate: 3 December 2025\nSubject: RE: paving\n\nHallam is cheapest but cannot start before the holidays. Going with Vantry. They have agreed to do it for 17100 if we confirm this week, so I have confirmed.\n\nSam")
KEY["14"] = {"accept": ["17100", "17,100", "17.100"], "also": ["Vantry"]}
KEY["15"] = {"accept": ["not in the files", "not found", "NOT FOUND"], "note": "Marrin's VAT number appears nowhere"}

# --- background noise
for i in range(12):
    put(f"{R.choice(['Finance 2025', 'finance', 'Downloads', 'Desktop dump'])}/{R.choice(['receipt', 'expenses', 'taxi'])} {i+1}.txt",
        f"EXPENSE\nPerson: {R.choice(STAFF)[0]}\nDate: {nice(D(2025, 1 + i, R.randint(1, 28)))}\nItem: {R.choice(['Fuel', 'Train', 'Printing', 'Parking', 'Plants for sample board'])}\nAmount: {R.randint(9, 240)}.{R.randint(10, 99)} EUR")
for i, t in enumerate(["Plant list master", "Tool inventory", "Website copy", "Christmas party", "Van service", "Wifi and alarm notes", "Studio photos list", "Nursery contacts"]):
    put(f"{R.choice(['Shared', 'Shared/office', 'Sam' + chr(39) + 's stuff', 'New folder (2)'])}/{t}.txt", f"{t}\nUpdated: {nice(D(2025, 2 + i, 11))}\n\n" + "\n".join("- " + s for s in fill("policy", 3) + fill("notes", 4)) + "\n\n" + paras("staff", 5))

QUESTIONS = [
    "What day rate (EUR, excluding VAT) does Brackenfield Studio currently charge Tessel Hotels?",
    "How many days' notice is currently needed to end the agreement with Riverlot Housing?",
    "Who is the current contact for keys and site access at Quayside Primary School?",
    "Which hedge species was finally chosen for the lane at Orlow Dairy?",
    "What is the Ref (BS-number) of the signed services agreement in force with Pell & Osei LLP, not counting amendments?",
    "Which clients have a services agreement that ends on or before 31 December 2026? List all of them.",
    "Which invoices to Finch Brewery have not been paid? Give the invoice numbers.",
    "What is the total net amount (EUR, excluding VAT) of all invoices issued to Denholm Care Homes with an issue date in 2025?",
    "Which single invoice issued in 2025, across all clients, has the highest net amount? Give the invoice number.",
    "How many days of paid leave do full-time staff currently get per year, not counting public holidays?",
    "What is Kofi Mensah's current salary (EUR a year)?",
    "On what date can Brackenfield Studio currently use the break clause in its office lease?",
    "What is the policy number of the professional indemnity insurance in force on 30 June 2026?",
    "Which supplier was chosen for the Quayside playground paving, and at what agreed price (EUR, excluding VAT)?",
    "What is Marrin Council's VAT number?",
]
assert set(KEY) == {str(i) for i in range(1, len(QUESTIONS) + 1)}

if __name__ == "__main__":
    for p, t in FILES.items():
        f = ROOT / p
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(t)
    (OUT / "questions.md").write_text("\n".join(f"{i}. {q}" for i, q in enumerate(QUESTIONS, 1)) + "\n")
    (OUT / "key.json").write_text(json.dumps(KEY, indent=1))
    print(len(FILES), "files,", sum(map(len, FILES.values())), "characters")
