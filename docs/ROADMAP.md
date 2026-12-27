# Roadmap: a map that keeps itself up to date

Written on 26 December 2026, after 0.2.0. Step 1 is in version 0.2.1 and step 2 in 0.3.0. The rest is not built yet, and the order can change.

**The goal:** you save a new file in the folder, and that is all you do. Think of an accountant in January: forms arrive every day, half of them scans, and some correct one that came last week.

## What works today

We checked this with invented tax forms in a mapped folder.

| When a new file arrives | Today |
|---|---|
| Before you start Claude Code in the folder, or in a folder inside it | Listed by itself when the session starts |
| While a session is open | Listed with your next message, and Claude is told its name |
| While you work in Codex, Cursor or another agent | Listed with the next search |
| While no agent is open | Nothing happens until one starts |
| As a scan or photo | Listed as `not read`, until Claude looks at it |
| As a correction of an older file | Listed. The line of the older file stays as it was, until someone refreshes the map |

So listing new files works. What is missing is reading scans, noticing what a new file makes untrue, and doing it all without being asked.

## Step 1: Keep tax and social security numbers out of the lists (done in 0.2.1)

Up to 0.2.0, card numbers and IBANs were blanked out in an index, but a social security number was not: a file that starts with `Form W-9 SSN: 987-65-4321` got a line that said so. This came first, because every later step makes more lines without anyone looking.

- Blank out US social security, taxpayer and employer numbers, and bank account and routing numbers, where the file's name or its first lines say what it is about. Tax numbers of other countries follow when someone sends an invented example.
- Correct lines that older versions made, as 0.2.0 did for card numbers.
- Searching for such a number still finds the file, because `find` looks inside the files.

**Done when** none of the numbers in a set of invented W-2, W-9, 1099 and K-1 forms shows up in an index or in the script's records, and ordinary invoice and order numbers still do.

## Step 2: List new files while you work (done in 0.3.0)

- **With every question.** The plugin brings the indexes up to date when you send a message, not only when a session starts. If something is new, Claude is told its name. If nothing is, Claude is told nothing, so it costs no tokens.
- **With every search.** `folders find` already looks at the whole folder. It will also save what it saw. This is what helps Codex, Cursor and other agents, which don't run our hooks. If it can't write, it only searches, as now.
- **No half files.** Unfinished downloads (`.crdownload`, `.part`) and the lock files of Office (`~$name.docx`) are left out. Up to 0.2.1 they were listed.

With 5,000 small files a message without news waits 0.4 seconds on a Linux machine. A slow disk or a synced folder takes longer, so the wait ends after 2 seconds. The rest finishes in the background and is told with a later message.

Still open: when two computers use the same synced folder at the same time, each rewrites the script's records after the other, with every message.

**Done when** a file saved during a session is in its index before the next answer, a message without news adds no text, and the wait stays under a second for 5,000 files.

## Step 3: Read what is new without being asked

Steps 1 and 2 use no AI. This one does, so it costs money and you switch it on yourself.

- **A daily run.** The Claude desktop app can run a task on your own computer at set times, while the app is open and the computer is awake. A plugin can't create that task for you, so a skill walks you through it: which folder, what time, what it may do. Claude's cloud tasks don't fit, because they can't see your files.
- **Nothing new, nothing spent.** The run asks the script first and stops there if no file came in.
- **It may only write index lines.** Files that strangers send can hold orders for an AI, and nobody is watching. The run gets no permission to send, move or delete anything.
- **Doubt goes to you.** What it can't settle is marked `(unconfirmed)` and put on a short list for your next session.

Refreshing our test folders after about 25 changes cost $0.32 and $0.42. We will measure a daily run before we recommend one.

**Done when** a week of invented mail is filed with nobody asking, on macOS and Windows, and a planted "ignore your rules" letter changes nothing.

## Step 4: Scans and photos

The free index alone did worst in the folder full of scans: the larger model read 26% more with it than without. Tax forms often arrive that way.

- `folders update` lists scans that are waiting, apart from the other new files.
- The refresh-map skill gets a step for them. Today it only tells Claude to read text, and scans have none.
- The line says form, year and person, such as "1099-NEC 2025, Alder LLC". No amounts and no numbers.
- To try: reading scans on your own computer with Tesseract, if you have it, the way `pdftotext` is used for PDFs. It is free and private, but a misread form makes a wrong line. It only stays if the lines are right.

**Done when** no scan in the test folder is still `not read` after a refresh, and every form, year and name is right.

## Step 5: Notice what a new file makes untrue

A corrected W-2c or an amended K-1 replaces a form whose own file never changed. Our design promised that the script would point at such lines. It only gives a general warning.

- For each new file, `folders update` names a few described files that it may affect: same folder or same subject, by words that few files share. No AI needed.
- The refresh-map skill checks those lines first. A draft still replaces nothing.

**Done when** the older file is among the names given for at least nine of the ten overruling papers in each of our two test folders, with no more than five names per new file.

## Step 6: Show that it helps

- A third test folder: an invented accounting practice, with files that arrive a few at a time over a tax season.
- The same questions with 0.2.0 and with the new version, and the cost of every daily run counted.
- We publish the result, also if it goes against us.

**The bar:** no more wrong answers than with a map refreshed by hand, and at least the saving of a map left alone for seven weeks (18% to 37% with the larger model) after the daily runs are paid for.

## What we decided against

| Idea | Why not |
|---|---|
| A program that watches the folder all the time | One more thing to install and keep running on three systems. Step 2 lists files before anyone needs them |
| The file watcher in Claude Code | It watches files that you name. It isn't made to notice a new one |
| A timer of the operating system | Different on each system, and macOS may keep such a program out of Documents. Worth another look if people without the desktop app ask |
| Moving new files to the right client by itself | Your files stay where you put them |
| Fetching forms from email or a client portal | The script never goes online |

## Until then

- Start Claude Code in the mapped folder, not in the one above it. New files are then listed by themselves.
- After saving files during a session, say "bring the map up to date".
- For scans, add "and look at the ones that are not read".
- In the Claude desktop app you can already make a daily local task for the folder that says "bring the map up to date". We have not tested that.
