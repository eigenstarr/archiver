"""The papers of an invented family, as their Documents folder stood on 30 June 2026.

Martin and Katrin Aldous, their children Jonah and Elsie, the dog Moss, and Katrin's mother Ingeborg Brehme,
who lives in a care home in Germany. Every person, firm, place and number is made up.
"""
import collections
import datetime as dt
import random

from PIL import Image, ImageDraw

from writers import (D, company, make_chat, make_docx, make_eml, make_pdf, make_photo, make_receipt, make_rtf, make_scan,
                     make_xlsx, nice, rng, stamp)

File = collections.namedtuple("File", "data mtime")
BEFORE = {}  # path -> File
END = stamp(D(2026, 6, 30), 17, 45)
BACKUP = "backup alter Laptop/"


def saved_at(path, day, latest=END):
    r = rng("saved", path)
    if path.startswith(BACKUP):  # everything got the date of the backup
        return stamp(D(2023, 9, 2), 20, r.randint(5, 48), r.randint(0, 59))
    return min(latest, stamp(day + dt.timedelta(days=r.choice([0, 0, 0, 1, 1, 3])), r.randint(7, 22), r.randint(0, 59), r.randint(0, 59)))


def make(path, day, text="", look="", **opt):
    """Make one file; its ending and its look decide how."""
    ext = path.rsplit(".", 1)[1]
    if look == "scan":
        return make_scan(text, day, path, **opt)
    if look == "photo":
        return make_photo(text, day, path, png=ext == "png", **opt)
    return {"pdf": make_pdf, "docx": make_docx, "eml": make_eml, "xlsx": make_xlsx}.get(ext, lambda t, d: t.encode())(text, day, **opt)


def add(path, day, text="", look="", tree=BEFORE, mtime=None, **opt):
    assert path not in tree, path
    data = text if isinstance(text, bytes) else make(path, day, text, look, **opt)
    tree[path] = File(data, mtime or saved_at(path, day))


def copy(path, source, day, tree=BEFORE, mtime=None):
    add(path, day, tree[source].data, tree=tree, mtime=mtime)


def gbp(x):
    return f"\u00a3{x:,.2f}"


def eur(x):
    return f"{x:,.2f}".translate(str.maketrans(",.", ".,")) + " EUR"


def monthly(loan, rate, months):
    q = rate / 1200
    return round(loan * q / (1 - (1 + q) ** -months), 2)


def left_after(loan, rate, months, paid):
    q = rate / 1200
    return round(loan * (1 + q) ** paid - monthly(loan, rate, months) * ((1 + q) ** paid - 1) / q, 2)


def floor_plan():
    im = Image.new("RGB", (1000, 760), "white")
    g, f, small = ImageDraw.Draw(im), company.face("sans", 24), company.face("sans", 18)
    for x0, y0, x1, y1, name, size in [(60, 90, 420, 400, "Living room", "4.9 x 4.1 m"), (420, 90, 700, 400, "Dining room", "3.7 x 4.1 m"), (700, 90, 930, 330, "Kitchen", "3.0 x 3.1 m"),
                                       (700, 330, 930, 470, "Utility", "3.0 x 1.8 m"), (60, 400, 330, 640, "Garage", "3.5 x 5.2 m"), (330, 400, 700, 640, "Hall", "")]:
        g.rectangle((x0, y0, x1, y1), outline="black", width=5)
        g.text((x0 + 22, y0 + 60), name, font=f, fill="black")
        g.text((x0 + 22, y0 + 92), size, font=small, fill=(90, 90, 90))
    g.text((60, 30), "27 Fennel Lane, ground floor", font=company.face("sans-bold", 28), fill="black")
    g.text((60, 690), "Stannard & Pike. For guidance only, not to scale.", font=small, fill=(90, 90, 90))
    return company.as_png(im)


FLAT = "Flat 3, 18 Quarry Street, Marlbeck MB4 2QT"
HOME = "27 Fennel Lane, Marlbeck MB7 5HD"
US = f"Mr M Aldous and Mrs K Aldous\n{HOME}"
KATRIN, MARTIN, STEFAN = "Katrin Aldous <katrin.aldous@example.com>", "Martin Aldous <martin.aldous@example.com>", "Stefan Brehme <stefan.brehme@example.com>"
LOAN, PRICE = 256500, 342000
OLD_PAY, OWED = monthly(LOAN, 4.64, 300), left_after(LOAN, 4.64, 300, 24)

# ================================================================== the rented flat, 2021 to 2024

LEASE = f"""
@ Pellworth Lettings; 6 Corn Market, Marlbeck MB1 3AE; lettings@example.com

# TENANCY AGREEMENT

Property | {FLAT}
Landlord | Mr Desmond Pellworth
Tenants | Martin Aldous and Katrin Aldous
Start | 1 September 2021
Term | 12 months, to 31 August 2022
Rent | £1,150.00 a month, in advance, on the 1st
Deposit | £1,325.00

## 1. The property

The landlord lets the property to the tenants with the fixtures and furniture in the inventory. The tenants have the use of bin store B and of one parking space, number 7, behind the building. The cellar is not part of the letting.

## 2. Rent

Rent is due on the first day of each month by standing order. If rent is more than 14 days late the landlord may charge interest at 3% above the base rate from the day it was due. No other charge is made for late rent.

## 3. Deposit

The deposit is held by Hearthstone Deposit Scheme for the whole tenancy. It is returned within 10 days after both sides agree on any deduction. The landlord may ask for a deduction for damage beyond fair wear and tear, for cleaning needed to bring the property back to the standard in the inventory, and for unpaid rent. If the two sides do not agree, either may ask the scheme for a decision, which binds both.

## 4. The tenants agree

- to pay for electricity, gas, water, council tax and broadband from the start date
- to keep the inside of the property clean and to report damage within 7 days
- to test the smoke alarms each month
- not to smoke in the property or in the shared stairwell
- not to paint or put up shelves without written consent
- not to sublet, or take in a lodger
- not to leave bicycles or pushchairs on the stairs

## 5. Pets

No animal may be kept at the property without the landlord's written consent. Consent will not be refused without a reason. If consent is given the tenants have the carpets professionally cleaned at the end of the tenancy and give the landlord the receipt.

## 6. The landlord agrees

- to keep the roof, the outside walls, the drains and the windows in repair
- to keep the heating and hot water working and to have the boiler checked every year
- to give 24 hours' notice before a visit, except in an emergency
- to insure the building, but not the tenants' belongings

## 7. Ending the tenancy

The tenants may end the tenancy at the end of the term, or later, with one month's notice in writing. The landlord must give two months' notice in writing. Notice from the tenants must reach the agent on or before the first day of the month.

## 8. Renewal

The parties may agree a further term in writing. The rent for a further term is agreed at that time. All other terms carry over unless the renewal says something else.

## 9. End of the tenancy

The tenants return all keys (two for the flat, two for the street door, one for the bin store) by noon on the last day. Belongings left behind are kept for 14 days and may then be removed at the tenants' cost.

## 10. Notices

Notices go to the agent at the address above, by post or email.

~ Desmond Pellworth; For the landlord, 12 August 2021

~ Martin Aldous; Martin Aldous, 12 August 2021

~ Katrin Aldous; Katrin Aldous, 12 August 2021
"""
add("Flat/tenancy agreement 2021.pdf", D(2021, 8, 12), LEASE)
copy(BACKUP + "Documents/scan mietvertrag.pdf", "Flat/tenancy agreement 2021.pdf", D(2021, 8, 13))

for path, day, rent, start, end in [("Flat/renewal 2022.pdf", D(2022, 7, 18), 1195, D(2022, 9, 1), D(2023, 8, 31)), ("Scans/scan0004.pdf", D(2023, 7, 24), 1260, D(2023, 9, 1), D(2024, 8, 31))]:
    add(path, day, f"""
@ Pellworth Lettings; 6 Corn Market, Marlbeck MB1 3AE

# RENEWAL OF TENANCY

> {nice(day)}

{FLAT}

The tenancy that began on 1 September 2021 is renewed for a further term from {nice(start)} to {nice(end)}.

Rent for this term: £{rent:,}.00 a month, due on the 1st. The deposit of £1,325.00 stays with the scheme.

{'All other terms carry over.' if rent == 1195 else 'The landlord consents to one dog, Moss. Clause 5 applies. All other terms carry over.'}

~ Desmond Pellworth; For the landlord

~ Martin Aldous; For the tenants
""", look="scan" if rent == 1260 else "")

add("Flat/Inventory check in.docx", D(2021, 9, 1), f"""
# Inventory, {FLAT}

Checked in 1 September 2021 with Mrs Pellworth. Two sets of keys received.

! Room | Item | State
Hall | Coat rail, mirror | Mirror has a chip, lower left
Living room | Sofa (grey), low table, 2 lamps | Sofa arm worn, one lamp flickers
Living room | Carpet, beige | Two old marks by the window
Kitchen | Oven, hob, fridge | Clean, fridge shelf cracked
Kitchen | Worktop | Burn mark next to the hob, 4 cm
Bathroom | Shower screen | Limescale, seal loose
Bedroom 1 | Wardrobe | Door sticks
Bedroom 2 | Blind | Fine
Cellar | not ours | locked

Photos are on Katrin's old phone.
""")
add("Flat/heating!!.eml", D(2022, 12, 13), f"""
From: {MARTIN}
To: Pellworth Lettings <lettings@example.com>
Cc: {KATRIN}
Subject: No heating since Sunday, 18 Quarry Street flat 3

Hello,

The boiler has been showing error E4 since Sunday evening and we have neither heating nor hot water. We have a child of four and it is minus three outside. I rang on Monday and was told somebody would come "this week".

Please send someone today, or tell me that we may call a plumber ourselves and take the cost off January's rent.

Martin Aldous
Flat 3
""", clock="07:22")
add("Flat/Re_ heating!!.eml", D(2022, 12, 13), f"""
From: Pellworth Lettings <lettings@example.com>
To: {MARTIN}
Subject: Re: No heating since Sunday, 18 Quarry Street flat 3

Dear Mr Aldous,

Sorry about this. Our man comes today between 2 and 4. He is bringing two fan heaters which you can keep until spring.

As a gesture we will take £85 off the January rent. Please pay £1,110 on 1 January instead of £1,195.

Kind regards
Moira Pellworth
""", clock="09:48")
add("Flat/deposit certificate.pdf", D(2021, 9, 6), f"""
@ Hearthstone Deposit Scheme; PO Box 880, Lindon Cross LX1 9PP

# Certificate of protection

Certificate | HDS-2219-40716
Amount protected | £1,325.00
Address | {FLAT}
Tenants | M Aldous, K Aldous
Agent | Pellworth Lettings
Received | 3 September 2021

Your deposit is held by us until both sides agree how it is paid out, or until we decide a dispute.

^ Keep this certificate. You need the number to ask for your deposit back.
""")
add("Flat/notice letter.docx", D(2024, 7, 26), f"""
> Martin and Katrin Aldous
> {FLAT}
> 26 July 2024

Pellworth Lettings
6 Corn Market
Marlbeck

Dear Mrs Pellworth,

We are buying a house and will leave the flat at the end of the term, on 31 August 2024. Please take this letter as our notice.

We would like to hand over the keys on Saturday 31 August at 11. Please tell us which cleaning firm you accept for the carpets, because of Moss.

Could you also confirm that the deposit (certificate HDS-2219-40716) can go to our joint account.

With kind regards

Martin and Katrin Aldous
""", author="Martin Aldous")
add("Flat/check-out report.pdf", D(2024, 9, 4), f"""
@ Pellworth Lettings; 6 Corn Market, Marlbeck MB1 3AE; lettings@example.com

# CHECK-OUT REPORT

{FLAT}
Keys returned 31 August 2024, 11:10

! Room | Finding | Cost asked
Living room | Carpet cleaned, faint smell of dog, second clean needed | £95.00
Living room | Scratches on low table | £60.00
Kitchen | Hob not clean | £45.00
Bedroom 2 | Blind broken | £90.00
Total asked |  | £290.00

We propose to deduct £290.00 from the deposit. Please let us know within 14 days whether you agree.
""")
add("Emails saved/Re_ Re_ deposit.eml", D(2024, 9, 12), f"""
From: Pellworth Lettings <lettings@example.com>
To: {KATRIN}
Subject: Re: Re: deposit

Dear Mrs Aldous,

I have looked at your photos. The table was already scratched, I accept that, and you are right about the hob. That brings it down to £185. I cannot go lower: the blind was new in 2020 and the carpet man had to come twice.

If you do not agree you will have to ask the scheme.

Moira Pellworth

> Dear Mrs Pellworth,
> we do not agree with 290. The scratches are on the inventory photos from
> 2021 and the blind came down by itself, the bracket was never fixed
> to the wall. Pictures attached again.
> Katrin Aldous
""", clock="16:05")
add("Scans/scan0019.pdf", D(2024, 10, 22), f"""
@ Hearthstone Deposit Scheme; PO Box 880, Lindon Cross LX1 9PP

> 22 October 2024

Mr and Mrs Aldous
{HOME}

# Decision in dispute HDS-2219-40716

We have looked at the inventory, the check-out report and the photographs from both sides.

- Second carpet clean: the landlord showed an invoice. Allowed in full, £95.00.
- Blind: the bracket was not properly fixed. Not allowed.

We pay £95.00 to the landlord and £1,230.00 to the tenants. The money reaches your account ending 4417 within five working days.

This decision is final.

~ Pauline Hargate; Adjudicator
""", look="scan", family="sans")
add("Flat/meter readings.txt", D(2024, 8, 31), """Quarry Street

1.9.21   el 44120   gas 9023
31.8.22  el 46988   gas 9870
31.8.23  el 49731   gas 10655
31.8.24  el 52616   gas 11402   (last one, sent to Tarn Power, the rest by post)

water is in the rent
""")
# ================================================================== buying the house, 2024

houses = [["Address", "Asking price", "Rooms", "Garden", "Km to school", "Seen on", "Katrin", "Martin", "What we thought"],
          ["4 Tollgate Rise", (315000, "#,##0"), 3, "yard", 1.2, D(2024, 3, 2), 5, 6, "damp in the back bedroom"],
          ["11 Hopper Street", (298500, "#,##0"), 3, "none", 0.6, D(2024, 3, 2), 4, 4, "main road"],
          ["The Old Forge, Skell", (389000, "#,##0"), 4, "big", 6.5, D(2024, 3, 16), 9, 7, "over budget, septic tank"],
          ["27 Fennel Lane", (355000, "#,##0"), 4, "yes, south", 1.9, D(2024, 4, 6), 8, 9, "kitchen terrible, everything else good"],
          ["9 Beacon Close", (339950, "#,##0"), 3, "yes, small", 2.4, D(2024, 4, 13), 6, 7, "sold before we could offer"],
          ["2 Mill Cottages", (327000, "#,##0"), 3, "shared", 3.1, D(2024, 4, 20), 7, 5, "low ceilings, M hits head"]]
add("House/buying/houses we saw.xlsx", D(2024, 4, 21), {"Houses": houses, "Budget": [
    ["What", "Amount"], ["Savings", (74000, "#,##0")], ["Gift from Mama", (18500, "#,##0")], ["Total cash", "=B2+B3"], ["Fees and tax, guess", (9500, "#,##0")], ["Left for deposit", "=B4-B5"]]})
