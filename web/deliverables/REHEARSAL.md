# Rehearsal log

## Technical dry run — 11 December 2026 (done by the preparation tooling, not by the team)

| Check | Result |
|---|---|
| Presentation opens from a plain static server, Arabic (`?lang=ar`) | 20 slides, 15 images, 0 broken images, Arabic text present, `lang="ar"` |
| Keyboard navigation | 25 × → from slide 18 stops at slide 20 (`#20`) |
| Live counter on slide 18 against production | Showed "Al-Nahrain Live City", 0 online, minute 1616 (the clock pauses while nobody is connected — expected) |
| Offline behaviour (checked while building the deck) | Shows the "offline — scan the QR code during the live demo" message, no numbers |
| QR code embedded in the deck | Byte-identical to `assets/qr/trafficsim-live-qr.svg`, which decodes to `https://trafficsim-web-production.up.railway.app/?join` |
| Print to PDF | 20 pages, one slide per page (`TrafficSim-Presentation-print.pdf`) |
| Production join from a browser (desktop and two 390 px views) | Live drawer, presence, "Send a car" → vehicle + feed item on every view |
| Report PDF | 40 pages, rendered and inspected (cover, TOC, code, figures, results, references) |
| Defence guide PDF | 61 pages, Arabic shaped right-to-left, code left-to-right; 76 Q&A items |

## Team rehearsal — to be done by the students

Not done yet. Suggested: two full runs with a timer (target 15–20 minutes + questions), each member
answering 10 random questions from the guide §10 without notes, and one run of Plan B (local server)
with Wi-Fi switched off. Record the date, duration and weak questions here.

| Date | Duration | Who | Weak points / questions to revise |
|---|---|---|---|
| | | | |
