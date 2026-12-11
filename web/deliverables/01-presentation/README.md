# TrafficSim — defence presentation

`TrafficSim-Presentation.html` is a single, self-contained file: all styles, scripts, diagrams,
charts, screenshots and the QR code are inside it. It needs no internet connection and no
installation. Copy it to a USB stick and open it in any modern browser (Chrome or Edge recommended).

`TrafficSim-Presentation-print.pdf` is the same deck printed to PDF (one slide per landscape page,
English). For a PDF in Arabic, switch to Arabic first and use the browser's *Print → Save as PDF*
(enable "Background graphics"; margins "None").

## Opening

* Double-click the file, or drag it into a browser window.
* `…/TrafficSim-Presentation.html#7` opens slide 7 directly.
* `…?lang=ar` opens in Arabic (`?lang=en` in English). Otherwise the last language you chose is used.
* `…?notes=1` opens with the speaker notes visible.

## Keys

| Key | Action |
|---|---|
| `→` `Space` `PageDown` `↓` | next slide |
| `←` `PageUp` `↑` `Backspace` | previous slide |
| `Home` / `End` | first / last slide |
| `L` | switch English / Arabic (all slide text, notes and direction; remembered) |
| `N` | show / hide speaker notes (3–5 points per slide and the suggested speaker) |
| `P` | open a presenter window: current slide, notes, next slide and a timer, kept in sync with the main window (allow pop-ups if the browser blocks it) |
| `F` | fullscreen |
| `?` | list of keys |

Mouse: click the right two thirds of a slide for next, the left third for previous. Touch: swipe.
The small buttons in the top corner do the same as `L`, `N`, `P`, `F` and `?`.

The suggested speakers rotate so each student presents five slides:
Mohammed Nafea Nadhem 1–4 and 20; Mohammed Baqir 5–8 and 19; Karrar Ahmed Obais 9–12 and 17;
Mustafa Lazim Saiwan 13–16 and 18. Change them freely.

## What is live, and offline behaviour

Only one thing is live: on the demo slide (18), the deck reads
`https://trafficsim-web-production.up.railway.app/api/live` every 5 seconds while that slide is shown
and displays the number of people online, the simulated minute and the room name. Nothing is
estimated or cached. Without internet (or if the server is down) the panel says "Offline — scan the QR
code during the live demo" and every value shows "—". Every other slide works fully offline.

The QR code encodes `https://trafficsim-web-production.up.railway.app/?join`.

## Before the defence

* Fill in the blank fields on the title slide if wanted (course, date): they show "—" because they
  were not provided. Student IDs and the supervisor's full name are not included for the same reason.
* Please confirm the English spelling of the names (they are transliterations).
* All numbers come from `web/deliverables/FACTS.md` and the documents it lists; code excerpts are
  copied verbatim from the source files with their real line numbers.

## Rebuilding

The HTML is generated from `src/template.html` by `python src/build.py` (needs Pillow). The script embeds
the images from `../assets` and `web/docs/screenshots/v2`, and copies the code excerpts verbatim from the
source files with their real line numbers, so rebuild after any change to the quoted code.