add("House/buying/offer accepted.pdf", D(2024, 5, 3), f"""
@ Stannard & Pike; Estate agents, 31 High Street, Marlbeck MB1 2LD

> 3 May 2024

Mr and Mrs Aldous
{FLAT}

# 27 Fennel Lane, Marlbeck

Dear Mr and Mrs Aldous,

I am pleased to confirm that the sellers, Mr and Mrs Threlfall, have accepted your offer of £349,500, subject to contract and survey.

The house is now marked as under offer. Please let us have the name of your solicitor and a copy of your mortgage decision in principle.

What is included: carpets, curtains, the shed and the oven. The sellers take the greenhouse and the wood burner with them.

~ Giles Stannard; Giles Stannard
""")
add("House/buying/floor plan 27.png", D(2024, 4, 6), floor_plan())
add("House/buying/Survey_27_Fennel_Lane.pdf", D(2024, 5, 28), f"""
@ Oldacre Surveys; Chartered surveyors, 2 Bridge End, Marlbeck MB2 6RR; Report 24-1183

# HOME SURVEY

Property | {HOME}
Inspected | 22 May 2024, dry and bright
Surveyor | Wendy Oldacre
Built | about 1958
Clients | Mr and Mrs Aldous

## Summary

The house is sound for its age. Two matters need attention before you commit: the flat roof over the utility room has reached the end of its life, and the consumer unit is out of date. Allow about £7,500 for both.

! Part | Rating | Comment
Main roof | 1 | Concrete tiles, recovered about 2005. Two slipped tiles on the north side
Flat roof, utility room | 3 | Felt split and patched. Water has got in. Renew now, about £4,900
Chimney | 2 | Pointing worn. Look at it again in two or three years
Gutters | 1 | Clean and sound
Walls | 1 | Cavity walls, filled in 2009, certificate seen
Windows | 2 | Double glazing, three failed units
Damp | 1 | No raised readings, except in the utility room
Electrics | 3 | Old fuse box without modern protection. Renew, about £2,600
Heating | 1 | Combination boiler, fitted March 2023, service book seen
Drains | 2 | Roots in the inspection chamber by the gate
Trees | 2 | Mature birch 6 m from the rear wall. No movement seen

## What the ratings mean

1 means no repair is needed now. 2 means repair or replace, but not urgently. 3 means serious or urgent.

## Loft

Insulation 170 mm, uneven. Current advice is 270 mm. No sign of bats or of wood-boring insects. The water tank is out of use and can go.

## Outside

The boundary on the left, seen from the lane, is shared with number 25. The fence is leaning and will need new posts within a few years. The deeds should say who owns it. The garage door is hard to open.

## Legal matters for your solicitor

- Ask for the certificate for the cavity wall insulation.
- Ask for the building control sign-off for the opening between kitchen and dining room, about 1994.
- Ask who is responsible for the shared fence.

## Value

In its present condition we value the house at £343,000.

~ Wendy Oldacre; Wendy Oldacre, 28 May 2024
""")
add("House/buying/FW_ Fennel Lane.eml", D(2024, 6, 7), f"""
From: Giles Stannard <giles.stannard@example.com>
To: {MARTIN}
Cc: {KATRIN}
Subject: FW: Fennel Lane

Dear Martin,

I have been back to the sellers with your survey. They will not do the roof themselves, but they would rather sell than start again. They can live with 342 all in, if you leave the exchange date alone. They take it that you will not come back about the electrics.

Can you say yes by Monday, so that I can tell both solicitors?

Giles

-----Original message-----
From: H Threlfall
Fine. 342 and not a penny less, and they do the roof.
""", clock="17:31", cte="base64")
add("House/buying/contract draft.docx", D(2024, 5, 20), f"""
# CONTRACT FOR SALE

Draft 1, prepared by Harker Dene Solicitors, 20 May 2024

Sellers | Henry Threlfall and Joan Threlfall
Buyers | Martin Aldous and Katrin Aldous
Property | {HOME}
Title number | MBK 204417
Purchase price | £349,500
Deposit | 10%
Completion | [-16 August 2024-]{{+to be agreed+}}

## Included in the price

- carpets and curtains
- shed
- {{+oven and hob+}}
- [-greenhouse-]

## Special conditions

The sellers give the buyers the certificate for the cavity wall insulation before exchange.
""", author="Harker Dene", tracked=("R Dene", D(2024, 5, 27)))
add("House/buying/TR contract exchanged.pdf", D(2024, 8, 9), f"""
@ Harker Dene Solicitors; 9 Court Row, Marlbeck MB1 4SA; Our reference RD/ALD/2291

# CONTRACT FOR SALE

Date of exchange | 9 August 2024
Sellers | Henry Threlfall and Joan Threlfall
Buyers | Martin Aldous and Katrin Aldous
Property | {HOME}
Title number | MBK 204417
Purchase price | £342,000
Deposit paid | £34,200
Completion date | 30 August 2024

## 1. Sale

The sellers sell the property to the buyers with full title guarantee. The property is sold with vacant possession.

## 2. Contents

The price includes the carpets, the curtains, the shed, and the oven and hob. The greenhouse and the wood burner are not included.

## 3. Boundaries

The buyers and the owner of 25 Fennel Lane are together responsible for the fence between the two gardens, in equal shares.

## 4. Condition

The buyers have had a survey made and accept the property in its present condition, including the flat roof.

## 5. Late completion

If completion is late the party at fault pays interest at 4% above the base rate for each day.

~ Henry Threlfall; For the sellers

~ Martin Aldous; For the buyers
""")
add("House/buying/completion statement.pdf", D(2024, 8, 28), f"""
@ Harker Dene Solicitors; 9 Court Row, Marlbeck MB1 4SA; Our reference RD/ALD/2291

# COMPLETION STATEMENT

{US}

! Item | To pay | Received
Purchase price | £342,000.00 | 
Land tax | £4,600.00 | 
Our fees and VAT | £1,674.00 | 
Searches and registration | £512.40 | 
Deposit paid on exchange |  | £34,200.00
Mortgage advance |  | £256,500.00
Total | £348,786.40 | £290,700.00
Balance needed from you |  | £58,086.40

Please make sure that £58,086.40 is in our client account by noon on 29 August 2024.

^ We never change our bank details by email. If you get an email that says so, ring us.
""")
add("Emails saved/funds + keys.eml", D(2024, 8, 29), f"""
From: Rosalind Dene <rosalind.dene@example.com>
To: {KATRIN}, {MARTIN}
Subject: Funds and keys

Dear both,

The money arrived this morning, thank you. We complete tomorrow. Giles will have the keys from about one o'clock. The sellers left the shed key with number 25 (Mrs Achterberg), please collect it from her.

The deeds are sent to you once the Land Registry is done, normally in six to eight weeks.

Congratulations,
Rosalind Dene
""", clock="11:14")
add("House/buying/title register.pdf", D(2024, 10, 24), f"""
@ Land Registry; Extract from the register

# Title number MBK 204417

Address | {HOME}
Tenure | Freehold
Owners | Martin Aldous and Katrin Aldous, as joint owners
Price stated | £342,000 on 30 August 2024
Charge | Cresswick Building Society, 30 August 2024

## Notes

- The owners of 25 and 27 Fennel Lane share the cost of the boundary fence marked B on the plan.
- The water company may enter the garden to reach the drain marked in blue.
- No caravan or boat may be kept in front of the house.
""")
add("House/buying/moving quote Brindle.pdf", D(2024, 8, 1), f"""
@ Brindle & Son; Marlbeck

# QUOTATION

> 1 August 2024

For Mr M Aldous. From {FLAT} to {HOME}, on 31 August 2024.

Removal, all in | £985.00
VAT | included

Three men, one large van, one trip. 40 boxes included, to be returned.

Valid for 30 days. We are insured up to £25,000 a load.
""")
add("House/buying/moving list.docx", D(2024, 8, 18), """
# Moving, 31 August

Brindle & Son come at 8.00. Pay the driver cash, 985.

- change address: bank, school, tax, doctor, Moss's chip, Mama's care insurance
- read the meters in both places
- Loopline can only connect from 12 October, use phones until then
- keep one box with kettle, chargers, dog bowl, nappies no longer needed (!)
- Jonah's bed first
- keys to Mrs Pellworth at 11

Who takes Moss? Ask Birte.
""")
add("House/buying/stamp duty calc.xlsx", D(2024, 6, 10), {"Sheet1": [["Band", "From", "To", "Rate", "Tax"], ["1", (0, "#,##0"), (250000, "#,##0"), (0.0, "0%"), "=(C2-B2)*D2"],
    ["2", (250000, "#,##0"), (342000, "#,##0"), (0.05, "0%"), "=(C3-B3)*D3"], ["Total", None, None, None, "=E2+E3"]]}, author="Martin Aldous")

# ================================================================== the house: mortgage, insurance, repairs

add("House/mortgage/illustration 2yr.pdf", D(2024, 5, 14), f"""
@ Cresswick Building Society; 1 Mutual Square, Lindon Cross LX1 2CB; Illustration 88-20417

# YOUR MORTGAGE ILLUSTRATION

This is not an offer.

! What | Two years | Five years
Loan | £262,100 | £262,100
Price of the house | £349,500 | £349,500
Rate | 4.71% | 4.52%
Term | 25 years | 25 years
Monthly payment | {gbp(monthly(262100, 4.71, 300))} | {gbp(monthly(262100, 4.52, 300))}
Fee | £999 | £999

The rate can change until you have a written offer.
""")
add("House/mortgage/Mortgage offer 88-20417.pdf", D(2024, 7, 2), f"""
@ Cresswick Building Society; 1 Mutual Square, Lindon Cross LX1 2CB; Account 88-20417-6

> 2 July 2024

{US.replace(HOME, FLAT)}

# MORTGAGE OFFER

Property | {HOME}
Price | £342,000
Loan | £256,500
Term | 25 years
Rate | 4.64% fixed until 31 August 2026
After that | our standard variable rate, at present 7.79%
Monthly payment | {gbp(OLD_PAY)}
First payment | 1 October 2024
Product fee | £0, waived

## 1. The loan

We lend you the amount above, secured by a first charge on the property. The offer is open until 31 December 2024.

## 2. Payments

We collect the monthly payment by direct debit on the 1st, or on the next working day. The payment pays interest and repays the loan, so that nothing is owed at the end of the term.

## 3. Paying more

In each calendar year you may pay back up to 10% of the loan early without a charge. If you pay back more than that before 31 August 2026 you pay an early repayment charge of 2% of the extra amount.

## 4. When the fixed rate ends

From 1 September 2026 the loan moves to our standard variable rate, unless you choose a new rate first. We write to you about four months before. You can choose a new rate from 1 May 2026.

## 5. Insurance

You must keep the building insured for at least £410,000, the cost of rebuilding, for as long as you have the loan.

## 6. Letting

You may not let the house, or any part of it, without our written consent.

## 7. If you cannot pay

Speak to us early. We will look at your income and spending with you and agree a plan.

^ Your home may be repossessed if you do not keep up the payments on your mortgage.

~ Ruth Osterley; Head of lending
""")
copy("Downloads/Mortgage offer 88-20417 (1).pdf", "House/mortgage/Mortgage offer 88-20417.pdf", D(2024, 7, 3))
RATES = [("2 years, to 31 August 2028", 4.29), ("3 years, to 31 August 2029", 4.24), ("5 years, to 31 August 2031", 4.18)]
add("House/mortgage/new rates from Sept.pdf", D(2026, 5, 6), f"""
@ Cresswick Building Society; 1 Mutual Square, Lindon Cross LX1 2CB; Account 88-20417-6

> 6 May 2026

{US}

# Your fixed rate ends on 31 August 2026

Dear Mr and Mrs Aldous,

These are the rates you can choose from today. They would apply from 1 September 2026 to the balance of about {gbp(OWED)}, with 23 years left.

! Fixed for | Rate | Monthly payment
""" + "\n".join(f"{a} | {b}% | {gbp(monthly(OWED, b, 276))}" for a, b in RATES) + f"""
No choice made (variable) | 7.79% | {gbp(monthly(OWED, 7.79, 276))}

There is no fee. You can change your mind until 14 August 2026. If our rates fall before then, your adviser can ask for the lower one.

~ Ruth Osterley; Head of lending
""")
add("Emails saved/Re_ mortgage.eml", D(2026, 6, 11), f"""
From: {MARTIN}
To: Callum Verrey <callum.verrey@example.com>
Cc: {KATRIN}
Subject: Re: mortgage, what next

Hi Callum,

We talked it over at the weekend. We lean towards the two years at 4.29. Rates should come down, and we don't want to be tied in if Katrin's mother needs us over there.

Please don't lock anything in yet though. Katrin wants to see the sums for the five years next to it, and you said Cresswick may still cut their rates in July.

Martin

On 9 June 2026 Callum Verrey wrote:
> Hi both, have you had a chance to look at the letter from Cresswick?
> You have until 14 August. No fee for me on a rate switch.
""", clock="21:16")
add("House/mortgage/statement 2025.pdf", D(2026, 1, 12), f"""
@ Cresswick Building Society; 1 Mutual Square, Lindon Cross LX1 2CB; Account 88-20417-6

# ANNUAL STATEMENT 2025

Balance on 1 January 2025 | {gbp(left_after(LOAN, 4.64, 300, 3))}
Paid in 2025 | {gbp(OLD_PAY * 12)}
Interest in 2025 | {gbp(round(OLD_PAY * 12 - left_after(LOAN, 4.64, 300, 3) + left_after(LOAN, 4.64, 300, 15), 2))}
Balance on 31 December 2025 | {gbp(left_after(LOAN, 4.64, 300, 15))}
Rate | 4.64% fixed until 31 August 2026
""")
add("House/life cover.pdf", D(2024, 8, 20), """
@ Eventide Life; 40 Quay Street, Port Merrow PM1 7AA; Policy EL-660-3192

# LIFE INSURANCE SCHEDULE

Insured | Martin Aldous and Katrin Aldous, joint, first death
Start | 30 August 2024
End | 29 August 2049
Amount in the first year | £256,500, falling with the mortgage
Premium | £23.40 a month, fixed
Paid to | the survivor

## Serious illness

An extra payment of £40,000 is made once if one of you is diagnosed with one of the illnesses in section 6 and survives 14 days.

## Not covered

- death by suicide in the first 12 months
- claims where the health questions were not answered fully

Tell us if either of you starts to smoke.
""")

