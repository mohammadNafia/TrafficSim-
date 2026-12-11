# Verified facts for the deliverables

Every number, name and URL in the presentation, the report and the defence guide must come from this
page or from the code itself. If something is not here and cannot be checked in the code, leave it out
or mark it "to be completed by the team". Dates: verification done on **11 December 2026**.

## Team and institution (provided by the team)

| | English | Arabic (as provided) |
|---|---|---|
| University | Al-Nahrain University | جامعة النهرين |
| College | College of Engineering | كلية الهندسة |
| Department | Department of Artificial Intelligence and Robotics Engineering | قسم هندسة الذكاء الاصطناعي والإنسان الآلي |
| Stage / section | Third stage, Section A | المرحلة الثالثة / شعبة A |
| Students | Mohammed Nafea Nadhem · Mohammed Baqir · Karrar Ahmed Obais · Mustafa Lazim Saiwan | محمد نافع ناظم · محمد باقر · كرار احمد عبيس · مصطفى لازم صيوان |
| Supervisor | Dr. Maher | د. ماهر |

**Not provided — leave blank, never invent:** course name/code, student IDs, submission date, the
supervisor's full name. English spellings of names are a transliteration and must be confirmed by the team.

## Links

* Live app: https://trafficsim-web-production.up.railway.app
* Join link (QR): https://trafficsim-web-production.up.railway.app/?join
* QR files: `assets/qr/trafficsim-live-qr.svg`, `assets/qr/trafficsim-live-qr.png` (2048 px, error
  correction H, decoded independently with OpenCV)
* Source code: https://github.com/mohammadNafia/TrafficSim-

## Code size (lines, including comments and blanks)

* Original engine `TrafficSim/`: 13 modules, 2 733 lines; tests `tests/test_traffic_sim.py` 632 lines,
  59 tests. Core: `city.py` 264, `crossroad.py` 111, `traffic_light.py` 79, `street.py` 65,
  `vehicle.py` 84, `shortest_path.py` 56, `side.py` 64. Console/UI: `main.py` 118, `menu.py` 454,
  `commands.py` 200, `reports.py` 201, `texts.py` 731 (EN/AR texts), `arabic_display.py` 306.
* Web backend `web/backend/app/`: `main.py` 482, `live.py` 607, `simulation.py` 418, `presets.py` 276,
  `engine.py` 144, `scenarios.py` 116, `validation.py` 81, `models.py` 68. Tests: `test_api.py` 417
  (28 test functions), `test_live.py` 198 (13). Backend total incl. tests: 2 829 lines.
* Web frontend `web/frontend/src/`: 11 703 lines of TypeScript/TSX. Largest: `exp/Hud.tsx` 794,
  `components/Panels.tsx` 706, `map/CityMap.tsx` 693, `three/Overlays.tsx` 623, `i18n/strings.ts` 610,
  `exp/Cards.tsx` 571, `store.ts` 546, `i18n/exp.ts` 529, `exp/LivePanel.tsx` 416, `live/client.ts` 315.

## Technology (versions as installed)

* Engine: Python, standard library only (`heapq`, `dataclasses`, `enum`).
* Backend: FastAPI, Uvicorn, Pydantic 2. Production image: Python 3.13-slim with FastAPI 0.167.0,
  Uvicorn 0.56.0, Pydantic 2.14.4 (from the Railway build log). Development machine: Python 3.14.0.
* Frontend: React 19.3, TypeScript 7.0, Vite 8.4, Tailwind CSS 4.3, zustand 5.1, three.js 0.187,
  @react-three/fiber 9.8, @react-three/drei 10.7, motion 15, recharts 3.11, qrcode 1.5, Vitest 5.1.
* Hosting: Railway (Docker build from `web/Dockerfile`, 1 replica, region europe-west4), HTTPS with a
  Let's Encrypt certificate for `*.up.railway.app`.

## Engine model (from the code)

* City = grid W×H of crossroads, (0,0) top-left, x → East, y → South. Every pair of neighbours has two
  one-way streets. Defaults: travel time 1 min, street capacity 100, flow 2 vehicles/min, queue
  capacity 50 (`city.py:11-14`).
* Each crossroad has 4 traffic lights (N, E, S, W) with a queue for vehicles arriving from that side.
* Light: Green 3 → Yellow 1 → Red 5 minutes (`traffic_light.py:22-24`). Green releases `flow`,
  Yellow `flow // 2`, Red 0. N/S start green; E/W start red at minute 1 → they turn green at minute 5.
  Cycle 9 minutes with one all-red minute (minutes 9, 18, …).
* Priority vehicles join the front of the queue and may pass without a slot (even on red) if the next
  street has room.
