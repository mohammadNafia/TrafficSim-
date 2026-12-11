# TrafficSim — defence presentation

`TrafficSim-Presentation.html` is one self-contained file: styles, scripts, screenshots, the QR code and
the experiment data are all inside it. It needs no internet and no installation (only the live counter on
slide 19 uses the network). Copy it to a USB stick and open it in Chrome or Edge.

`TrafficSim-Presentation-print.pdf` is the same deck as a PDF: 22 landscape pages (1600 × 900), English,
every animation and demo in a fixed final state. For an Arabic PDF, open
`TrafficSim-Presentation.html?print=1&lang=ar` and use *Print → Save as PDF* (background graphics on,
margins none), or press Ctrl+P on any slide.

## Opening

* Double-click the file, or drag it into a browser window.
* `…/TrafficSim-Presentation.html#7` opens slide 7 directly.
* `?lang=ar` / `?lang=en` chooses the language (otherwise the last one you used).
* `?notes=1` opens with the speaker notes visible; `?reduced=1` starts in reduced-motion mode.

## Keys

| Key | Action |
|---|---|
| `→` `Space` `PageDown` `↓` | next step: reveals the next point on the slide, then goes to the next slide |
| `←` `PageUp` `↑` `Backspace` | previous step / slide |
| `Home` / `End` | first / last slide |
| a number, then `Enter` | jump to that slide (e.g. `8` `Enter`) |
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
| 2 | Problem and goals | goals revealed one by one |
| 3 | Original engine | animated counters and line-count bars (hover) |
| 4 | City model | click a crossroad: its lights and outgoing streets; animated one-way streets |
| 5 | Classes (OOP) | click a class or a principle (composition, encapsulation, state machine, dataclasses, separation) |
| 6 | **Traffic light demo** | +1 minute / −1 minute / play / reset, flow 2 or 1; 18-minute timeline, all-red minute (A5), yellow with flow 1 (A6), the executed code lines highlighted |
| 7 | **Queue & priority demo** | 3×1 city: add cars and ambulances, close road (1,0)–(2,0), step / play / reset; scenarios **A2** (later ambulance in front) and **A3** (head-of-line blocking); event log and the code branch taken |
| 8 | **Dijkstra demo** | choose start and goal, click roads to change travel time (1–4) or close them; step / play / finish / reset; heap contents, distances, previous pointers, final route |
| 9 | **One tick demo** | 4×2 city, `City.tick()` phase by phase (count → lights → streets → release) with a per-vehicle driving/waiting table |
| 10–12 | Experiments E1–E5 | animated charts with hover tooltips (numbers read from `assets/data/results.json`) |
| 13 | Engine audit A1–A8 | click a card for details; "Try it" opens the matching demo with the scenario loaded |
| 14 | Architecture | animated request/state packets; click a layer |
| 15 | 3D web app | click a screenshot to enlarge |
| 16 | Live multiplayer | step through one action from a phone to every screen (measured latencies) |
| 17 | Duplicates and limits | send an action, retry it with the same id: applied once (`live.py:376-380`) |
| 18 | Deployment | production measurements |
| 19 | Join now | QR code (byte-identical to `assets/qr/trafficsim-live-qr.svg`) and live counter |
| 20 | Testing | 59 / 48 / 11 / 16/16 |
| 21 | Conclusion | achieved, limitations, future work |
| 22 | Thank you / questions | |

Every demo has a Reset button and works in both languages. The demos run a line-by-line JavaScript
port of the engine (`src/engine.js`); it was checked against the unchanged Python engine on 40 random
cities with roadworks, priority vehicles and full streets/queues: 1 781 vehicles, identical trip times
and routes.

Speaker rotation (change freely): Mohammed Nafea Nadhem 1–4, 21–22; Mohammed Baqir 5–9;
Karrar Ahmed Obais 10–13, 20; Mustafa Lazim Saiwan 14–19.

## What is live, and offline behaviour

Only slide 19 uses the network: while it is shown, the deck reads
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

(needs Pillow). `src/template.html` holds the slides; `styles.css`, `engine.js`, `deck.js` and `demos.js`
are inlined by the build, which also embeds the screenshots, the QR code and `results.json`, and copies
the code excerpts verbatim (with syntax highlighting) from the source files. Rebuild after any change to
the quoted code.

PDF: open `TrafficSim-Presentation.html?print=1` in Chrome and print to PDF (page size comes from the
file), or headless:
`chrome --headless --virtual-time-budget=5000 --print-to-pdf=TrafficSim-Presentation-print.pdf --no-pdf-header-footer "file:///…/TrafficSim-Presentation.html?print=1"`.