WORDING = """
@ Fernhill Insurance; Fernhill House, Port Merrow PM3 3FH; Home insurance

# POLICY WORDING, EDITION 7

Read this booklet together with your schedule. The schedule shows what you have chosen, your excess and your limits. If the schedule and this booklet differ, the schedule counts.

## 1. What we mean by some words

Building: the house, its garage, sheds, fixed kitchen and bathroom units, drives, patios, walls, gates and fences.

Contents: what you would take with you if you moved, and carpets.

Excess: the part of each claim that you pay yourself.

Unoccupied: nobody has slept in the house for more than 45 days in a row.

## 2. Insured events

- fire, smoke, lightning, explosion
- storm and flood
- water escaping from pipes, tanks, washing machines and dishwashers
- theft or attempted theft
- vandalism
- a vehicle, tree or aerial falling on the building
- subsidence, with an excess of £1,000

## 3. Storm and flood

We do not pay for storm damage to fences, gates, hedges or felt roofs more than ten years old. We do not pay for damp that comes up slowly.

## 4. Escape of water

We pay for the damage caused by the water, and up to £5,000 for finding the leak. We do not pay for the repair of the pipe or appliance itself. A higher excess applies. You find it in your schedule.

## 5. Theft

If the house is entered without force we do not pay for theft of money or jewellery. Bicycles are covered in the house and in the locked garage. Away from home they are covered only if the schedule says so, up to £800 for each bicycle.

## 6. Accidental damage

Cover for accidental damage to screens, glass and sanitary ware is included. Wider cover is optional. If you have chosen it, the schedule says "Accidental damage: extended".

## 7. If the house is empty

While the house is unoccupied we do not pay for theft, vandalism or water damage. If you go away between November and March, keep the heating at 12 degrees or more or drain the water system.

## 8. Building work

Tell us before work starts if it costs more than £25,000 or if a wall or part of the roof is opened. We may change your excess for the time of the work.

## 9. Valuables

Any single item worth more than £1,500 must be listed in the schedule. Without a listing we pay at most £1,500 for it.

## 10. How to claim

- ring us within 30 days of the event, or 7 days for theft
- keep damaged things until we have seen them or told you that you may throw them away
- report theft and vandalism to the police and ask for the number
- do not start repairs before we agree, except to prevent further damage

## 11. How we settle

We repair, replace or pay. For contents we pay what a new item of the same kind costs, except for clothes, where we take off for wear. We take off the excess once for each event.

## 12. No-claims discount

Each year without a claim raises your discount by one step, up to five years. One claim takes you back two steps.

## 13. Renewal

We write to you at least three weeks before the end of the policy year. If you pay by instalments your policy renews by itself unless you tell us otherwise.

## 14. Cancelling

You may cancel within 14 days of receiving your documents and get back what you paid. After that we keep the part for the time you were covered, and £25.

## 15. Complaints

Write to the complaints team at Fernhill House. We answer within eight weeks.
"""
add("House/insurance/Fernhill booklet.pdf", D(2024, 8, 21), WORDING)
for path, day, y, prem, exc, water in [("House/insurance/home insurance 24-25.pdf", D(2024, 8, 21), 2024, 287.40, 200, 350), ("House/insurance/home insurance schedule.pdf", D(2025, 8, 6), 2025, 324.15, 250, 450)]:
    add(path, day, f"""
@ Fernhill Insurance; Fernhill House, Port Merrow PM3 3FH; Policy FH-2207-5519

# HOME INSURANCE SCHEDULE

Insured | Martin and Katrin Aldous
Address | {HOME}
Period | 30 August {y} to 29 August {y + 1}, both days included
Building | £420,000
Contents | £65,000
Accidental damage | {'glass and screens only' if y == 2024 else 'extended'}
Bicycles away from home | {'no' if y == 2024 else 'yes, up to £800 each'}
Premium for the year | {gbp(prem)}, paid in 12 instalments

! Excess | You pay
Any claim | £{exc}
Escape of water | £{water}
Subsidence | £1,000

Listed items | Clarinet, hired, £900

Your booklet: edition 7.
""")
add("House/insurance/leak photo receipt.jpg", D(2026, 1, 20), make_receipt("CORDWELL DRYING HIRE", D(2026, 1, 20), [("Dehumidifier 10 days", "95.00"), ("Fan 10 days", "38.00")], "leak", "leak hire"))
add("Emails saved/claim H-90817.eml", D(2026, 2, 17), f"""
From: Fernhill Claims <claims@example.com>
To: {KATRIN}
Subject: Your claim H-90817, water damage on 11 January 2026

Dear Mrs Aldous,

We have agreed your claim for the burst pipe behind the dishwasher.

Drying and hire of machines: £133.00
New floor in the utility room: £1,486.00
Redecorating: £701.00
Agreed damage: £2,320.00
Less your excess for escape of water: £450.00
We pay: £1,870.00

The repair of the pipe itself (£165.00) is not covered, see section 4 of your booklet. The money reaches your account within five working days.

Your no-claims discount goes back by two steps at the next renewal.

Yours sincerely
Fernhill Claims
""", clock="10:02")
add("House/repairs/boiler warranty.pdf", D(2023, 3, 17), f"""
@ Kestrel Heating; Warranty department, Lindon Cross LX7 1KH

# WARRANTY CERTIFICATE

Appliance | Kestrel Combi 28
Serial number | KC28-0317-55102
Fitted | 17 March 2023, by P. Rudd Plumbing
Address | {HOME}
Warranty | 7 years, to 16 March 2030

The warranty passes to a new owner of the house.

## Condition

The boiler must be serviced once a year, within 13 months of the last service, by a registered engineer. If a service is missed the warranty ends 13 months after the last one. Keep the invoices.
""")
for path, day, cost, text in [("House/repairs/Rudd invoice 24.pdf", D(2024, 10, 3), 84, "Annual boiler service. Pressure topped up. All good."),
                              ("Downloads/INV 2090.pdf", D(2025, 9, 25), 88, "Annual boiler service. Expansion vessel weak, watch it. New seal, no charge.")]:
    add(path, day, f"""
@ P. Rudd Plumbing; 12 Smithy Lane, Marlbeck MB6 1QA; Registered engineer 51077

# INVOICE {'1877' if cost == 84 else '2090'}

> {nice(day)}

Mr and Mrs Aldous, {HOME}

{text}

Work and travel | £{cost}.00
Paid by card, thank you | £{cost}.00

Next service due by {nice(D(day.year + 1, day.month, day.day))}.
""")
add("House/repairs/electrics certificate.pdf", D(2024, 11, 14), f"""
@ Lumsden Electrical; 3 Station Yard, Marlbeck MB5 9TT

# ELECTRICAL INSTALLATION CERTIFICATE

Address | {HOME}
Work | New consumer unit with ten circuits, all with modern protection
Tested | 14 November 2024
Result | Satisfactory
Next inspection | November 2034

! Circuit | Rating | Room
1 | 32 A | Kitchen sockets
2 | 32 A | Oven
3 | 16 A | Boiler and utility room
4 | 32 A | Sockets, ground floor
5 | 32 A | Sockets, first floor
6 | 6 A | Lights, ground floor
7 | 6 A | Lights, first floor
8 | 16 A | Garage
9 and 10 | | Spare

Paid | £1,960.00
""")
add("House/repairs/flat roof quote.docx", D(2025, 3, 11), f"""
@ Garth & Lowe Roofing; Unit 9, Tanyard Road, Marlbeck

# Quotation, flat roof over utility room

11 March 2025, for Mrs K Aldous, {HOME}

- strip the felt and renew the boards where soft
- 100 mm insulation
- rubber roof in one piece, 20 years' guarantee

Price | £4,350.00
VAT 20% | £870.00
Total | £5,220.00

We can start in the week of 28 April. Half on the first day, half when finished.
""", author="Garth & Lowe")
add("House/repairs/roof done.eml", D(2025, 5, 2), f"""
From: Neil Garth <neil.garth@example.com>
To: {KATRIN}
Subject: roof done

Hi Katrin

All finished this afternoon. Only two boards were soft so I have knocked £180 off, that makes it £5,040 all in. You gave me 2,610 on Monday so there is 2,430 to come, whenever suits this week.

Guarantee is 20 years from today, paper copy in the post. Keep the leaves off it in autumn and it will see us both out.

Neil
""", clock="18:40")
add("House/fence.eml", D(2025, 10, 6), f"""
From: Birte Achterberg <birte.achterberg@example.com>
To: {MARTIN}
Subject: Re: the fence

Hi Martin

Yes to all of it. The man from Holloway Fencing says 920 for eight new posts and panels including taking the old ones away, so that is 460 each. I'll pay him and you can send me your half. He starts on Tuesday 21 October.

I would like the plain panels please, not the woven ones! The dog will only eat them again.

Birte
number 25
""", clock="08:55")
add("House/paint and measurements.txt", D(2025, 4, 22), """HALL  Dulmere "Oat Husk" matt, 2 x 5 l   (not Oat Milk, that was the tester, too yellow)
LIVING ROOM  Dulmere "Fog 3"
ELSIE  "Quiet Sea", washable, one coat was enough
JONAH  white. he wants black. no.
stairs woodwork: satin white, water based

living room window 214 x 131 cm
stairs 13 steps, 84 wide
utility door 72.5 !!! washing machine only just fits
loft hatch 58 x 71
""")
add("Phone photos/IMG_20250422_101733.jpg", D(2025, 4, 22), """
@ DULMERE; Interior matt

# OAT HUSK

Batch | 7730-B
5 litres | covers 60 square metres
Drying time | 4 hours

^ Stir well. Keep from frost.
""", look="photo", family="sans", w=700, clock="10:17:33")
add("House/council tax/council tax 2024.pdf", D(2024, 9, 16), f"""
@ Marlbeck Council; Town Hall, Marlbeck MB1 1TH; Account 5520 118 3

# COUNCIL TAX BILL 2024 TO 2025

{US}

Band | D
Full year | £2,148.60
From 30 August 2024 to 31 March 2025, 214 days | {gbp(round(2148.60 * 214 / 365, 2))}
Paid in 6 instalments from | 1 October 2024
""")
add("House/council tax/bill 2025-26.pdf", D(2025, 3, 10), f"""
@ Marlbeck Council; Town Hall, Marlbeck MB1 1TH; Account 5520 118 3

# COUNCIL TAX BILL 2025 TO 2026

{US}

Band | D
Year from 1 April 2025 | £2,246.30
Instalments | 10, from 1 April 2025
Each | £224.63

Bins: refuse on Monday in odd weeks, recycling on Monday in even weeks. Garden waste from March to November, £42 a year, not included.
""")
add("Scans/scan0031.pdf", D(2025, 10, 27), f"""
@ Marlbeck Council; Town Hall, Marlbeck MB1 1TH

> 27 October 2025
> Account 5520 118 3

{US}

# Your council tax band

Dear Mr and Mrs Aldous,

You asked for the band of your house to be looked at again. The valuation officer compared it with numbers 19, 23 and 31 and has moved it from band D to band C.

The change counts from 1 April 2025. Your charge for this year is now £1,996.71. We take the difference of £249.59 off your last instalments.

~ Colin Ashdown; Council Tax Office
""", look="scan")
add("House/council tax/bill 2026-27.pdf", D(2026, 3, 9), f"""
@ Marlbeck Council; Town Hall, Marlbeck MB1 1TH; Account 5520 118 3

# COUNCIL TAX BILL 2026 TO 2027

{US}

Band | C
Year from 1 April 2026 | £2,071.44
Instalments | 10, from 1 April 2026
First instalment | £207.18
Other instalments | £207.14

Bins: refuse on Tuesday in even weeks, recycling on Tuesday in odd weeks. Garden waste from March to November, £46 a year, not included.
""")

# the new kitchen
add("House/kitchen/quote Aldgrove.pdf", D(2026, 4, 9), """
@ Aldgrove Interiors; Showroom, 80 Ring Road, Marlbeck MB9 2AL

# QUOTATION A-7714

> 9 April 2026

Kitchen for Mr and Mrs Aldous, 27 Fennel Lane

Units, 11, in sage | £8,240.00
Worktop, composite stone | £3,115.00
Fitting, plumbing, electrics | £4,900.00
Removal of old kitchen | £420.00
Total including VAT | £16,675.00

Delivery ten weeks after the order. 40% with the order.
""")
add("House/kitchen/kitchen - Pinnock.docx", D(2026, 4, 17), """
@ Pinnock Joinery; The Old Dairy, Skell

# Estimate, kitchen at Fennel Lane

17 April 2026

Hand-made units in ash, oiled, 9 units | £12,900
Oak worktop | £1,650
Fitting | £2,300
Total | £16,850

VAT is not charged. Electrics and plumbing are for you to arrange. I am booked until November.

Tom Pinnock
""", author="Tom Pinnock")
add("House/kitchen/Re_ kitchen.eml", D(2026, 5, 19), f"""
From: Tamsin Rowe <tamsin.rowe@example.com>
To: {KATRIN}
Cc: {MARTIN}
Subject: Re: kitchen

Hi Katrin, hi Martin,

Good to meet you on Saturday. For the drawing we talked about, with the laminate worktop instead of oak, I can do it for £14,380 including VAT, old kitchen out, plumbing and the electrics as they are.

If you want the oak after all it is £690 more.

I can hold a slot in September. I will put it all in a proper agreement with the drawing and you can sign it in June.

Best,
Tamsin
Rowe Kitchens
""", clock="13:27")


def kitchen(price="£14,380", start="14 September 2026", balance="£5,752", extra="", rev="Revision C, 18 June 2026", when=D(2026, 6, 18), units="[-sage green-]{+dark blue, D-14+}", comment=None):
    return dict(text=f"""
# Agreement for a new kitchen

Customer | Martin and Katrin Aldous, {HOME}
Contractor | Rowe Kitchens, Tamsin Rowe, 5 Lime Works, Marlbeck
Drawing | RK-0326, sheet 2

## Price

Price including VAT | {price}
Deposit, 20% of the first price, paid on signing | £2,876
On delivery of the units | £5,752
On completion | {balance}

## Dates

Work starts on {start} and takes about three weeks. The old kitchen is out on the first day. There is no water in the kitchen for four days.

## Included

- 10 units, {units}, soft closing
- worktop in laminate, oak pattern, 38 mm
- sink, tap and extractor
- removal of the old kitchen
{extra}
## Not included

- oven, hob and fridge, bought by the customer
- painting
- floor

## Changes

A change counts when both sides have agreed it in writing. The drawing shows the sockets.

Tamsin Rowe, 18 June 2026
Katrin Aldous, 22 June 2026
Martin Aldous, 22 June 2026
""", day=when, author="Tamsin Rowe", header=f"Rowe Kitchens    RK-0326    {rev}", footer="Page 1", tracked=("Tamsin Rowe", when), comment=comment)


KITCHEN = "House/kitchen/Rowe agreement RK-0326.docx"
add(KITCHEN, D(2026, 6, 22), make_docx(**kitchen()))
add("House/kitchen/ideas.docx", D(2026, 3, 29), """
# Kitchen, what we want

- a drawer that Moss cannot open
- socket on the island? There is no island. Socket by the window then
- no more brown
- Oven at eye level (M's back)
- K: oak worktop. M: oak is work. K: M does not do the work

Budget: 15,000 at most, from the savings, not a loan.

We ask three firms: Aldgrove, Pinnock, and the woman Birte had (Rowe).
""")
add("House/appliances.xlsx", D(2026, 5, 31), {"List": [["Thing", "Make", "Bought", "Price", "Guarantee until", "Where is the receipt"],
    ["Washing machine", "Wessling W7", D(2024, 9, 14), 449.0, D(2029, 9, 13), "Phone photos"], ["Dishwasher", "Wessling D2", D(2026, 1, 31), 389.0, D(2028, 1, 30), "email"],
    ["Fridge", "Norrfrost 200", D(2021, 9, 4), 329.0, D(2023, 9, 3), "lost"], ["Lawn mower", "Tuft 34", D(2025, 4, 5), 139.0, D(2027, 4, 4), "blue folder"],
    ["Vacuum cleaner", "Sorbo Cat & Dog", D(2023, 11, 24), 219.0, D(2025, 11, 23), "blue folder"], ["Total", None, None, "=SUM(D2:D6)"]]})
add("Phone photos/IMG_20240914_154410.jpg", D(2024, 9, 14), make_receipt("HOUSE OF HOBS, MARLBECK", D(2024, 9, 14), [("Wessling W7 wash.mach.", "449.00"), ("Delivery", "25.00")], "5 yrs", "washer", "15:44:10"))

# ================================================================== bills

METER = {"el": 71804, "gas": 30216}
RATE = {2024: ("Halden Fixed 24", 26.10, 6.31), 2025: ("Halden Steady 12", 24.86, 5.94)}
QUARTERS = [(D(2024, 8, 30), D(2024, 9, 30), 262, 480), (D(2024, 10, 1), D(2024, 12, 31), 905, 4210), (D(2025, 1, 1), D(2025, 3, 31), 871, 4630), (D(2025, 4, 1), D(2025, 6, 30), 742, 1490),
            (D(2025, 7, 1), D(2025, 9, 30), 731, 610), (D(2025, 10, 1), D(2025, 12, 31), 918, 3980), (D(2026, 1, 1), D(2026, 3, 31), 1002, 4390), (D(2026, 4, 1), D(2026, 6, 30), 764, 1380)]


def energy_bill(i, start_balance):
    """Text of one quarterly bill, and the balance after it."""
    a, b, el, gas = QUARTERS[i]
    name, p_el, p_gas = RATE[2024 if a < D(2025, 10, 1) else 2025]
    days = (b - a).days + 1
    before = {k: METER[k] + sum(q[2 if k == "el" else 3] for q in QUARTERS[:i]) for k in METER}
    net = round(el * p_el / 100, 2) + round(gas * p_gas / 100, 2) + round(days * .521, 2) + round(days * .298, 2)
    vat = round(net * .05, 2)
    paid = 162 * (1 if i == 0 else 3) if i < 6 else 162 * 2 + 148 if i == 6 else 148 * 3
    balance = round(start_balance + paid - net - vat, 2)
    return f"""
@ Halden Power; PO Box 12, Lindon Cross LX2 8HP; Customer number 3301882

> {nice(b + dt.timedelta(days=8))}

{US}

# YOUR ENERGY BILL

{nice(a)} to {nice(b)}

Tariff | {name}{', fixed until 30 September ' + ('2025' if a < D(2025, 10, 1) else '2026')}
Balance before this bill | {gbp(abs(start_balance))}{' in credit' if start_balance > 0 else ' owing' if start_balance else ''}

! What | Used | Price | Amount
Electricity | {el} kWh | {p_el:.2f}p | {gbp(round(el * p_el / 100, 2))}
Gas | {gas} kWh | {p_gas:.2f}p | {gbp(round(gas * p_gas / 100, 2))}
Standing charge, electricity | {days} days | 52.10p | {gbp(round(days * .521, 2))}
Standing charge, gas | {days} days | 29.80p | {gbp(round(days * .298, 2))}
VAT 5% | | | {gbp(vat)}
Total of this bill | | | {gbp(net + vat)}

You paid by direct debit | {gbp(paid)}
Balance now | {gbp(abs(balance))}{' in credit' if balance >= 0 else ' owing'}

Meter readings: electricity {before['el']} to {before['el'] + el} (smart meter), gas {before['gas']} to {before['gas'] + gas} (kWh, smart meter).

^ Leaving a fixed tariff early costs £50 for each fuel. No charge applies in the last 49 days.
""", balance