* A new vehicle waits at the light opposite to its first move. Routes: Dijkstra with a binary heap
  (`heapq`), weight = street travel time, closed streets skipped; routes of all vehicles are replanned
  whenever a road changes.
* One tick (`city.py:205-224`): count driving/waiting → lights → streets advance (arrive / join next
  queue / wait if the queue is full) → crossroads release vehicles.
* Engine audit: `web/docs/ENGINE-AUDIT.md` (A1–A8; documented, not fixed).

## Tests (all run on 11 December 2026)

* Original engine: `python -m unittest discover -s tests` in `TrafficSim/` → **59 tests OK**.
* Original files unchanged: 25 files compared by SHA-256 before and after the web work → 25/25 identical.
* Backend: `pytest` in `web/backend` → **48 passed** (41 test functions, some parametrised).
* Frontend: `tsc -b` clean; `vitest run` → **11 passed**; production build succeeds (Vite).
* Production multi-client test (`assets/verification/`): **16/16 checks passed**.

## Measured data

### Production (public URL, from the development machine)

* 8 clients joining at once: median 701 ms, max 749 ms (TLS + WebSocket + first full state).
* Action acknowledged 91 ms; the new vehicle visible on the 7 other clients: median 100 ms, max 103 ms.
* Host "step" acknowledged 82 ms. Reconnect after a drop: 439 ms, state version newer than before.
* State broadcasts: 5 in 5 s at 1×, about 53 KB each; welcome message about 48 KB.
* Foreign Origin refused (HTTP 403); wrong host key → guest; guest reset → `not_host`; invalid
  position → refused; second add within 1.5 s → `slow_down`; duplicate action id → same answer, applied once.

### Engine experiments (`assets/data/experiments.py`, results in `assets/data/results.json`; seeds 1–5)

E1 — 5×5 city, N random trips added at minute 0, run until all arrive (means over 5 seeds):

| vehicles | minutes to clear | avg trip | avg driving | avg waiting | waiting share |
|---|---|---|---|---|---|
| 10 | 11.4 | 6.82 | 3.06 | 3.76 | 54.6 % |
| 20 | 15.2 | 7.26 | 3.16 | 4.10 | 56.7 % |
| 40 | 17.8 | 7.38 | 3.12 | 4.25 | 57.7 % |
| 80 | 21.8 | 7.99 | 3.20 | 4.79 | 59.9 % |
| 160 | 29.8 | 10.43 | 3.31 | 7.12 | 68.2 % |

E2 — 5×5, 80 vehicles, 10 % priority (5 seeds; 42 priority, 358 regular): average wait priority
**1.00 min** vs regular **4.84 min** (medians 1 vs 5).

E3 — 5×5, 60 trips (none starting/ending at (2,2)); closing the 4 roads around (2,2): average trip
7.66 → 8.17 min, driving 3.22 → 3.28, waiting 4.44 → 4.88, minutes to clear 18.6 → 19.2.

E4 — Dijkstra corner to corner, median of 200 runs: 5×5 (25 nodes, 80 streets) 0.105 ms;
10×10 0.470 ms; 20×20 2.193 ms; 40×40 (1 600 nodes, 6 240 streets) 10.361 ms.

E5 — `City.tick()` median time, 7×5 city: 25 vehicles 0.228 ms; 100 → 0.308 ms; 200 → 0.408 ms;
400 → 0.748 ms. Live room (7×5 showcase, 100–120 active): median 0.60 ms, p95 1.06 ms.

Charts: `assets/data/chart-e1-load.png`, `chart-e3-roadworks.png`, `chart-e4-dijkstra.png`.
Timings depend on the machine (Windows 11, Python 3.14.0).

## Figures

`assets/diagrams/`: fig1 UML class diagram (engine), fig2 architecture, fig3 light state machine,
fig4 one tick, fig5 live sequence (SVG + PNG at 2×).
`assets/screenshots/`: `prod-live-desktop-ar.jpg`, `prod-live-drawer-ar.jpg`, `prod-live-phone-ar.jpg`
(production, Arabic), plus `web/docs/screenshots/v2/01-…11-….jpg` (local build: intro, city, heat,
graph, ambulance, road closure, Dijkstra trace, results, night, Lite 2D, Arabic RTL).

## Related documents

`web/README.md`, `web/docs/REALTIME.md`, `web/docs/DEPLOYMENT.md`, `web/docs/ENGINE-AUDIT.md`,
`web/docs/EXPERIENCE.md`, `web/docs/DESIGN.md`, `TrafficSim/README.md`, `TrafficSim/docs/concepts.md`.
