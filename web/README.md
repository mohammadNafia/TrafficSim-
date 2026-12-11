# TrafficSim Web

A browser interface for the TrafficSim console program, in English and Arabic. The original
Python engine in `../TrafficSim/` runs every minute of the simulation, without changes. This
folder adds a FastAPI backend that wraps the engine and a React frontend that draws it.

![The city experience](docs/screenshots/v2/02-city.jpg)

**Version 2: the city is the interface.** The app now opens on a live 3D city drawn from the engine's
state. A short intro leads to the city, where you can:

- add vehicles, close roads and inspect anything;
- switch between the City, Heat, Routes, Graph and Dijkstra layers;
- play scenarios, or run an eight-step presentation.

See [Experience](#experience) and [docs/EXPERIENCE.md](docs/EXPERIENCE.md). The v1 workspace below is
still available at `/?classic`.

**Version 3: one live city for everyone.** The default page joins a shared city that the server runs.
Everyone who opens the link — on a laptop or by scanning the QR code on a phone — sees the same
vehicles, lights and clock, and can add vehicles and close roads. Only the server moves time forward.
See [Live city](#live-city) and [docs/REALTIME.md](docs/REALTIME.md).

**Public URL:** https://trafficsim-web-production.up.railway.app (deployment record:
[docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)).

## Contents

1. [Overview](#overview) (v1 workspace)
2. [Experience](#experience) (v2 city)
3. [Live city](#live-city) (v3, shared)
4. [Quick start](#quick-start)
5. [Architecture](#architecture)
6. [Technology](#technology)
7. [Manual install and startup](#manual-install-and-startup)
8. [API](#api)
9. [Testing](#testing)
10. [How the engine is integrated](#how-the-engine-is-integrated)
11. [Design references](#design-references)
12. [Limitations](#limitations)

## Overview

| Area | What you can do |
| --- | --- |
| **Workspace** | <ul><li>Live map of the city: crossroads, two-way streets, stop bars coloured by each light, queues and vehicles.</li><li>Vehicles animate between the real states the backend returns.</li><li>KPI strip with minute, both light phases, vehicles, waiting/moving, arrived, closed roads, average trip and progress.</li></ul> |
| **Vehicles** | <ul><li>Add regular or priority vehicles.</li><li>Pick the start and destination on the map, and preview the route, the driving time and the light the vehicle will wait at.</li><li>Search and filter the list, and inspect each vehicle: status, times and timeline.</li></ul> |
| **Playback** | <ul><li>Play and pause, step one minute, advance N minutes (up to 1000), or run until every vehicle arrives (limit 100).</li><li>Five speeds and a reset with confirmation.</li><li>Keyboard: <kbd>Space</kbd>, <kbd>→</kbd>, <kbd>F</kbd>, <kbd>+</kbd>/<kbd>−</kbd>, <kbd>Esc</kbd>.</li></ul> |
| **City editing** | <ul><li>New city up to 20×20, with default travel time, street capacity, flow and queue capacity.</li><li>Click a road to close or reopen it (routes are recomputed) or to change its travel time and capacity.</li><li>Click a crossroad to change the flow and queue capacity of each light.</li></ul> |
| **Shortest path** | The engine's Dijkstra on the current city, explained step by step and drawn on the map. |
| **Scenarios** | <ul><li>The three console demos: four directions, ambulance and roadworks, rush hour.</li><li>Run step by step, each in its own 3×3 city, so your simulation is untouched.</li></ul> |
| **Analytics** | <ul><li>Vehicles over time, trip times split into driving and waiting, busiest streets and queues, and a full statistics table.</li><li>Every value is read from the engine; nothing is estimated.</li></ul> |
| **Command mode** | The original command language (`add-vehicle`, `tick`, `status`, `roadworks`, `path`, `stats`, …), running on the same simulation. |
| **Languages** | <ul><li>English (LTR) and Arabic (RTL).</li><li>The choice is saved, and switching never resets the simulation.</li><li>The map always keeps (0,0) at the top-left, with x growing East and y growing South.</li></ul> |

## Experience

The default page (`/`) is the 3D city. It uses React Three Fiber, drei and three.js, and three.js is
loaded only when needed.

| Area | What you can do |
| --- | --- |
| **Intro** | <ul><li>A live demo city behind the title.</li><li>Choose **Explore the city** or **Watch the presentation**, or press <kbd>Esc</kbd> to skip.</li></ul> |
| **Tools** (left rail) | <ul><li>**Select / inspect** (<kbd>V</kbd>).</li><li>**Add vehicle** (<kbd>A</kbd>): start → destination → preview → type → confirm.</li><li>**Close road** (<kbd>R</kbd>), with rerouting.</li><li>**Shortest path** (<kbd>P</kbd>).</li></ul> |
| **Layers** (top) | City · Heat · Routes · Graph · Dijkstra (<kbd>1</kbd>–<kbd>5</kbd>). Each has a legend tied to engine values. |
| **Camera** | <ul><li>Perspective, isometric and top views; fit (<kbd>F</kbd>); zoom (<kbd>+</kbd>/<kbd>−</kbd>).</li><li>Focus on any object; follow a vehicle; cinematic orbit.</li></ul> |
| **Timeline** | <ul><li>Play (<kbd>Space</kbd>), step (<kbd>→</kbd>), speeds, run to completion, restart.</li><li>Event markers, and a replay of snapshots recorded in this browser, clearly marked *Replay*. The engine itself never goes back in time.</li></ul> |
| **Scenarios** | Rush hour, Emergency, Road closure, Shortest path and Sandbox, plus the three console demos. Each runs in its own city. |
| **Presentation** | <ul><li>Eight steps on the real engine (<kbd>Shift</kbd>+<kbd>P</kbd>).</li><li>Keys: <kbd>←</kbd>/<kbd>→</kbd>, <kbd>Space</kbd> to pause, <kbd>Esc</kbd> to leave.</li></ul> |
| **Command menu** | <kbd>Ctrl</kbd>/<kbd>⌘</kbd>+<kbd>K</kbd>: layers, tools, views, sheets, actions, and jump to any vehicle or crossroad. |
| **Settings** | <ul><li>Day or night theme; 3D or Lite 2D renderer; quality level, with a live FPS readout.</li><li>Sound (muted by default); language; city controls.</li></ul> |

URL flags:

- `?join` (used by the QR code) skips the intro, joins the live city and opens its panel.
- `?sandbox` opens your own private city instead of the live one.
- `?skip` skips the intro.
- `?host=<key>` makes this browser the live city's host; the key is saved and removed from the address bar.
- `?classic` opens the v1 workspace.

Without WebGL, or after a 3D error, the app falls back to the 2D map.

## Quick start

You need **Python 3.10+** and **Node.js 20+**. Node is only needed to build the frontend once.

```bash
cd web
python start.py            # installs anything missing, builds the frontend once, serves it
```

Then open http://127.0.0.1:8000. This works the same on Windows, macOS and Linux. Other options:

```bash
python start.py --dev      # API on :8000 and Vite with hot reload on http://127.0.0.1:5173
python start.py --rebuild  # rebuild the frontend before serving
python start.py --host 0.0.0.0 --port 9000
```

## Architecture

```
traffic/
├── TrafficSim/                 ← original console program (unchanged, imported as-is)
└── web/
    ├── start.py                ← cross-platform launcher
    ├── backend/
    │   ├── app/
    │   │   ├── engine.py       ← adapter: imports the original modules, bilingual messages
    │   │   ├── simulation.py   ← one user's simulation + JSON snapshots, history, events
    │   │   ├── scenarios.py    ← the console demos (menu.demo_*) run step by step
    │   │   ├── validation.py   ← the console's input limits, localized errors
    │   │   ├── models.py       ← Pydantic request bodies
    │   │   ├── main.py         ← FastAPI routes, sessions, serves frontend/dist
    │   │   └── __main__.py     ← python -m app
    │   ├── tests/test_api.py   ← pytest, including console ↔ web parity
    │   └── requirements.txt
    ├── frontend/
    │   └── src/
    │       ├── api/            ← typed client and response types
    │       ├── i18n/strings.ts ← every UI string in English and Arabic
    │       ├── store.ts        ← zustand store (language, session, selection, playback)
    │       ├── map/            ← SVG city map, geometry (+ unit tests), map card
    │       ├── components/     ← UI kit, KPI strip, playback bar, panels, event feed
    │       └── views/          ← Workspace, Shortest path, Scenarios, Analytics, Command mode, Guide
    └── docs/
        ├── DESIGN.md           ← Framer research, comparison, chosen tokens
        ├── design-research/    ← screenshots of the templates reviewed
        └── screenshots/        ← screenshots of this app
```

**The backend is the source of truth.**
- Each browser gets a session holding a real `city.City` from the original engine.
- Every request returns a full snapshot of that city, versioned and serialized from the engine
  objects.
- The frontend never simulates anything.

**Playback is driven by polling at a controlled pace.**
- While playing, the client sends `POST /tick` once per interval and waits for each answer
  before sending the next.
- Speed changes only the interval.
- Motion then interpolates each vehicle between the two real positions it was given: the queue
  slot at a light, or the street progress `(travelTime − minutesLeft) / travelTime`.

## Technology

| Layer | Stack |
| --- | --- |
| Backend | Python, FastAPI, Pydantic v2, Uvicorn, pytest + httpx |
| Frontend | React 19, TypeScript, Vite, Tailwind CSS 4, Motion, Lucide, Recharts (lazy-loaded), zustand, Vitest |
| 3D | three.js, @react-three/fiber, @react-three/drei (CameraControls), all lazy-loaded with the city scene |
| Fonts | Instrument Sans, Instrument Serif, IBM Plex Mono, IBM Plex Sans Arabic (self-hosted via @fontsource) |

## Manual install and startup

**Backend.**

```bash
cd web/backend
python -m pip install -r requirements.txt
python -m app                      # http://127.0.0.1:8000 (serves frontend/dist if it was built)
python -m app --reload             # development
```

**Frontend.**

```bash
cd web/frontend
npm ci
npm run dev        # http://127.0.0.1:5173, proxies /api to 127.0.0.1:8000
npm run build      # type-check + production build into dist/
```

## Live city

| | |
| --- | --- |
| **Shared** | One city per server. The server ticks it (1 minute per second at 1×) and sends the new state to every browser over a WebSocket. Browsers only send requests. |
| **Everyone can** | Add a vehicle (random or chosen), add an ambulance, close or reopen roads, set a nickname, see who is online and a feed of what others did. New vehicles are ringed and labelled for a few seconds. |
| **Host only** | Pause, speed, step, reset, new city, ambient traffic on/off, street travel time/capacity, light flow/queue, reopen all roads. The host is whoever opened the site once with `?host=<key>` (`TRAFFICSIM_HOST_KEY`). |
| **Limits** | 150 people, 12 connections per IP, 120 active vehicles; a guest may have 6 vehicles on the way, add one every 1.5 s, change a road every 4 s, and keep at most 3 roads closed. |
| **Resilience** | Automatic reconnect with back-off; unanswered actions are resent with the same id and applied once; older states are ignored by version number. |
| **Private sandbox** | "Open my private sandbox" (or `?sandbox`) gives you your own city as in v2; nothing you do there touches the live city. |
| **Invite** | "Invite others" shows the QR code and link of the current address. |

Protocol, state ownership, restart behaviour and scaling limits: [docs/REALTIME.md](docs/REALTIME.md).

### Environment variables (server)

| Name | Default | Meaning |
| --- | --- | --- |
| `TRAFFICSIM_HOST_KEY` | empty (no host) | Secret key for the host role |
| `TRAFFICSIM_ROOM_NAME` | `Al-Nahrain Live City` | Name shown to everyone |
| `TRAFFICSIM_MAX_PARTICIPANTS` | 150 | People in the room |
| `TRAFFICSIM_MAX_PER_IP` | 12 | Connections from one IP |
| `TRAFFICSIM_MAX_ACTIVE` | 120 | Active vehicles in the city |
| `TRAFFICSIM_MAX_REGISTER` | 2000 | Vehicle register size before the city is renewed |
| `TRAFFICSIM_ORIGINS` | empty | Extra allowed browser origins, comma-separated |

## API

- Interactive OpenAPI docs are available at http://127.0.0.1:8000/docs while the backend runs.
- Every route accepts `?lang=en|ar`. Messages, event texts and errors come back in that language.
- Positions are `[x, y]` arrays.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/health` | Liveness |
| GET | `/api/live` | Live room summary: name, online, minute, version, limits (no personal data) |
| WS | `/api/live/ws?client&name&lang[&key]` | The live city's WebSocket; see [docs/REALTIME.md](docs/REALTIME.md#4-protocol) |
| GET | `/api/meta` | Limits, defaults, light cycle and engine help text |
| POST | `/api/sessions` | Create a session (3×3 city) → snapshot. `?preset=showcase` builds the moving 7×5 demo city |
| POST | `/api/sessions/{sid}/showcase` | Replace the city with the 7×5 showcase city |
| POST | `/api/sessions/{sid}/spawn` | Add `{count, priorityShare?}` random vehicles through the normal add-vehicle path → adds `added` |
| GET | `/api/sessions/{sid}` | Current snapshot (`?since=<eventId>` for incremental events) |
| POST | `/api/sessions/{sid}/city` | New city `{width, height, travelTime?, streetCapacity?, flow?, queueCapacity?}` |
| POST | `/api/sessions/{sid}/reset` | Same size and settings, empty city |
| POST | `/api/sessions/{sid}/vehicles` | Add `{name, start, destination, priority}` |
| GET | `/api/sessions/{sid}/route-preview?sx&sy&dx&dy` | Route, driving time and entry light, without adding |
| POST | `/api/sessions/{sid}/tick` | Advance `{minutes}` (1–1000) |
| POST | `/api/sessions/{sid}/run` | Run until all arrive `{limit?}` (max 100) → adds `run` result |
| POST | `/api/sessions/{sid}/roadworks` | Close or reopen `{a, b, closed}` → adds `changes` (rerouted vehicles) |
| POST | `/api/sessions/{sid}/streets` | `{a, b, travelTime, capacity?}` |
| POST | `/api/sessions/{sid}/lights` | `{position, side, flow, queueCapacity?}` |
| GET | `/api/sessions/{sid}/path?sx&sy&dx&dy` | Dijkstra path with steps, plus `trace`: every settle, relax and skip recorded from the engine's own priority queue |
| GET | `/api/sessions/{sid}/history` | Per-minute metrics recorded by the backend |
| POST | `/api/sessions/{sid}/console` | Run one command-mode line `{line}` → adds `output` |
| POST | `/api/sessions/{sid}/scenarios` | Start a demo `{name: directions \| ambulance \| rush_hour \| road_closure \| emergency \| city_rush}` |
| GET | `/api/sessions/{sid}/scenarios/{rid}` | Demo state and snapshot |
| POST | `/api/sessions/{sid}/scenarios/{rid}/next` | Run the next demo step |

Error handling:
- Engine and validation errors return **400** with `{detail: {code, message}}`, localized.
- An unknown session returns **404** with code `session_missing`. The frontend then creates a new
  session on its own.
- The live city can be read through `/api/sessions/{id}` but every write to it returns **403**
  `live_readonly`; it changes only through the WebSocket.

## Testing

```bash
# original engine tests (unchanged)
cd TrafficSim && python -m unittest discover -s tests -t .

# backend: API, rules and console parity
cd web/backend && python -m pytest -q

# frontend: geometry and translation tests, type check and build
cd web/frontend && npm test && npm run build
```

**What the backend tests cover:**
- Response shapes and limits, including a 20×20 city.
- Entry-side waiting, priority vehicles passing red, and flow per light state.
- Full streets and full queues.
- Roadworks rerouting and unreachable destinations.
- Arabic and English errors.
- Concurrent sessions.
- The three demos running isolated from the user's city.

**Parity tests.** These run the original program as a subprocess
(`python main.py --commands < file`) on `data/test-cases.txt` and on a demo script, in both
English and Arabic. They require the web command mode to produce the same output, line by line.

## How the engine is integrated

Everything here lives in `backend/app/engine.py` and `simulation.py`; no engine file is copied
or changed.

- **Import.** `../TrafficSim` is added to `sys.path`, and the original `city`, `crossroad`,
  `vehicle`, `commands`, `menu` and `texts` modules are imported as they are.
- **Bilingual messages.**
  - The engine formats its texts with `texts.t(key, **values)` in the current language.
  - The adapter puts a tracking `t` into the engine modules' namespace (a runtime binding; the
    files are untouched). It returns a `Msg`, which is a normal `str` that also remembers its key
    and values.
  - The same event can therefore be shown again in English or Arabic, and switching language
    never needs to re-run the simulation.
- **Events and history.**
  - Each city's `tick` is wrapped per instance.
  - The wrapper records the engine's own event messages, then a metrics row: moving, waiting,
    queued, on streets and arrived.
- **Thread safety.** One re-entrant lock guards every engine call, because `texts` holds a global
  language setting.
- **Command mode.** Command mode calls the original `commands.run_command` with stdout captured,
  so its parser and output are the console's own.
- **Demos.** The step lists are the original `menu.demo_*` functions. Each demo runs in its own
  `City(3,3)`, once per language, so the step transcripts exist in both.

## Design references

The visual direction is adapted from the **Caliper** Framer template:
https://www.framer.com/marketplace/templates/caliper/

The research, comparison and token table are in [docs/DESIGN.md](docs/DESIGN.md). Only design
tokens were adapted; every component was written for this project.

The v2 city experience draws on 15 references (Framer first, then Awwwards, three.js, deck.gl,
Cesium and city games). Their URLs, screenshots and influence are listed in
[docs/EXPERIENCE.md](docs/EXPERIENCE.md#1-research). No asset was copied from any of them.

## Limitations

- **The live city is kept in memory, in one process.** A redeploy or restart starts a fresh city.
  It cannot run on more than one replica; see [docs/REALTIME.md](docs/REALTIME.md#9-scaling-limits--honest-notes).
- **Sessions are kept in memory.**
  - At most 200 sessions are kept, and the least recently used are dropped first.
  - Restarting the server clears them; the page then starts a new one on its own.
- **One engine lock serializes requests.** This is fine for a classroom or a demo, but not a
  multi-tenant service.
- **Vehicles cannot be removed or edited.** The engine has no API for this, and the web app does
  not invent one.
- **The map shows three vehicles per queue.** Longer queues show a `+n` badge, and on dense grids
  zoomed out, counts replace individual cars.
- **No end-to-end browser test suite.** The UI was checked by hand in Chrome, at desktop, tablet
  and phone widths, in both languages.
- **The 3D city needs a GPU for smooth motion.** No FPS figure is claimed, because the test browser
  throttled animation frames. Use the live FPS readout in Settings, and switch to Lite 2D on weak
  devices.
- **Replay is browser-side.** It shows snapshots this browser recorded while it was open. The
  engine has no way to rewind.