ENERGY_NAMES = ["Bills/Halden first bill.pdf", "Bills/Halden 2024 Q4.pdf", "Downloads/statement_3301882.pdf", "", "Bills/Halden sept.pdf", "Downloads/statement_3301882 (1).pdf", "Bills/energy winter 26.pdf"]
BALANCE = 0
for _i, _path in enumerate(ENERGY_NAMES):
    _text, BALANCE = energy_bill(_i, BALANCE)
    if _path:  # one bill was never saved
        add(_path, QUARTERS[_i][1] + dt.timedelta(days=8), _text)
add("Bills/Halden new tariff.pdf", D(2025, 9, 2), """
@ Halden Power; PO Box 12, Lindon Cross LX2 8HP; Customer number 3301882

> 2 September 2025

# Your new tariff from 1 October 2025

Dear Mr Aldous,

Thank you for choosing Halden Steady 12.

! | Until 30 September 2025 | From 1 October 2025
Electricity, per kWh | 26.10p | 24.86p
Gas, per kWh | 6.31p | 5.94p
Fixed until | 30 September 2025 | 30 September 2026

If you do nothing when the fixed time ends you move to our variable tariff.
""")
add("Emails saved/Your direct debit is changing.eml", D(2026, 2, 12), f"""
From: Halden Power <hello@example.com>
To: {MARTIN}
Subject: Your direct debit is changing

Hello Martin,

You use a little less energy than we thought.

Your monthly payment goes down from £162.00 to £148.00.
First payment of the new amount: 5 March 2026.

You don't have to do anything. We look at your payment again in the autumn.

Halden Power
""", html=True, clock="06:12")
add("Bills/water.pdf", D(2026, 1, 21), f"""
@ Marl Valley Water; Reservoir House, Marlbeck MB8 0WW; Account 440-2217-09

# WATER BILL 2025

{US}

Used | 128 cubic metres | £2.44
Water and waste water | | {gbp(128 * 2.44)}
Fixed charge | | £98.50
Total | | {gbp(128 * 2.44 + 98.5)}

Payment plan for the coming year: £35.00 a month.
""")
add("Bills/Loopline contract.pdf", D(2024, 9, 20), f"""
@ Loopline; Broadband, 18 Signal Street, Port Merrow PM1 9LL; Customer 77-41093

# YOUR CONTRACT IN SHORT

> 20 September 2024

Customer | Martin Aldous
Service | Loop 150, no phone line
Speed | 150 Mbit/s down, 28 Mbit/s up
Starts | 12 October 2024
Minimum term | 24 months, to 11 October 2026
Price | £32.50 a month
Router | lent, please return it when you leave

## Price changes

We may raise the price once a year in April. We tell you at least 30 days before.

## Leaving

Give 30 days' notice, by email or in your account. If you leave before the end of the minimum term you pay £18.00 for each month that is left.
""")
add("Emails saved/A change to your price.eml", D(2026, 2, 26), f"""
From: Loopline <hello@example.com>
To: {MARTIN}
Subject: A small change to your price

Hi Martin,

From 1 April 2026 Loop 150 costs £35.20 a month. That is £2.70 more than you pay now.

Your minimum term does not change. You can see your contract in your account.

Thanks for being with us,
Loopline
""", html=True, cte="base64", clock="07:01")
add("Bills/subscriptions.xlsx", D(2026, 5, 9), {"now": [["What", "Who", "Per month", "Per year", "Ends or renews", "Remark"],
    ["Zephyr Mobile", "Katrin", 11.0, "=C2*12", "any month", ""], ["Zephyr Mobile", "Martin", 14.0, "=C3*12", D(2027, 1, 8), "with phone, 24 months"], ["Flickerbox", "all", 9.99, "=C4*12", "any month", "share with Stefan?"],
    ["Tonearm music", "all", 13.99, "=C5*12", "any month", "family plan"], ["Weekly Lantern", "Katrin", 6.5, "=C6*12", D(2026, 11, 2), "paper on Saturday, app"], ["Cloudbox 200 GB", "Martin", 2.49, "=C7*12", "any month", ""],
    ["Marlbeck Library friends", "all", None, 20.0, D(2026, 9, 30), ""], ["Total", None, "=SUM(C2:C8)", "=SUM(D2:D8)"]],
    "stopped": [["What", "Stopped on", "Was per month"], ["Ironworks Gym", D(2025, 8, 31), 27.0], ["Meal box", D(2024, 2, 11), 38.0], ["Flickerbox extra screens", D(2025, 3, 1), 4.0]]}, author="Martin Aldous")
add("Emails saved/gym.eml", D(2025, 7, 29), f"""
From: Ironworks Gym <desk@example.com>
To: {MARTIN}
Subject: Your membership

Hi Martin

Got your message. Membership 2093 stops on 31 August 2025, last payment 1 August. Please hand in the locker key (deposit £10 back).

Sorry about your back!

Dee, front desk
""", clock="15:33")
add("Bills/phone contract Martin.pdf", D(2025, 1, 9), """
@ Zephyr Mobile; PO Box 300, Port Merrow PM2 1ZM

# CONTRACT SUMMARY

Number | 07700 900 482
Name | Martin Aldous
Plan | 20 GB, calls and texts included
Handset | Phone 6a, 128 GB
Start | 9 January 2025
Minimum term | 24 months, to 8 January 2027
Monthly payment | £14.00
Abroad | 12 GB a month may be used in the EU at no extra cost, for up to 60 days a year
""")

# ================================================================== the car

CAR = "Corvane Tourer 1.5, blue, MB19 KXT"
add("Car/purchase.pdf", D(2022, 5, 14), f"""
@ Brockholt Cars; 200 Lindon Road, Marlbeck MB9 7EE

# SALES INVOICE 6602

> 14 May 2022

Mr M Aldous, {FLAT}

Car | {CAR}
Chassis number | CVN7T19X40027713
First registered | 21 March 2019
Mileage | 38,412
Price | £11,450.00
Part exchange, old car | £900.00
Paid by bank transfer | £10,550.00

Warranty: 12 months on engine and gearbox. Two keys and the service book handed over.
""")
for path, day, miles, till, advice in [("Car/MOT 24.pdf", D(2024, 9, 17), 58204, D(2025, 9, 16), "Rear brake discs worn, not yet too thin"),
                                       ("Downloads/certificate (2).pdf", D(2025, 9, 18), 66931, D(2026, 9, 17), "Both rear tyres close to the limit, 2.1 mm. Slight oil mist on the left rear damper")]:
    add(path, day, f"""
@ Test Station 4471; Ridge Motors, Marlbeck

# VEHICLE TEST CERTIFICATE

Registration | MB19 KXT
Make and model | Corvane Tourer
Tested | {nice(day)}
Mileage | {miles:,}
Result | PASS
Expires | {nice(till)}

## Advice

{advice}.

You may have the car tested up to one month before the certificate expires and keep the expiry date.
""")
for path, day, y, prem, vol, miles in [("Car/insurance 25.pdf", D(2025, 1, 24), 2025, 533.10, 200, 9000), ("Downloads/RM_documents_0126.pdf", D(2026, 1, 23), 2026, 486.20, 200, 10000)]:
    add(path, day, f"""
@ Redfern Motor Insurance; Redfern Court, Port Merrow PM4 4RC; Policy RM-551-20873

# CERTIFICATE AND SCHEDULE

Vehicle | {CAR}
Policy holder | Martin Aldous
May drive | Martin Aldous, Katrin Aldous
Cover | Comprehensive
Period | 9 February {y} to 8 February {y + 1}
Use | Private, and travel to one place of work
Mileage a year | up to {miles:,}
Premium | {gbp(prem)}, paid once

Compulsory excess | £150
Voluntary excess | £{vol}
Windscreen | £75 to replace, repair is free

Driving abroad: full cover in the EU for up to {30 if y < 2026 else 45} days in each policy year. Tell us before a longer trip.
{'Breakdown cover is not included.' if y < 2026 else 'Breakdown cover: included at home and on the road. Not included abroad.'}
""")
add("Car/quote timing belt.pdf", D(2025, 11, 10), """
@ Dunning's Garage; 14 Foundry Street, Marlbeck MB3 8DG

# ESTIMATE

> 10 November 2025

MB19 KXT, Corvane Tourer, 68,040 miles

Timing belt kit | £212.00
Water pump | £86.00
Labour, 4.5 hours | £272.00
VAT 20% | £114.00
Total | £684.00

The belt is due at 70,000 miles or 7 years.
""")
add("Car/ridge motors price.txt", D(2025, 11, 12), """rang Ridge Motors, 12 Nov
belt 595 with VAT. without the pump! pump "only if it leaks"
first free day 15 december
loan car 20 a day
""")
add("Emails saved/Re_ belt.eml", D(2025, 11, 17), f"""
From: Pete Dunning <pete.dunning@example.com>
To: {MARTIN}
Subject: Re: belt

Martin,

alright, 640 with the pump and VAT, cash or card I don't mind. Can't do the loan car for free as well though, take the bus.

Bring it in Thursday week, the 27th, before 8.30. You will have it back the day after.

Pete

> Pete, Ridge want 595 for the belt. If you can get near that with the
> pump included I'd rather leave it with you.
> Martin
""", clock="12:20")
add("Car/Dunning 27 11 25.pdf", D(2025, 11, 28), """
@ Dunning's Garage; 14 Foundry Street, Marlbeck MB3 8DG

# INVOICE 25-1163

> 28 November 2025

MB19 KXT, 68,377 miles

Timing belt and water pump, as agreed | £640.00
Wiper blades, pair | £22.50
Total including VAT | £662.50
Paid by card | £662.50

Belt changed at 68,377 miles. Next one at 138,000 miles or November 2032.
Please look at the rear tyres soon.
""")
add("Phone photos/IMG_20260214_111208.jpg", D(2026, 2, 14), make_receipt("TREADWELL TYRES", D(2026, 2, 14), [("2x 205/55 R16 rear", "158.00"), ("Fitting, balance", "24.00"), ("Old tyres", "5.00")], "Car", "tyres", "11:12:08"))
add("Phone photos/IMG_20250612_183009.jpg", D(2025, 6, 12), f"""
@ Marlbeck Council; Parking Services, Town Hall

> 9 June 2025

# PENALTY NOTICE MB 7740 2281

Vehicle | MB19 KXT
Place | Corn Market, bay 14
Date and time | 5 June 2025, 10:52
Reason | Parked after the paid time ended

The penalty is £70. If you pay before 23 June 2025 it is £35.

If you think this is wrong, write to us before you pay. A payment ends the matter.
""", look="photo", family="sans", clock="18:30:09")
add("Car/parking appeal.docx", D(2025, 6, 13), f"""
> {HOME}
> 13 June 2025

Marlbeck Council, Parking Services

# Penalty notice MB 7740 2281

Dear Sir or Madam,

I had paid until 11:00. The machine printed 10:40 because its clock was twenty minutes slow. A photo of the ticket and one of my phone beside the machine are attached. The man in the paper shop knows about the clock.

Please cancel the penalty.

Martin Aldous
""", author="Martin Aldous")
add("Emails saved/MB 7740 2281.eml", D(2025, 7, 8), f"""
From: Marlbeck Council Parking <parking@example.com>
To: {MARTIN}
Subject: MB 7740 2281

Dear Mr Aldous,

We checked the machine at Corn Market. The clock was wrong between 2 and 6 June. The penalty is cancelled and you do not need to pay anything.

Parking Services
""", cte="base64")

# ================================================================== Moss, the dog

add("Moss/adoption contract.pdf", D(2023, 6, 12), """
@ Fellside Dog Rescue; High Fell Farm, Skell

# ADOPTION AGREEMENT

> 12 June 2023

Dog | Moss, male, neutered, black and white crossbreed
Born | about March 2019
Chip | 985 000 014 227 361
New owners | Katrin and Martin Aldous
Fee | £280.00

- Moss lives in the house, not in a kennel.
- If you can no longer keep him, he comes back to us. You may not sell him or give him away.
- He is afraid of fireworks and of men with umbrellas.
- He has had: distemper, parvo, leptospirosis on 2 May 2023.

~ Agnes Fell; For the rescue

~ Katrin Aldous; New owner
""")
for path, day, y, limit, prem in [("Moss/Tailwind 2024.pdf", D(2024, 5, 27), 2024, 4000, 21.80), ("Moss/pet insurance.pdf", D(2025, 5, 26), 2025, 7000, 29.40), ("sort me/Tailwind_renewal_doc3.pdf", D(2026, 5, 28), 2026, 7000, 34.15)]:
    add(path, day, f"""
@ Tailwind Pet Cover; 5 Harbour Walk, Port Merrow PM1 5TP; Policy TW-104-88213

# YOUR PET INSURANCE

Pet | Moss, crossbreed, born March 2019
Period | 12 June {y} to 11 June {y + 1}
Vet fees | up to £{limit:,} a year
Excess | £{'95' if y < 2026 else '120'} for each condition in each year
You also pay | {'nothing more' if y < 2026 else '10% of the rest of each claim, because Moss is now over 7'}
Injury to others | up to £1,000,000
Premium | {gbp(prem)} a month

Not covered: vaccinations, worming, teeth cleaning, food.
{'Known conditions: none.' if y < 2025 else 'Known conditions: left knee, seen in October 2024, is covered. Teeth are not.'}
""")
for path, day, no, rows, note in [("Moss/vet oct 24.pdf", D(2024, 10, 8), 3391, [("Consultation", 48), ("X-ray, left knee", 186), ("Pain relief, 10 days", 27.4)], "Mild arthritis in the left knee. Keep him slim. Weight 21.4 kg."),
                                  ("Downloads/invoice 4688.pdf", D(2026, 5, 14), 4688, [("Yearly booster", 58), ("Worming tablets, 4", 31.2), ("Artiflex 50 mg, 60 tablets", 44)], "One Artiflex a day with food, as before. Weight 23.9 kg, a little too much.")]:
    add(path, day, f"""
@ Beck End Vets; 2 Beck End, Marlbeck MB5 2BE; Dr S Lindgren, Dr O Farrow

# INVOICE {no}

> {nice(day)}

Moss, owner K Aldous

""" + "\n".join(f"{a} | {gbp(b)}" for a, b in rows) + f"""
Total including VAT | {gbp(sum(b for _, b in rows))}

{note}
""")
add("Phone photos/IMG_20260514_094502.jpg", D(2026, 5, 14), """
@ VACCINATION CARD; Beck End Vets, Marlbeck

Name | Moss
Chip | 985 000 014 227 361

2 May 2023 | Rescue
21 May 2024 | Lindgren
19 May 2025 | Farrow
14 May 2026 | Lindgren

Next booster | 14 May 2027
Kennel cough | not given
Rabies | 11 April 2025, 3 years
""", look="photo", family="sans", w=760, clock="09:45:02")
add("Moss/tablets.docx", D(2026, 3, 5), """
@ Beck End Vets; 2 Beck End, Marlbeck MB5 2BE

# Moss Aldous, treatment plan

5 March 2026

The left knee is worse in the cold. We start with Artiflex.

- Artiflex 50 mg, one tablet every morning with food
- No long runs, two walks of 30 minutes
- Green-lipped mussel powder if you like, it does no harm
- Come back for a blood test in five months

Stop the tablets and ring us if he vomits or does not eat.

Dr S Lindgren
""", author="Beck End Vets")
add("Moss/claim form knee.docx", D(2024, 10, 14), """
# Claim, Tailwind Pet Cover

Policy | TW-104-88213
Pet | Moss
Condition | Left knee, lame since 5 October 2024
Vet | Beck End Vets, invoice 3391
Amount | £261.40
Excess | £95.00
Claimed | £166.40

Sent by post on 14 October with a copy of the invoice. K.A.
""")
add("Moss/chip.eml", D(2024, 9, 5), f"""
From: National Pet Register <pets@example.com>
To: {KATRIN}
Subject: Moss has moved!

Hello Katrin,

We have changed the address for chip 985 000 014 227 361 to 27 Fennel Lane, Marlbeck. The first phone number is yours (07700 900 317), the second is Martin's (07700 900 482).

National Pet Register
""", html=True)
add("Moss/dog sitter.txt", D(2026, 4, 3), """for whoever has Moss

food: 160 g dry in the morning, 160 g in the evening. NOT more, he lies
tablet in the morning in a bit of cheese
walk before 8 and about 5, 30 min
no stairs if he limps
lead: hook behind the door. harness is too small now
birte (25) has a key. vet beck end 01632 960 118
kennels "Lower Skell Boarding": 24 a night, needs the vaccination card, they want kennel cough too!!
""")

