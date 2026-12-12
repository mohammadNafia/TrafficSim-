# TrafficSim — defence presentation

`TrafficSim-Presentation.html` is one self-contained file: styles, fonts, scripts, screenshots, the QR
code and the experiment data are all inside it. It needs no internet and no installation (only the live
counter on slide 12 uses the network). Copy it to a USB stick and open it in Chrome or Edge.

The deck has **14 slides** and uses the website's own look: the same colour tokens (light canvas
`#eceef2`, white cards, ink `#0b1020`, cobalt `#2442ff`, orange, green, amber and red), radii, shadows,
pill buttons, mono eyebrows and the same fonts (Instrument Sans, Instrument Serif italic accents, IBM Plex
Mono, IBM Plex Sans Arabic), embedded from `web/frontend/node_modules/@fontsource` at build time. Code
panels use the site's dark ink colours.

`TrafficSim-Presentation-print.pdf` is the same deck as a PDF: landscape pages of 1600 × 900, English,
every animation and demo in a fixed final state. It has 18 pages: one per slide, and one per tab on the
two slides that have tabs (slide 3 has 2 tabs, slide 11 has 4). For an Arabic PDF, open
`TrafficSim-Presentation.html?print=1&lang=ar` and use *Print → Save as PDF* (background graphics on,
margins none), or press Ctrl+P on any slide.

## Opening

* Double-click the file, or drag it into a browser window.
* `…/TrafficSim-Presentation.html#5` opens slide 5 directly.
* `?lang=ar` / `?lang=en` chooses the language (otherwise the last one you used).
* `?notes=1` opens with the speaker notes visible; `?reduced=1` starts in reduced-motion mode.

## Keys

| Key | Action |
|---|---|
| `→` `Space` `PageDown` `↓` | next step: reveals the next point on the slide, then the next tab (slides 3 and 11), then goes to the next slide |
| `←` `PageUp` `↑` `Backspace` | previous step / tab / slide |
| `Home` / `End` | first / last slide |
| a number, then `Enter` | jump to that slide (e.g. `6` `Enter`) |
| `O` | overview of all slides as thumbnails — click one to jump (`Esc` closes) |
| `L` | English / Arabic (all text, notes, direction; remembered) |
| `N` | speaker notes (3–5 points per slide and the suggested speaker) |
| `P` | presenter window: current slide, notes, next slide, timer; kept in sync (allow pop-ups) |
| `F` | fullscreen |
| `M` | reduced motion on / off (also automatic when the system asks for reduced motion) |
| `?` | list of keys |

Mouse: click empty space on the right two thirds for next, the left third for previous (mirrored in
Arabic). Touch: swipe. Clicks inside a demo never change the slide. The control bar (bottom corner)
hides itself when the mouse is idle.

## Slides and live demos

| # | Slide | Interaction |
|---|---|---|
| 1 | Title | the background is the engine's rules running a 15×8 city live (JavaScript port) |
| 2 | Introduction: problem, five goals, the original engine | goals revealed one by one; animated counters and line-count bars per module |
| 3 | City model and classes (2 tabs) | **The grid**: click a crossroad (its lights and outgoing streets), rules revealed one by one, `city.py` defaults · **Classes**: click a class or an OOP principle |
| 4 | **Traffic light demo** | +1 minute / −1 minute / play / reset, flow 2 or 1; 18-minute timeline, all-red minute (A5), yellow with flow 1 (A6), the executed code lines highlighted |
| 5 | **Queue & priority demo** | 3×1 city: add cars and ambulances, close road (1,0)–(2,0), step / play / reset; scenarios **A2** (later ambulance in front) and **A3** (head-of-line blocking); event log and the code branch taken |
| 6 | **Dijkstra demo** | choose start and goal, click roads to change travel time (1–4) or close them; step / play / finish / reset; heap contents, distances, previous pointers, final route |
| 7 | **One tick demo** | 4×2 city, `City.tick()` phase by phase (count → lights → streets → release) with a per-vehicle driving/waiting table |
| 8 | Experiments E1 + E2 | animated charts with hover tooltips (numbers read from `assets/data/results.json`) |
| 9 | Experiments E3 + E4 + E5 | animated charts with hover tooltips; live-room tick median and p95 |
| 10 | Engine audit A1–A8 | click a card for details; "Try it" opens the matching demo with the scenario loaded |
| 11 | Web app and live city (4 tabs) | **Architecture**: animated request/state packets, click a layer · **Live sync**: step through one action from a phone to every screen · **Guards**: send an action, retry it with the same id — applied once (`live.py:376-380`), permissions and server limits · **3D app**: click a screenshot to enlarge |
| 12 | Join now | QR code (byte-identical to `assets/qr/trafficsim-live-qr.svg`), live counter, production measurements |
| 13 | Testing and conclusion | 59 / 48 / 11 / 16/16; achieved, limitations, future work |
| 14 | Thank you / questions | |

Every demo has a Reset button and works in both languages. The demos run a line-by-line JavaScript
port of the engine (`src/engine.js`); it was checked against the unchanged Python engine on 40 random
cities with roadworks, priority vehicles and full streets/queues: 1 781 vehicles, identical trip times
and routes.

Speaker rotation (suggested, same split as the team guide; change freely): Mohammed Nafea Nadhem 1–2, 8–10, 13–14;
Karrar Ahmed Obais 3–5; Mustafa Lazim Saiwan 6–7; Mohammed Baqir 11–12.

## What is live, and offline behaviour

Only slide 12 uses the network: while it is shown, the deck reads
`https://trafficsim-web-production.up.railway.app/api/live` every 5 seconds and shows the number of
people online, the simulated minute and the room name. Without internet the panel says "Offline — scan
the QR code during the live demo" and shows "—". Everything else works offline. The QR code encodes
`https://trafficsim-web-production.up.railway.app/?join`.

## Before the defence

* The title slide has visible blanks for the course, the student IDs and the date: they were not
  provided. Fill them in `src/template.html` (search for `class="blank"`) and rebuild.
* Please confirm the English spelling of the names (transliterations).
* All numbers come from `web/deliverables/FACTS.md` and the documents it lists; code excerpts are
  copied verbatim from the source files with their real line numbers.

## Rebuilding

```
python src/build.py
```

(needs Pillow, and `npm install` in `web/frontend` so the website's font files exist). `src/template.html`
holds the slides; `styles.css`, `engine.js`, `deck.js` and `demos.js` are inlined by the build, which also
embeds the website's fonts, the screenshots, the QR code and `results.json`, and copies
the code excerpts verbatim (with syntax highlighting) from the source files. Rebuild after any change to
the quoted code.

PDF: open `TrafficSim-Presentation.html?print=1` in Chrome and print to PDF (page size comes from the
file), or headless:
`chrome --headless --virtual-time-budget=5000 --print-to-pdf=TrafficSim-Presentation-print.pdf --no-pdf-header-footer "file:///…/TrafficSim-Presentation.html?print=1"`.