# ================================================================== the children

SCHOOL = "@ Marlbeck Primary School; Chapel Road, Marlbeck MB4 5PS; office@example.com"
add("Kids/school/term dates 25-26.pdf", D(2025, 5, 12), f"""
{SCHOOL}

# TERM DATES 2025 TO 2026

! Term | First day | Last day
Autumn, first half | Wednesday 3 September 2025 | Friday 24 October 2025
Autumn, second half | Monday 3 November 2025 | Friday 19 December 2025
Spring, first half | Monday 5 January 2026 | Friday 13 February 2026
Spring, second half | Monday 23 February 2026 | Friday 27 March 2026
Summer, first half | Monday 13 April 2026 | Friday 22 May 2026
Summer, second half | Monday 1 June 2026 | Tuesday 21 July 2026

Training days, no school for children: 28 November 2025 and 26 June 2026.
""")
add("Kids/school/term dates.pdf", D(2026, 5, 11), f"""
{SCHOOL}

# TERM DATES 2026 TO 2027

! Term | First day | Last day
Autumn, first half | Thursday 3 September 2026 | Friday 23 October 2026
Autumn, second half | Monday 2 November 2026 | Friday 18 December 2026
Spring, first half | Monday 4 January 2027 | Friday 12 February 2027
Spring, second half | Monday 22 February 2027 | Thursday 25 March 2027
Summer, first half | Monday 12 April 2027 | Friday 28 May 2027
Summer, second half | Monday 7 June 2027 | Wednesday 21 July 2027

Training days, no school for children: 27 November 2026 and 25 June 2027.
""")
for path, day, text in [("Downloads/Newsletter-March-26.pdf", D(2026, 3, 13), """
# NEWS FROM MARLBECK PRIMARY, MARCH

Dear families,

Year 3 grew cress in the dark and in the light. The cress in the dark tasted better.

## Year 6

The trip to Ravensgill Lodge is from Monday 15 June to Friday 19 June 2026. The balance is due by 1 May.

## Lost property

We have nineteen left gloves. Please look.

## Nuts

We have children with serious allergies in three classes. Please keep all nuts out of lunch boxes, and sesame bars too.

Mrs Okonjo-Bell, Head teacher
"""), ("Kids/school/newsletter june.pdf", D(2026, 6, 19), """
# NEWS FROM MARLBECK PRIMARY, JUNE

Dear families,

Sports day is on Thursday 2 July, or on 9 July if it rains. Bring a hat and water.

## Teachers next year

Year 4 goes to Miss Tranter. Year 1 goes to Mr Oyelle. We say goodbye to Mr Lamb, who moves to the coast.

## Lunch

Lunch costs £2.75 from September. It was £2.60.

## Year 6

The leavers' assembly is on Friday 17 July at 14.00.

Mrs Okonjo-Bell, Head teacher
""")]:
    add(path, day, SCHOOL + "\n" + text)
for path, day, kid, year, rows, words in [
    ("Kids/Jonah/report 2025.pdf", D(2025, 7, 11), "Jonah Aldous", 5, [("Reading", "Secure"), ("Writing", "Working towards"), ("Maths", "Greater depth"), ("Science", "Secure"), ("Music", "Greater depth")], "Jonah asks good questions and forgets his homework. He has carried the clarinet part in the school orchestra. Days missed: 4."),
    ("Kids/Jonah/Report Y6.pdf", D(2026, 6, 26), "Jonah Aldous", 6, [("Reading", "Greater depth"), ("Writing", "Secure"), ("Maths", "Greater depth"), ("Science", "Greater depth"), ("Music", "Greater depth")], "A strong last year. Jonah explains his thinking and helps others without being asked. He is ready for secondary school. Days missed: 2."),
    ("Kids/Elsie/report.pdf", D(2026, 6, 26), "Elsie Aldous", 3, [("Reading", "Secure"), ("Writing", "Secure"), ("Maths", "Working towards"), ("Science", "Secure"), ("Music", "Secure")], "Elsie is kind and very funny. Times tables need a little practice each day, the 7s and 8s most of all. Days missed: 9.")]:
    add(path, day, f"""
{SCHOOL}

# REPORT, YEAR {year}

{kid}, {nice(day)}

! Subject | Level
""" + "\n".join(" | ".join(x) for x in rows) + f"""

{words}

Class teacher: {'Mr Lamb' if year == 5 else 'Ms Feather' if year == 6 else 'Mrs Quill'}
""")
add("Emails saved/Offer of a school place.eml", D(2026, 3, 2), f"""
From: Marlbeck Council School Admissions <admissions@example.com>
To: {KATRIN}
Subject: Offer of a school place for September 2026

Dear Parent,

Child: Jonah Aldous, born 14 November 2014
We can offer: St Aldhelm's Academy
This was your second choice.

Your first choice, Fairmead School, had 311 applications for 180 places. Jonah is number 14 on the waiting list. The distance from your home was 2.86 miles and the last place went to a child living 2.41 miles away.

Please accept or refuse by 16 March 2026.

School Admissions
""", cte="base64", clock="00:31")
add("Kids/Jonah/st aldhelms welcome.pdf", D(2026, 6, 15), """
@ St Aldhelm's Academy; Priory Hill, Marlbeck MB2 9SA

# WELCOME TO YEAR 7

> 15 June 2026

Dear Jonah, dear parents,

We look forward to seeing you in September.

First day for Year 7 | Wednesday 2 September 2026, 8.40, main hall
First day for all other years | Thursday 3 September 2026
School day | 8.45 to 15.20
Tutor group | 7 Priory
Tutor | Mr D Hallworth

## What to bring

- pencil case, ruler, scientific calculator
- PE kit in a bag with a name
- lunch, or money on the lunch account
- the signed photo form

## Phones

Phones stay switched off in bags from the gate to the gate.

## Lockers

A locker costs £12 a year. Ask at reception in the second week.

~ Helen Prys; Head of Year 7
""")
add("Kids/Jonah/uniform list.pdf", D(2026, 6, 15), """
@ St Aldhelm's Academy; Priory Hill, Marlbeck MB2 9SA

# UNIFORM

! Item | From | Price
Blazer, navy with badge | Threadgold only | £36.00
Tie, house colour | Threadgold only | £7.50
White shirt | anywhere | 
Grey trousers or skirt | anywhere | 
PE shirt with badge | Threadgold only | £14.00
Black shoes, no trainers | anywhere | 

Threadgold, 12 High Street. Order before 25 July to be sure of your size. Second-hand sale on 11 July, 10 to 12, in the canteen.
""")
add("Kids/Elsie/allergy plan school.docx", D(2024, 9, 5), """
# Allergy plan

Name | Elsie Aldous, born 3 March 2018
Class | Year 2
Allergic to | peanut, cashew, pistachio

## Mild signs

Itchy mouth, hives, stomach ache: give 5 ml Cetalin syrup and stay with her. Ring Katrin.

## Serious signs

Hoarse voice, wheeze, collapse: use the pen in the outer thigh, ring 999, then ring us. The second pen can follow after 5 minutes.

Pens are in the red bag in the school office and in Elsie's rucksack. They expire in August 2025.

Katrin 07700 900 317, Martin 07700 900 482

Agreed with the school office on 5 September 2024
""", header="Elsie Aldous    Year 2")
add("Scans/scan0034.pdf", D(2025, 11, 20), f"""
@ Marlbeck Hospital; Children's Allergy Clinic, Infirmary Road, Marlbeck

> Clinic on 18 November 2025
> Typed 20 November 2025

# Elsie Aldous, born 3 March 2018

Dear Mr and Mrs Aldous,

Elsie ate a full portion of peanut in clinic over three hours and had no reaction. She is no longer allergic to peanut. Please give her peanut butter or something like it at least twice a week, so that it stays that way.

The skin tests for cashew and pistachio are still strongly positive. She must go on avoiding both, and she still needs two pens with her at all times. New pens were prescribed today and expire in April 2027.

We see her again in 18 months.

~ Dr Ines Calloway; Dr Ines Calloway, Consultant
""", look="scan")
add("Kids/school/peanut butter.eml", D(2025, 11, 25), f"""
From: Marlbeck Primary School Office <office@example.com>
To: {KATRIN}
Subject: RE: Elsie, new letter from the clinic

Dear Mrs Aldous,

What good news. We have changed Elsie's card. She may sit at any table now. School stays nut free, so please keep the peanut butter for home!

I still need the two new pens by Friday, the old ones have run out.

Best wishes
Jackie, school office
""")
add("Kids/Jonah/clarinet hire.pdf", D(2024, 9, 23), """
@ Treble & Reed Music; 7 Arcade, Lindon Cross

# HIRE AGREEMENT

> 23 September 2024

Instrument | B flat clarinet, Aubade student model
Serial number | TR-20871
Hired by | Katrin Aldous, for Jonah
Hire | £14.50 a month
Value for insurance | £900.00

- You may buy the clarinet. We then take off 60% of the hire paid in the first 12 months.
- One free service a year.
- Give one month's notice to stop.

~ Edmund Treble; Treble & Reed

~ Katrin Aldous; Hirer
""", look="scan")
add("Emails saved/clarinet.eml", D(2026, 1, 8), f"""
From: Edmund Treble <edmund.treble@example.com>
To: {KATRIN}
Subject: Re: buying the clarinet

Dear Mrs Aldous,

The price of that model new is £612. For a used one I ask £430, and we take off 60% of the first year's hire: 12 x 14.50 = 174, so £104.40. That leaves £325.60.

The offer stands until the end of the school year. If he moves up to an intermediate model later we take it back in part exchange.

E. Treble
""", clock="17:12")
add("Kids/Elsie/otters timetable.pdf", D(2025, 9, 1), """
@ Marlbeck Otters; Swimming club, Leisure Centre, Marlbeck

# GROUPS FROM SEPTEMBER 2025

! Group | Day | Time | Lane
Ducklings | Monday | 16.30 to 17.00 | small pool
Frogs | Thursday | 17.15 to 18.00 | 1 and 2
Pikes | Tuesday | 17.45 to 18.30 | 3 and 4
Otters | Tuesday and Friday | 18.30 to 19.45 | all

Fee: Ducklings £28, Frogs and Pikes £34, Otters £52 a month. No swimming in the school holidays.
""")
add("Kids/Elsie/Elsie moves up.eml", D(2026, 3, 30), f"""
From: Marlbeck Otters <coach@example.com>
To: {MARTIN}
Subject: Elsie moves up

Hi Martin,

Elsie passed her badge on Thursday, 200 metres without stopping. After Easter she swims with the Pikes. First time is 14 April. Same price.

She needs fins, size 33 or so. Please write her name on them, last year we had four pairs the same.

Coach Danuta
""", clock="20:02")
for path, day, month, days in [("Kids/school/after school club march.pdf", D(2026, 4, 1), "March 2026", 12), ("sort me/ASC_may.pdf", D(2026, 6, 1), "May 2026", 9)]:
    add(path, day, f"""
@ Lanterns After School Club; at Marlbeck Primary School

# INVOICE {month.upper()}

Elsie Aldous

{days} afternoons to 17.30 | £11.50 | {gbp(days * 11.5)}
To pay by the 15th | | {gbp(days * 11.5)}

Late collection after 17.40 costs £5 for each started ten minutes.
""")
add("Kids/school/Ravensgill consent form.docx", D(2026, 1, 16), """
# Ravensgill Lodge, Year 6, June 2026

Child | Jonah Aldous
Cost | £265.00
Deposit, paid 16 January | £60.00
Rest, by 1 May | £205.00

Does your child take medicine? | Hay fever tablets, one in the morning
Can your child swim 50 metres? | Yes
Food | eats everything except mushrooms
I agree that my child takes part in | canoeing, climbing, night walk

Signed: Katrin Aldous, 16 January 2026
""")
add("Kids/Jonah/birthday 2025.xlsx", D(2025, 11, 9), {"Guests": [["Name", "Coming", "Food", "Parent phone"], ["Theo", "yes", "", "07700 900 221"], ["Amir", "yes", "no pork", "07700 900 640"], ["Lucas", "no, ill", "", ""], ["Freddie W", "yes", "", "07700 900 553"],
    ["Freddie B", "yes", "gluten free", "07700 900 129"], ["Nia", "yes", "", "07700 900 871"]], "Cost": [["What", "Amount"], ["Climbing hall, 7 children", 98.0], ["Pizza", 61.5], ["Cake", 0.0], ["Bags", 17.8], ["Total", "=SUM(B2:B5)"]]})
add("Kids/Elsie/Wunschzettel.txt", D(2025, 11, 30), "Liebe Oma,\n\nich wünsche mir:\n1. einen Hamster (Mama sagt nein)\n2. Flossen\n3. das Buch mit dem Fuchs, Band 3\n4. dass du an Weihnachten zu uns kommst\n\nDeine Elsie\n".encode("cp1252"))
add("Phone photos/Screenshot_20260625-203114.png", D(2026, 6, 25), make_chat("Year 6 parents", [
    ("day", "", "Thursday"), ("them", "19:58", "Theo's mum: does anyone know where we get the bus passes for St Aldhelm's?"), ("me", "20:04", "Council website, under school travel. You need a photo and the offer letter"),
    ("them", "20:11", "Nia's dad: only free if you live more than 3 miles away"), ("me", "20:12", "We are 2.2 so we pay. 310 for the year, or 38 a month"), ("them", "20:15", "Theo's mum: ouch. Bike it is"),
    ("them", "20:29", "Amir's mum: apply before 31 July or it comes late")], "bus"))

# ================================================================== Mama, in Germany

HEIM = "@ Seniorenhaus Am Wehr; Wehrgasse 4, 00431 Wernsbach; Telefon 030 23125 410"
HER = "Frau Ingeborg Brehme\nZimmer 214"
KEYS = ["Pflegebedingte Aufwendungen (EEE)", "Ausbildungsumlage", "Unterkunft", "Verpflegung", "Investitionskosten"]
HEIM_2024, HEIM_2025 = [1187.30, 59.80, 455.00, 341.10, 498.00], [1298.60, 64.10, 471.90, 358.20, 498.00]
HEIM_2026, HEIM_AUG = [1412.38, 68.40, 488.12, 371.54, 512.60], [1598.20, 74.10, 512.30, 389.90, 512.60]


def heim(costs, percent):
    """The care home's monthly sum: rows of a table, and what is left to pay."""
    total, off = round(sum(costs), 2), round((costs[0] + costs[1]) * percent / 100, 2)
    rows = [f"{k} | {eur(c)}" for k, c in zip(KEYS, costs)] + [f"Gesamt | {eur(total)}", f"abzüglich Leistungszuschlag der Pflegekasse, {percent} % | {eur(off)}", f"Ihr Eigenanteil im Monat | {eur(round(total - off, 2))}"]
    return "\n".join(rows), round(total - off, 2)


add("Katrin/Mama/Heimvertrag.pdf", D(2024, 2, 19), f"""
{HEIM}

# HEIMVERTRAG

Bewohnerin | Ingeborg Brehme, geboren am 7. Juni 1943
Vertreten durch | Stefan Brehme und Katrin Aldous, geb. Brehme
Einzug | 1. März 2024
Zimmer | 214, Einzelzimmer, 19 m², zweiter Stock
Pflegegrad bei Einzug | 3

## § 1 Leistungen

Das Seniorenhaus überlässt der Bewohnerin das Zimmer mit Bad und stellt Pflege, Betreuung, vier Mahlzeiten am Tag, Wäsche und Reinigung. Eigene Möbel sind willkommen. Teppiche bitte nur nach Absprache, wegen der Sturzgefahr.

## § 2 Entgelt

{heim(HEIM_2024, 15)[0]}

Der Zuschlag der Pflegekasse steigt mit der Dauer des Aufenthalts: 15 % im ersten Jahr, 30 % im zweiten, 50 % im dritten, danach 75 %. Er gilt nur für die Pflegekosten und die Ausbildungsumlage.

## § 3 Zahlung

Das Entgelt wird am dritten Werktag des Monats im Voraus vom Konto der Bewohnerin abgebucht.

## § 4 Erhöhung

Steigen die Kosten, kann das Haus das Entgelt erhöhen. Es teilt die Erhöhung mindestens vier Wochen vorher schriftlich mit und begründet sie. Die Bewohnerin kann dann zu dem Tag kündigen, an dem die Erhöhung gilt.

## § 5 Abwesenheit

Ist die Bewohnerin länger als drei Tage im Krankenhaus oder auf Reisen, sinkt das Entgelt ab dem vierten Tag um 25 %, außer bei den Investitionskosten.

## § 6 Taschengeld

Das Haus führt auf Wunsch eine Barkasse. Sie wird mit höchstens 150 Euro gefüllt und monatlich abgerechnet.

## § 7 Haustiere und Besuch

Besuch ist jederzeit möglich, nachts bitte nach Anmeldung. Hunde dürfen mitkommen, wenn sie angeleint sind.

## § 8 Kündigung

Die Bewohnerin kann spätestens am dritten Werktag eines Monats zum Ende desselben Monats schriftlich kündigen. Das Haus kann nur aus wichtigem Grund kündigen. Mit dem Tod endet der Vertrag am selben Tag; das Zimmer ist innerhalb von zwei Wochen zu räumen.

## § 9 Wertsachen

Für Geld und Schmuck im Zimmer haftet das Haus nicht. Im Büro steht ein Tresor.

~ Renate Kolbow; Renate Kolbow, Hausleitung, 19. Februar 2024

~ Stefan Brehme; Stefan Brehme, 19. Februar 2024
""")
add("Katrin/Mama/Vergleich Heime.xlsx", D(2024, 1, 21), {"Tabelle1": [["Heim", "Ort", "Eigenanteil im Monat", "Wartezeit", "Eindruck", "Hund erlaubt"], ["Seniorenhaus Am Wehr", "Wernsbach", heim(HEIM_2024, 15)[1], "6 Wochen", "hell, freundlich, Garten zum Wasser", "ja"],
    ["Haus Abendruh", "Wernsbach", 2098.0, "keine", "riecht nach Kantine", "nein"], ["Stift St. Barbara", "Oberkuhlen", 2790.5, "8 Monate", "sehr schön, zu weit für Stefan", "ja"]]}, author="Stefan Brehme")
add("Katrin/Mama/Preise 2025.pdf", D(2024, 11, 27), f"""
{HEIM}

> Wernsbach, 27. November 2024

{HER}

# Neue Entgelte ab 1. Januar 2025

Sehr geehrte Frau Brehme,

die Pflegesätze wurden neu verhandelt. Ab dem 1. Januar 2025 gilt:

{heim(HEIM_2025, 15)[0]}

Ab dem 1. März 2025 steigt der Zuschlag der Pflegekasse auf 30 %. Ihr Eigenanteil beträgt dann {eur(heim(HEIM_2025, 30)[1])}.

~ Renate Kolbow; Renate Kolbow, Hausleitung
""")
add("sort me/Wehr_Schreiben_Entgelt.pdf", D(2025, 11, 26), f"""
{HEIM}

> Wernsbach, 26. November 2025

{HER}

# Neue Entgelte ab 1. Januar 2026

Sehr geehrte Frau Brehme,

wegen der neuen Tarife in der Pflege ändern sich die Entgelte. Ab dem 1. Januar 2026 gilt:

{heim(HEIM_2026, 30)[0]}

Sie haben das Recht, den Vertrag zum 1. Januar 2026 zu kündigen. Bei Fragen rufen Sie bitte Frau Tietz im Büro an.

~ Renate Kolbow; Renate Kolbow, Hausleitung
""")


def rechnung(month, day, costs, no, extra=()):
    rows, due = heim(costs, 50)
    more = "".join(f"\n{a} | {eur(b)}" for a, b in extra)
    total = round(due + sum(b for _, b in extra), 2)
    return f"""
{HEIM}

> {no}
> Wernsbach, {day}

Frau Ingeborg Brehme, Zimmer 107

# RECHNUNG {month}

{rows}{more}

Wird abgebucht | {eur(total)}

Die Abbuchung erfolgt am dritten Werktag vom Konto der Bewohnerin.
"""


JUNE_BILL = make_pdf(rechnung("JUNI 2026", "1. Juni 2026", HEIM_2026, "R-26-06-0107", [("Friseur, 12. Mai", 34.0), ("Fußpflege, 19. Mai", 29.5)]), D(2026, 6, 1))
add("Katrin/Mama/Rechnung April.pdf", D(2026, 4, 1), rechnung("APRIL 2026", "1. April 2026", HEIM_2026, "R-26-04-0107"))
add("Emails saved/WG_ Rechnung Juni.eml", D(2026, 6, 2), f"""
From: {STEFAN}
To: {KATRIN}
Subject: WG: Rechnung Juni Seniorenhaus

Hallo Kati,

anbei die Juni-Rechnung, wie immer zu deinen Akten. Die Differenz zur Rente teilen wir wie gehabt durch zwei, du kannst mir deinen Teil zum 15. überweisen.

Mama war übrigens beim Friseur und sieht aus wie die Queen. Fotos schicke ich dir.

Liebe Grüße
Stefan
""", clock="20:41", attach=[("R-26-06-0107.pdf", JUNE_BILL)])
for path, day, grad, text, look in [
    ("Katrin/Mama/Pflegegrad 2.pdf", D(2023, 2, 14), 2, "Der Gutachter war am 24. Januar 2023 bei Ihnen zu Hause. Er hat 34,5 Punkte ermittelt.\n\nSie erhalten Pflegegeld in Höhe von 316,00 EUR im Monat ab dem 1. Dezember 2022.", ""),
    ("Scans/scan0011.pdf", D(2024, 1, 11), 3, "Ihr Sohn hat am 20. November 2023 eine höhere Einstufung beantragt. Die Gutachterin war am 19. Dezember 2023 bei Ihnen. Sie hat 52,25 Punkte ermittelt.\n\nWir zahlen ab dem 1. November 2023 die Leistungen für diesen Pflegegrad. Ziehen Sie in ein Heim, zahlen wir unseren Anteil direkt an das Heim.", "scan")]:
    add(path, day, f"""
@ Pflegekasse Mittelland; Postfach 11 20, 00420 Wernsbach

> {day.day}. {'Februar' if day.month == 2 else 'Januar'} {day.year}
> Versichertennummer M 440 217 731

Frau Ingeborg Brehme

# Bescheid über Ihren Pflegegrad

Sehr geehrte Frau Brehme,

wir haben über Ihren Antrag entschieden: Sie erhalten den Pflegegrad {grad}.

{text}

Gegen diesen Bescheid können Sie innerhalb eines Monats Widerspruch einlegen.

~ M. Harms; Pflegekasse Mittelland
""", look=look)
for path, day, y, old, new, look in [("Scans/scan0027.pdf", D(2025, 6, 17), 2025, 1565.40, 1623.90, "scan"), ("Katrin/Mama/Rente ab Juli.pdf", D(2026, 6, 16), 2026, 1623.90, 1684.20, "")]:
    add(path, day, f"""
@ Rentenversicherung Mittelland; 00400 Oberkuhlen

> {day.day}. Juni {y}

Frau Ingeborg Brehme

# Anpassung Ihrer Rente zum 1. Juli {y}

Altersrente und Witwenrente bisher, nach Abzügen | {eur(old)}
Ab 1. Juli {y}, nach Abzügen | {eur(new)}

Die Beiträge zur Kranken- und Pflegeversicherung sind schon abgezogen. Der neue Betrag kommt Ende Juli auf Ihr Konto.

Bitte bewahren Sie dieses Schreiben für Ihre Steuererklärung auf.
""", look=look)
add("Emails saved/Mama Zimmer.eml", D(2025, 11, 9), f"""
From: {STEFAN}
To: {KATRIN}
Subject: Mama: neues Zimmer

Hallo Kati,

kurz zur Info: Mama ist gestern umgezogen, vom zweiten Stock ins Erdgeschoss. Sie hat jetzt die 107, mit Tür zum Garten. Der Fahrstuhl war ihr nie geheuer. Der Preis bleibt gleich.

Die Vögel am Fenster findet sie großartig, die Nachbarin (Frau Pohl) weniger.

Telefon ist neu: 030 23125 437. Am besten zwischen 16 und 18 Uhr, vorher schläft sie oder spielt Rommé.

Stefan
""", clock="21:07")
add("Emails saved/AW_ Möbel und Wohnung.eml", D(2024, 3, 24), f"""
From: {STEFAN}
To: {KATRIN}
Subject: AW: Möbel und Wohnung in der Lindenstraße

Hallo Kati,

die Wohnung ist zum 30. Juni gekündigt, die Hausverwaltung hat es bestätigt. Drei Monate, da war nichts zu machen. Die Kaution (1.080 Euro) kommt danach auf Mamas Konto.

Hausrat: Vertrag läuft bis Ende August, ich habe gekündigt.
Zeitung: läuft weiter, geht jetzt ins Heim.
Schrankwand: will keiner. Sperrmüll am 18. Juni.
Omas Nähmaschine: steht bei mir, holst du im Sommer.

Willst du das Kaffeeservice oder soll es Tante Hilde kriegen?

Stefan
""", clock="19:55", cte="base64")
add("Katrin/Mama/Vollmacht.docx", D(2023, 3, 4), """
# Vorsorgevollmacht

Ich, Ingeborg Brehme, geboren am 7. Juni 1943 in Wernsbach, bevollmächtige

- meinen Sohn Stefan Brehme
- meine Tochter Katrin Aldous, geb. Brehme

mich zu vertreten, wenn ich es selbst nicht kann. Jeder von beiden darf allein handeln. Nur beim Verkauf von Grundbesitz müssen sie gemeinsam unterschreiben.

Die Vollmacht gilt für

- Gesundheit und Pflege, auch für schwere Entscheidungen
- Aufenthalt und Wohnung
- Behörden, Renten und Versicherungen
- Konten bei der Wernsbacher Bank

Meine Patientenverfügung vom selben Tag liegt im roten Ordner bei Stefan. Eine Kopie hat Dr. Weidauer.

Wernsbach, 4. März 2023
Ingeborg Brehme
""", author="Stefan Brehme")
add("Phone photos/IMG_20251227_160412.jpg", D(2025, 12, 27), f"""
@ Seniorenhaus Am Wehr; Medikamentenplan

Name | Ingeborg Brehme, Zimmer 107
Hausarzt | Dr. Weidauer
Stand | 15.12.2025

Cardiopan 5 mg | 1 - 0 - 0
Thyrelan 75 | 1 - 0 - 0
Somnivit | 0 - 0 - 1
Dolorex 500 bei Bedarf | höchstens 3

^ Allergie: Penicillin. Trinken nicht vergessen!
""", look="photo", family="type", w=860, clock="16:04:12")
add("Katrin/Mama/Kosten Mama 2026.xlsx", D(2026, 6, 7), {"2026": [["Monat", "Heim", "Friseur usw.", "Rente", "Differenz", "Kati, die Hälfte"]] + [
    [m, heim(HEIM_2026, 30 if i < 2 else 50)[1], extra, 1623.90, f"=B{i + 2}+C{i + 2}-D{i + 2}", f"=E{i + 2}/2"] for i, (m, extra) in enumerate([("Januar", 0.0), ("Februar", 34.0), ("März", 0.0), ("April", 0.0), ("Mai", 34.0), ("Juni", 63.5)])] +
    [["Summe", "=SUM(B2:B7)", "=SUM(C2:C7)", "=SUM(D2:D7)", "=SUM(E2:E7)", "=SUM(F2:F7)"]],
    "Konto": [["Konto", "Stand", "am"], ["Wernsbacher Bank, Giro", 2310.44, D(2026, 5, 31)], ["Sparbuch", 14850.0, D(2025, 12, 31)], ["Barkasse im Heim", 62.3, D(2026, 5, 31)]]},
    author="Stefan Brehme", notes={("2026", "B4"): ("Stefan", "ab März 50 % Zuschlag, drittes Jahr")})
add("Katrin/Mama/Telefonnummern.txt", D(2025, 11, 12), """Mama             030 23125 437  (neu!)
Büro Frau Tietz  030 23125 410
Station          030 23125 414
Dr. Weidauer     030 23125 988
Stefan           030 23125 702
Tante Hilde      nur Brief, Schwerhörigkeit
Fußpflege kommt jeden 3. Dienstag
""")
add(BACKUP + "Documents/Oma Apfelkuchen.docx", D(2019, 10, 3), """
# Apfelkuchen von Oma Ingeborg

- 250 g Mehl, 125 g Butter, 80 g Zucker, 1 Ei, eine Prise Salz
- 1 kg säuerliche Äpfel
- Streusel: 200 g Mehl, 120 g Butter, 100 g Zucker, Zimt

Den Teig eine Stunde kalt stellen. Bei 180 Grad 50 Minuten backen, auf der untersten Schiene. Mama sagt: nie Umluft!
""")

# ================================================================== work and tax

add("Martin/contract Garrow.pdf", D(2021, 8, 2), """
@ Garrow Instruments; Works Road, Marlbeck MB9 4GI

# CONTRACT OF EMPLOYMENT

Employee | Martin Aldous
Job | Calibration technician
Start | 6 September 2021
Salary | £34,500 a year, paid on the 28th
Hours | 37.5 a week, flexible start from 7.00 to 9.30
Holiday | 25 days and public holidays

## 1. Trial period

Six months, with one week's notice on both sides.

## 2. Notice

After the trial period the notice is one month on your side. On our side it is one month, and one week more for each full year of service from the fifth year on, up to 12 weeks.

## 3. Sickness

Ring your team leader by 9.00 on the first day. From the eighth day we need a note from a doctor. We pay full salary for six weeks in any twelve months.

## 4. Pension

You pay 5% of your salary and we pay 6%, unless you opt out.

## 5. Carrying over holiday

Up to five days can be carried over to 31 March.

## 6. Other work

Ask us before you take a second job.

~ Lorna Garrow; Lorna Garrow, Director

~ Martin Aldous; Martin Aldous
""")
for path, day, pay, frm, more in [("Martin/letter LG april 24.docx", D(2024, 3, 18), "39,600", "1 April 2024", "You take over as deputy to Ravi in the calibration room."),
                                  ("Downloads/MA_letter_signed_copy.docx", D(2026, 3, 16), "41,200", "1 April 2026", "Your holiday goes up to 27 days from the same date, after five years counted generously. Everything else in your contract stays as it is.")]:
    add(path, day, f"""
@ Garrow Instruments; Works Road, Marlbeck MB9 4GI

{nice(day)}

Dear Martin,

Thank you for your work over the last year. From {frm} your salary is £{pay} a year.

{more}

Lorna Garrow
""", author="Lorna Garrow")


def payslip(month_day, yearly):
    gross = round(yearly / 12, 2)
    pension, ni = round(gross * .05, 2), round((gross - 1048) * .08, 2)
    tax = round((gross - pension - 1047.5) * .2, 2)
    net = round(gross - pension - ni - tax, 2)
    return f"""
@ Garrow Instruments; Works Road, Marlbeck MB9 4GI

# PAYSLIP {month_day:%B %Y}

Name | Martin Aldous
Staff number | 0174
Tax code | 1257L
Paid on | {nice(month_day)}

! | Pay | Deductions
Basic pay | {gbp(gross)} |
Income tax | | {gbp(tax)}
National insurance | | {gbp(ni)}
Pension, 5% | | {gbp(pension)}
Total | {gbp(gross)} | {gbp(tax + ni + pension)}

Net pay | {gbp(net)}
Employer's pension contribution, 6% | {gbp(gross * .06)}
""", net


for m, path in [(D(2026, 2, 28), "Martin/payslips/feb.pdf"), (D(2026, 3, 28), "Downloads/payslip.pdf"),
                (D(2026, 4, 28), "Downloads/payslip (1).pdf"), (D(2026, 5, 28), "Martin/payslips/may.pdf")]:
    add(path, m, payslip(m, 41200 if m >= D(2026, 4, 1) else 39600)[0])
add("Martin/pension statement.pdf", D(2026, 5, 15), """
@ Anvil Workplace Pensions; PO Box 77, Lindon Cross LX9 9AP; Member 330-0174

# YOUR PENSION IN MAY 2026

Name | Martin Aldous
Value on 5 April 2026 | £21,846.12
Value a year earlier | £16,902.77
Paid in by you | £1,980.00
Paid in by Garrow Instruments | £2,376.00
Growth after charges | £587.35
Normal pension age | 68
If you die before then we pay | Katrin Aldous

You can move your money to another fund at any time.
""")
add("Martin/CV Martin old.docx", D(2021, 5, 9), """
# Martin Aldous

Calibration technician, 14 years' experience

## Work

- 2014 to 2021: Prüfwerk Süd, Oberkuhlen: pressure and temperature
- 2007 to 2014: Tidewell Gauges, Port Merrow: apprentice, then technician

## Languages

English, German (good, with a terrible accent)

## Other

Driving licence, first aider, allotment
""", author="Martin Aldous")

CLIENTS = {"SK": "Verlag Steinbrück & Kahl; Am Markt 2, 00455 Oberkuhlen", "LM": "Lumen Medical Texts; 3 Exchange Row, Port Merrow PM1 2LM", "OM": "Ottersand Museum; Shore Road, Ottersand OS1 4MU"}
JOBS = [("KA-25-09", "SK", D(2025, 9, 30), "Sachbuch „Moor und Mensch“, Kapitel 1 bis 4", 21400, .14, "Katrin/Work/Rechnung KA-25-09.docx"), ("KA-25-10", "LM", D(2025, 10, 31), "Patient leaflets, 6 texts", 9800, .14, ""),
        ("KA-25-11", "OM", D(2025, 11, 28), "Exhibition texts \"Amber\"", 6150, .14, "Katrin/Work/KA-25-11 museum.pdf"), ("KA-26-01", "SK", D(2026, 1, 30), "Sachbuch „Moor und Mensch“, Kapitel 5 bis 9", 26900, .14, "Katrin/Work/Rechnung KA-26-01.docx"),
        ("KA-26-02", "LM", D(2026, 3, 27), "Study summary, dermatology", 11200, .14, "Downloads/KA-26-02.pdf"), ("KA-26-03", "LM", D(2026, 4, 30), "Patient leaflets, 9 texts", 13300, .15, "Katrin/Work/KA-26-03.pdf"),
        ("KA-26-04", "OM", D(2026, 5, 29), "Audio guide, 22 stops", 7900, .15, "Katrin/Work/KA-26-04.pdf")]
for no, client, day, what, words, rate, path in JOBS:
    if not path:  # never saved
        continue
    german = client == "SK"
    add(path, day, f"""
@ Katrin Aldous; {'Übersetzungen' if german else 'Translation German to English'}, {HOME}

{CLIENTS[client].replace('; ', chr(10))}

# {'RECHNUNG' if german else 'INVOICE'} {no}

{'Datum' if german else 'Date'} | {f'{day.day}. {"September" if day.month == 9 else "Januar"} {day.year}' if german else nice(day)}
{'Leistung' if german else 'Work'} | {what}
{'Wörter' if german else 'Words'} | {f'{words:,}'.replace(',', '.' if german else ',')}
{'Preis je Wort' if german else 'Price per word'} | {f'{rate:.2f}'.replace('.', ',') + ' EUR' if german else gbp(rate)}
{'Gesamt' if german else 'Total'} | {eur(words * rate) if german else gbp(words * rate)}

{'Zahlbar innerhalb von 30 Tagen. Nach britischem Recht nicht umsatzsteuerpflichtig.' if german else 'Please pay within 30 days to the account ending 2093. No VAT is charged.'}
""")
add("Emails saved/Re_ rates from April.eml", D(2026, 3, 20), f"""
From: Imogen Farley <imogen.farley@example.com>
To: {KATRIN}
Subject: Re: rates from April

Hi Katrin,

15 pence a word is fine for anything ordered from 1 April. The dermatology summary was ordered in February, so please bill that at the old rate.

For rush jobs (under 48 hours) we can now pay 20% on top. Ask me first.

Imogen
Lumen Medical Texts
""", clock="14:45")
add("Emails saved/Steinbrück Mahnung.eml", D(2026, 3, 18), f"""
From: {KATRIN}
To: Buchhaltung <buchhaltung@example.com>
Subject: Rechnung KA-26-01, Zahlungserinnerung

Guten Tag Frau Seifert,

meine Rechnung KA-26-01 vom 30. Januar über 3.766,00 EUR war am 1. März fällig. Bei mir ist bis heute nichts eingegangen. Vielleicht ist sie bei Ihnen untergegangen?

Bitte überweisen Sie den Betrag bis zum 31. März.

Mit freundlichen Grüßen
Katrin Aldous
""", clock="09:33")
books = [["Date", "Invoice", "Client", "Currency", "Amount", "In pounds", "Paid on"], [D(2025, 4, 30), "KA-25-05", "Lumen Medical Texts", "GBP", 1260.0, "=E2", D(2025, 5, 29)],
         [D(2025, 5, 23), "KA-25-06", "Ottersand Museum", "GBP", 2180.0, "=E3", D(2025, 6, 20)], [D(2025, 6, 30), "KA-25-07", "Verlag Steinbrück & Kahl", "EUR", 2310.0, "=E4*0.86", D(2025, 8, 4)],
         [D(2025, 7, 31), "KA-25-08", "Lumen Medical Texts", "GBP", 1946.0, "=E5", D(2025, 8, 28)]]
for (no, client, day, _, words, rate, _), paid in zip(JOBS, [D(2025, 10, 28), D(2025, 11, 27), D(2025, 12, 19), D(2026, 3, 26), D(2026, 4, 24)]):
    here = f"=E{len(books) + 1}"
    books.append([day, no, CLIENTS[client].split(";")[0], "EUR" if client == "SK" else "GBP", round(words * rate, 2), here + "*0.86" if client == "SK" else here, paid])
    if no == "KA-25-11":
        books.append([D(2025, 12, 17), "KA-25-12", "Lumen Medical Texts", "GBP", 1826.0, f"=E{len(books) + 1}", D(2026, 1, 15)])
books.append(["Total", None, None, None, None, f"=SUM(F2:F{len(books)})"])
add("Katrin/Work/Einnahmen Ausgaben 2025-26.xlsx", D(2026, 4, 26), {"Income": books, "Costs": [["Date", "What", "Amount"], [D(2025, 5, 2), "Dictionary, medical", 89.0], [D(2025, 7, 14), "Laptop", 749.0], [D(2025, 9, 1), "Translators' association", 145.0],
    [D(2025, 11, 20), "Train to Ottersand", 62.4], [D(2026, 1, 6), "Translation software, one year", 228.0], [D(2026, 4, 5), "Home office, 52 weeks at 6", 312.0], ["Total", None, "=SUM(C2:C7)"]]})
add("Katrin/Tax/calculation 2024-25.pdf", D(2025, 11, 30), """
@ Tax Office; Self Assessment, Lindon Cross LX1 1TX; Reference 51820 77364

# TAX CALCULATION 2024 TO 2025

> 30 November 2025

Mrs Katrin Aldous

Profit from self-employment | £19,002.00
Personal allowance | £12,570.00
Taxable | £6,432.00
Income tax at 20% | £1,286.40
Tax due for 2024 to 2025 | £1,286.40

## When to pay

Balance for 2024 to 2025 | 31 January 2026 | £1,286.40
First payment on account for 2025 to 2026 | 31 January 2026 | £643.20
Second payment on account for 2025 to 2026 | 31 July 2026 | £643.20

Payments on account are half of last year's tax each. If you expect to earn less you can ask us to reduce them.
""")
add("Emails saved/Fwd_ payments on account.eml", D(2026, 5, 27), f"""
From: Oswin Tarrant <oswin.tarrant@example.com>
To: {KATRIN}
Subject: Fwd: payments on account

Dear Katrin,

I have had a look at your spreadsheet. With the laptop and one client less you will earn a good deal less than last year, so I have asked the Tax Office to bring the July payment down. They take a few weeks to answer. Unless you hear from them, 643.20 is what they expect on 31 July.

I need your bank interest and the two German invoices for the 2025 to 2026 return. End of September is early enough, it is due on 31 January.

My fee for the return is 240 again.

Oswin Tarrant
Tarrant Accounts
""", clock="11:51")

# ================================================================== money

def bank(months, balance):
    """The joint account for some months, as the bank exports it. Returns the text and the last balance."""
    lines = ["Date,Description,Money out,Money in,Balance"]
    for y, m in months:
        r, day = rng("bank", y, m), lambda d: D(y, m, d)
        later = D(y, m, 1) >= D(2026, 4, 1)
        t = [(day(1), "CRESSWICK BS 88-20417-6", -OLD_PAY), (day(5), "HALDEN POWER 3301882", -(148 if D(y, m, 5) >= D(2026, 3, 5) else 162)), (day(8), "MARL VALLEY WATER", -(35 if (y, m) > (2026, 1) else 39)),
             (day(12), "LOOPLINE 77-41093", -(35.20 if later else 32.50)), (day(12), "TAILWIND PET COVER", -(34.15 if (y, m) >= (2026, 6) else 29.40)), (day(15), "S BREHME WERNSBACH", -dict([((2026, i + 1), v) for i, v in enumerate([392.46, 409.46, 244.38, 244.38, 261.38, 276.13, 231.23])]).get((y, m), 329.05)),
             (day(20), "EVENTIDE LIFE", -23.40), (day(3), "FERNHILL FH-2207-5519", -27.01), (day(23), "SAVINGS CRESSWICK EASY", -400), (day(28), "GARROW INSTRUMENTS SALARY", payslip(D(y, m, 28), 41200 if later else 39600)[1]), (day(2), "K ALDOUS WORK ACCOUNT", 1450)]
        if m not in (2, 3) or later:
            t.append((day(1), "MARLBECK COUNCIL TAX", -(207.18 if (y, m) == (2026, 4) else 207.14 if later else 224.63 if m == 10 else 141.43)))
        t += [(day(r.randint(2, 27)), r.choice(["GREENGAGE FOODS", "GREENGAGE FOODS", "CORNER MARKET 12"]), -round(r.uniform(18, 142), 2)) for _ in range(9)]
        t += [(day(r.randint(2, 27)), r.choice(["RINGWAY FUEL", "FLICKERBOX", "TREADLE BAKERY", "HIGH ST CHEMIST", "CASH MARLBECK"]), -r.choice([9.99, 12.4, 48.7, 52.1, 6.85, 40])) for _ in range(6)]
        t += [x for x in SPECIAL if (x[0].year, x[0].month) == (y, m)]
        for d, what, amount in sorted(t, key=lambda x: (x[0], x[1])):
            balance = round(balance + amount, 2)
            lines.append(f"{d:%d/%m/%Y},{what},{-amount:.2f},,{balance:.2f}" if amount < 0 else f"{d:%d/%m/%Y},{what},,{amount:.2f},{balance:.2f}")
    return "\r\n".join(lines) + "\r\n", balance


SPECIAL = [(D(2025, 10, 28), "B ACHTERBERG FENCE", -460.0), (D(2025, 11, 28), "DUNNINGS GARAGE", -662.5), (D(2026, 1, 16), "MARLBECK PRIMARY RAVENSGILL", -60.0), (D(2026, 1, 23), "REDFERN MOTOR", -486.2), (D(2026, 1, 30), "TAX OFFICE 51820", -1929.6),
           (D(2026, 1, 29), "FROM CRESSWICK EASY", 1900.0), (D(2026, 2, 14), "TREADWELL TYRES", -187.0), (D(2026, 2, 20), "FERNHILL CLAIMS H-90817", 1870.0), (D(2026, 2, 11), "NORRLAND FERRIES", -412.0), (D(2026, 4, 29), "MARLBECK PRIMARY RAVENSGILL", -205.0),
           (D(2026, 2, 13), "LANTERNS AFTER SCHOOL", -126.5), (D(2026, 4, 13), "LANTERNS AFTER SCHOOL", -138.0), (D(2026, 6, 12), "LANTERNS AFTER SCHOOL", -103.5), (D(2026, 5, 14), "BECK END VETS", -133.2), (D(2026, 6, 22), "ROWE KITCHENS DEPOSIT", -2876.0), (D(2026, 6, 19), "FROM CRESSWICK EASY", 2900.0), (D(2026, 7, 30), "TAX OFFICE 51820", -288.6)]
_text, _bal = bank([(2025, 10), (2025, 11), (2025, 12)], 2204.18)
add("Money/joint 2025 Q4.csv", D(2026, 1, 3), _text)
_text, _bal = bank([(2026, 1), (2026, 2), (2026, 3)], _bal)
add("Money/transactions.csv", D(2026, 4, 2), _text)
_text, LAST_BALANCE = bank([(2026, 4), (2026, 5), (2026, 6)], _bal)
JOINT_NOW = "Downloads/transactions(3).csv"
add(JOINT_NOW, D(2026, 6, 30), _text, mtime=stamp(D(2026, 6, 30), 7, 52))
add("Money/easy saver.pdf", D(2026, 4, 7), """
@ Cresswick Building Society; 1 Mutual Square, Lindon Cross LX1 2CB; Account 88-55102-1

# EASY SAVER, YEARLY STATEMENT

Martin Aldous and Katrin Aldous
6 April 2025 to 5 April 2026

Balance at the start | £14,212.40
Paid in | £4,800.00
Taken out | £4,340.00
Interest | £418.77
Balance on 5 April 2026 | £15,091.17
Rate | 2.85% variable
""")
add("sort me/statement kids.pdf", D(2026, 4, 8), """
@ Cresswick Building Society; 1 Mutual Square, Lindon Cross LX1 2CB

# YOUNG SAVER

! Account | Name | Balance on 5 April 2026
88-60117-4 | Jonah Aldous | £1,310.55
88-60118-2 | Elsie Aldous | £972.10

Rate: 4.10%, on up to £50 a month. Each account becomes theirs on their 18th birthday.
""")

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def budget(rows, income, extra_sheet):
    """One year as a table: a row for each kind of spending, twelve months, totals, and what is left."""
    out = [["What", *MONTHS, "Year", "Remark"]]
    for name, values, remark in rows:
        values = values if isinstance(values, list) else [values] * 12
        out.append([name, *map(float, values), f"=SUM(B{len(out) + 1}:M{len(out) + 1})", remark])
    end = len(out)
    cols = "BCDEFGHIJKLMN"
    out.append(["Total", *[f"=SUM({c}2:{c}{end})" for c in cols]])
    for name, values in income:
        values = values if isinstance(values, list) else [values] * 12
        out.append([name, *map(float, values), f"=SUM(B{len(out) + 1}:M{len(out) + 1})"])
    out.append(["Left over", *[f"={c}{end + 2}+{c}{end + 3}-{c}{end + 1}" for c in cols]])
    return {"Budget": out, **extra_sheet}


def budget_2026(savings=[400] * 12, mama=[392, 409] + [245] * 10, remark="fixed rate ends 31 Aug!", saving_note=""):
    net = [payslip(D(2026, m, 28), 39600 if m < 4 else 41200)[1] for m in range(1, 13)]
    return budget([("Mortgage", OLD_PAY, remark), ("Council tax", [141.43, 0, 0, 207.18] + [207.14] * 8, ""), ("Energy", [162, 162] + [148] * 10, ""), ("Water", [39] + [35] * 11, ""), ("Loopline", [32.5] * 3 + [35.2] * 9, ""), ("Phones and subscriptions", 58, "see list"),
                   ("Car: fuel", 120, ""), ("Car: insurance, MOT, repairs", [486.2, 187, 0, 0, 0, 0, 0, 0, 60, 0, 0, 100], ""), ("Food", 680, "we said 620"), ("Moss", [45] * 5 + [50] * 7, "without the vet"), ("Kids: clubs, clarinet, lunch", 170, ""),
                   ("Mama, our half", mama, "to Stefan on the 15th"), ("Life cover", 23.4, ""), ("House insurance", 27.01, "paid monthly"), ("Holiday", 100, ""), ("Savings, joint", savings, saving_note), ("Clothes, presents, rest", 180, "")],
                  [("Martin net", [round(x, 2) for x in net]), ("Katrin, transfer from work account", 1450)],
                  {"Big things": [["What", "When", "Guess", "Paid"], ["Kitchen", "autumn", 15000.0, 2876.0], ["Ferry", "August", 412.0, 412.0], ["School uniform Jonah", "July", 160.0, None], ["Tax Katrin", "July", 643.2, None], ["Total", None, "=SUM(C2:C5)", "=SUM(D2:D5)"]]})


BUDGET = "budget 2026.xlsx"
add(BUDGET, D(2026, 6, 23), budget_2026())
add("Downloads/budget 2026 (Martin what if).xlsx", D(2026, 5, 24), budget_2026(savings=[400] * 5 + [300] * 7, remark="what if 4.29 from September?"), author="Martin Aldous")
add("Money/Budget 2025.xlsx", D(2025, 12, 30), budget([("Mortgage", OLD_PAY, ""), ("Council tax", [0, 0, 0] + [224.63] * 7 + [141.43] * 2, "band C now"), ("Energy", 162, ""), ("Water", 39, ""), ("Loopline", 32.5, ""), ("Phones and subscriptions", [85] * 8 + [58] * 4, "gym stopped"), ("Car", 210, ""),
    ("Food", 720, ""), ("Moss", 45, ""), ("Kids", 170, ""), ("Mama, our half", [420] * 2 + [330] * 10, ""), ("Holiday", 150, ""), ("Savings, joint", 350, ""), ("Rest", 280, "")], [("Martin net", 2537), ("Katrin", 1500)], {}))
add("Money/budget 2024 flat.xlsx", D(2024, 7, 2), budget([("Rent", 1260, ""), ("Council tax", 148, ""), ("Power", 85, "Tarn"), ("Car", 190, ""), ("Food", 640, ""), ("Moss", 40, ""), ("Kids", 210, ""), ("Savings for the house", 700, ""), ("Rest", 250, "")], [("Martin net", 2537), ("Katrin", 1200)], {}), author="Martin Aldous")

# ================================================================== holidays, health, this and that

add("Holidays/2025 Wrenhaven.pdf", D(2025, 2, 3), f"""
@ Saltmarsh Cottages; 1 Quay Steps, Wrenhaven WH1 1QS

# BOOKING SC-3391

Gull Cottage, Wrenhaven | sleeps 5, dogs welcome
Arrive | Saturday 9 August 2025, from 16.00
Leave | Saturday 16 August 2025, by 10.00
Price | £784.00
Dog | £25.00
Paid | £809.00

Key safe by the back door. Code sent a week before.
""")
add("Holidays/Re_ Gull Cottage.eml", D(2025, 8, 18), f"""
From: Saltmarsh Cottages <stay@example.com>
To: {KATRIN}
Subject: Re: Gull Cottage, the shower

Dear Mrs Aldous,

Thank you for telling us about the shower. Four days without hot water is not what you paid for. We send £140 back to your card.

If you come again next summer we take 10% off, just mention this email.

Saltmarsh Cottages
""")
FERRY = make_pdf(f"""
@ Norrland Ferries; Terminal 2, Port Merrow PM9 1NF; Booking NF-6KQ27

# YOUR BOOKING

> Booked on 11 February 2026

Passengers | Martin Aldous, Katrin Aldous, Jonah Aldous, Elsie Aldous
Vehicle | MB19 KXT, car up to 1.85 m high
Pet | 1 dog, stays in a pet cabin

! Crossing | Leaves | Arrives
Port Merrow to Oosterhaven, Saturday 22 August 2026 | 20.30 | Sunday 08.15
Oosterhaven to Port Merrow, Saturday 29 August 2026 | 21.00 | Sunday 08.00

Check-in closes 45 minutes before departure.

Pet cabin with four beds | £412.00
Paid | £412.00

## Changes

You can change the date for £25 up to seven days before. We give no money back in the last 14 days.

## Your dog

Bring the chip number, the rabies vaccination and the health certificate, not older than ten days. For the way back a vet must give a worming tablet one to five days before you sail.
""", D(2026, 2, 11))
add("Emails saved/Your booking NF-6KQ27.eml", D(2026, 2, 11), f"""
From: Norrland Ferries <bookings@example.com>
To: {KATRIN}
Subject: Your booking NF-6KQ27

Thank you for booking with Norrland Ferries.

Your booking is attached. Please print it or keep it on your phone.
""", clock="21:50", attach=[("NF-6KQ27.pdf", FERRY)])
add("Holidays/NF-6KQ27.pdf", D(2026, 2, 11), FERRY)
add("Holidays/Deutschland August.docx", D(2026, 6, 21), """
# Oma-Reise, August

Sat 22 ferry in the evening. Sun 23 drive to Wernsbach, about 5 hours, stop at the lake.
Sun 23 to Sat 29: holiday flat of Frau Ziegler, Mühlweg 8, 74 euros a night, pay in cash. Dog allowed.
Mon 24: Mama at 15.00, coffee in the garden
Tue 25: Stefan's birthday (50!!), 18.00 at his place
Thu 27: vet for Moss's worming tablet, Dr. Quast, 9.30
Sat 29 ferry back

To do

- health certificate Moss (Beck End, in the week before)
- euros
- car insurance covers the EU, checked
- sewing machine from Stefan, does it fit??
""")
add("Holidays/passports.xlsx", D(2026, 1, 25), {"Sheet1": [["Who", "Country", "Kind", "Number", "Valid until"], ["Martin", "UK", "Passport", "530 118 264", D(2031, 5, 6)], ["Katrin", "Germany", "Reisepass", "C7XK 20931", D(2029, 11, 18)], ["Katrin", "Germany", "Personalausweis", "L4RT 77120", D(2027, 2, 9)],
    ["Jonah", "UK", "Passport", "561 903 377", D(2026, 10, 30)], ["Jonah", "Germany", "Kinderreisepass", "E2MN 40018", D(2025, 6, 14)], ["Elsie", "UK", "Passport", "572 440 916", D(2028, 3, 22)], ["Elsie", "Germany", "Reisepass", "C7XP 51174", D(2030, 8, 1)]]},
    notes={("Sheet1", "E6"): ("Katrin", "renewed? ask at the consulate, appointment 9 March")})
add("Emails saved/Ihr Termin im Konsulat.eml", D(2026, 4, 8), f"""
From: Honorarkonsulat Lindon Cross <termine@example.com>
To: {KATRIN}
Subject: Reisepass für Jonah Aldous liegt bereit

Sehr geehrte Frau Aldous,

der neue Reisepass für Ihren Sohn Jonah (Nummer C7XR 60825, gültig bis 8. März 2032) ist eingetroffen. Sie können ihn dienstags und donnerstags zwischen 9 und 12 Uhr abholen. Bitte bringen Sie den alten Kinderreisepass mit.

Mit freundlichen Grüßen
Honorarkonsulat Lindon Cross
""", cte="base64")
add("Holidays/packing list.txt", D(2025, 8, 7), """passports, chargers, dog bowl, Moss's tablets
swim things, 2 towels each
Elsie: PENS!! rabbit, fins
Jonah: clarinet (he says no, K says yes)
M: back cushion
the good knife
raincoats
""")
add("Holidays/ferry.ics", D(2026, 2, 11), "\r\n".join(["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Norrland//EN", "BEGIN:VEVENT", "UID:nf-6kq27@example.com", "DTSTAMP:20260211T205000Z", "DTSTART:20260822T193000Z", "DTEND:20260823T061500Z", "SUMMARY:Ferry NF-6KQ27", "LOCATION:Port Merrow\\, Terminal 2", "END:VEVENT", "END:VCALENDAR", ""]))
add("Health/dentist Katrin.pdf", D(2026, 4, 21), f"""
@ Dr P Vance, Dentist; 4 Corn Market, Marlbeck MB1 3AD

# TREATMENT PLAN

> 21 April 2026

Katrin Aldous, {HOME}

! Tooth | Treatment | Cost
Upper left 6 | Crown, ceramic | £585.00
Lower right 7 | New filling | £95.00
All | Cleaning | £52.00
Total | | £732.00

You can pay in three parts without interest. The plan is valid for six months.
""")
add("Health/Vance crown.txt", D(2026, 5, 20), """rang Vance 20 May
crown can wait, he says "a year, maybe two", only filling + cleaning now
= 147
appointment 8 sept 14.15
""")
add("Health/inhaler Jonah.jpg", D(2025, 5, 16), """
@ Chapel Road Surgery; Marlbeck

> 16 May 2025

Jonah Aldous, born 14 November 2014

Hay fever, no asthma. Lung test normal.

Lorafen 10 mg | one in the morning
Nose spray | one puff each side at night
From | April to July

~ Dr K Adeyemi; Dr K Adeyemi
""", look="photo", family="serif", w=820, clock="17:20:41")
add("Will/will draft.docx", D(2025, 1, 19), f"""
# Will of Katrin Aldous

Draft for Harker Dene, 19 January 2025, not signed

- Everything goes to Martin. If he dies before me, to Jonah and Elsie in equal parts, held in trust until they are [-18-]{{+21+}}.
- Guardians: [-Stefan Brehme-]{{+Birte Achterberg+}}, and if that is not possible, Martin's sister Fay Aldous.
- My grandmother's ring goes to Elsie.
- Moss goes to whoever has the children.

Question for Ms Dene: does my share of the flat in Wernsbach need a German will? (There is no flat any more. Delete.)
""", tracked=("Katrin", D(2025, 2, 2)))
add("Will/Re_ wills.eml", D(2025, 3, 26), f"""
From: Rosalind Dene <rosalind.dene@example.com>
To: {KATRIN}, {MARTIN}
Subject: Re: wills

Dear both,

Thank you for coming in yesterday. Both wills are signed and witnessed, and the originals are in our safe. We keep them without charge.

You changed two things at the table: the children get their share at 25, and Fay is the first guardian, with Birte Achterberg as the second. You asked me to tell you to tell Fay.

Our invoice for £360 is on its way.

Rosalind Dene
""", clock="10:30")
add("to do.txt", D(2026, 6, 28), """- bus pass Jonah (before 31 July)
- mortgage!!! by 14 August
- blazer
- MOT september
- fence: stain it, Birte has the tin
- easy saver, better rate somewhere?
- ring Loopline before October
- photos for Oma
""")
add("New Text Document.txt", D(2025, 5, 3), b"")
add("Document1.docx", D(2026, 1, 11), """
Leak, 11 January

17:40 water under the utility door, dishwasher was running
17:50 stopcock is behind the paint tins, turns CLOCKWISE, needs the pliers
18:30 rang Rudd, comes tomorrow 7.30
19:00 rang Fernhill, claim H-90817. Take pictures. Do not throw anything away.
12 Jan: Rudd: pipe behind the dishwasher split, 165, paid
""")
add("New folder/scan.pdf", D(2024, 11, 4), """
@ Chapel Road Allotments; The Secretary, R Penhale

# PLOT 14B

> 4 November 2024

Mr M Aldous

You are on the waiting list for a plot, number 6. The rent is £38 a year. The wait is about two years.

No bonfires before November. No chickens.

~ Rhoda Penhale; Secretary
""", look="scan", family="type")
add("New folder (3)/letter neighbour.rtf", D(2024, 9, 7), make_rtf("Dear Mrs Achterberg,\n\nthank you for the shed key and the cake. We are the new people at 27, Martin and Katrin, with Jonah (9), Elsie (6) and Moss (dog, loud, harmless).\n\nIf the drilling is too much, please knock.\n\nBest wishes\nKatrin Aldous\n07700 900 317"))
add("New folder (3)/Kopie von Oma Apfelkuchen.docx", D(2023, 12, 10), BEFORE[BACKUP + "Documents/Oma Apfelkuchen.docx"].data)
add("Downloads/washing machine W7 manual.pdf", D(2024, 9, 15), """
@ Wessling; Household machines

# W7 SHORT GUIDE

## Before the first wash

Remove the four transport bolts at the back. Keep them for the next move. Run one empty wash at 60 degrees.

## Programmes

! Programme | Load | Time
Cotton 40 | 7 kg | 2 h 40
Cotton 60 | 7 kg | 2 h 55
Mixed 30 | 4 kg | 1 h 10
Wool | 2 kg | 0 h 45
Quick 15 | 2 kg | 0 h 15

## Care

Clean the filter behind the flap at the bottom right every three months. Put a flat dish under it, some water always comes out.

===

## Errors

! Shown | Meaning | What to do
F05 | No water comes in | Open the tap, clean the inlet filter
F11 | Water does not leave | Clean the filter at the bottom right
F21 | Door not shut | Push until it clicks
F40 | Out of balance | Spread the washing, spin again

## Guarantee

Two years. Five years if you register the machine within 30 days.
""")
add("Downloads/washing machine registered.html", D(2024, 9, 20), """<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Thank you</title><style>body{font:16px sans-serif}</style></head>
<body><h1>Your machine is registered</h1>
<p>Model: W7<br>Serial number: WS7-24-118830<br>Bought: 14 September 2024</p>
<p>Your guarantee now runs until <b>13 September 2029</b>.</p>
<p><a href="https://www.example.com/">Back to Wessling</a></p></body></html>
""")
add("Phone photos/IMG_20260418_112250.jpg", D(2026, 4, 18), make_receipt("TREADLE BAKERY", D(2026, 4, 18), [("2 sourdough", "8.40"), ("4 buns", "6.00")], "", "bakery", "11:22:50"))
add("Phone photos/Screenshot_20260531-101502.png", D(2026, 5, 31), make_chat("Birte 25", [
    ("day", "", "Yesterday"), ("me", "18:20", "Hi Birte, are you around 22 to 30 August? Plants and post?"), ("them", "18:44", "Yes! Bin days?"), ("me", "18:51", "Refuse Tuesday even weeks, recycling odd weeks. Spare key is with you anyway"),
    ("them", "19:03", "Lovely. Alarm still the same?"), ("me", "19:04", "No, I will tell you at the fence"), ("day", "", "Today"), ("them", "10:12", "And who comes for the parcels on Mondays :)")], "birte"))
add("Phone photos/IMG_20260107_082115.jpg", D(2026, 1, 7), """
Dear Jackie,

Elsie was sick in the night. Please may she stay inside at break today and drink water.

Her pens are in the RED bag.

~ Katrin Aldous; Katrin Aldous, 7 January 2026
""", look="photo", family="hand", w=820, size=46, clock="08:21:15")
add("Old stuff/library fines 2022.txt", D(2022, 11, 3), "4 books, 6 weeks late, 3.60\npaid 3 Nov\nJonah hid the shark book in the sofa\n")
add("Old stuff/Umzug England.docx", D(2021, 6, 20), """
# Umzug nach England

- Mietvertrag Quarry Street unterschreiben
- Spedition: Kranich Umzüge, 3.480 Euro, 26. August
- Abmelden in Oberkuhlen, eine Woche vorher
- Schule für Jonah: Marlbeck Primary, Klasse 2
- Kinderarzt: Impfpässe übersetzen lassen
- Auto verkaufen
- Oma sagen, dass wir jeden Sommer kommen
""")
copy("sort me/home insurance schedule (1).pdf", "House/insurance/home insurance schedule.pdf", D(2026, 1, 11))
copy("Downloads/NF-6KQ27.pdf", "Holidays/NF-6KQ27.pdf", D(2026, 2, 12))
copy("Kids/Jonah/term dates.pdf", "Kids/school/term dates 25-26.pdf", D(2025, 9, 1))
copy("New folder/IMG_2210.pdf", "Scans/scan0031.pdf", D(2025, 11, 2))
copy("Katrin/Mama/Scan Pflegekasse.pdf", "Scans/scan0011.pdf", D(2024, 1, 20))
