# The city experience (v2)

This page explains the second version of the TrafficSim web app. The engine now runs inside a living
3D city: the city is the interface. It covers four things:

- the research behind the direction;
- what was built and how it stays truthful to the engine;
- how it was tested;
- an honest review from five points of view.

Screenshots of the finished experience are in [`screenshots/v2/`](screenshots/v2/). Screenshots taken
during the research are in [`design-research/v2/`](design-research/v2/).

![City](screenshots/v2/02-city.jpg)

## 1. Research

Framer was the primary source, as requested, and the other sources cover 3D web work, traffic games
and mapping tools. Every page in the table was opened in a real browser during this project, and the
screenshot is the one taken then. These pages are conceptual references only: no asset, model,
texture, code or copy was taken from any of them.

| # | Reference | URL | Screenshot | What it influenced |
| --- | --- | --- | --- | --- |
| 1 | **Framer — Yardline template** (listing and live preview) | https://www.framer.com/marketplace/templates/yardline/ · https://yardline.framer.website/ | `yardline-live-overview.jpg`, `yardline-live-focus.jpg`, `yardline-live-select.jpg` | The listing describes a portfolio "you explore like a strategy game" in a small 3D district. This set the main idea: the scene is the navigation. Clicking an object moves the camera and opens a card next to it. |
| 2 | **Framer — 3D Building template** | https://www.framer.com/marketplace/templates/3d-building/ | `framer-3d-building.jpg` | A big headline set over a 3D architectural render. This led to the intro: a short line of copy over the live city, not over a picture. |
| 3 | **Framer Gallery — Architecture** | https://www.framer.com/community/gallery/categories/architecture/ | `framer-gallery-architecture.jpg` | Calm, material-led architecture sites. This led to the "architectural model" look: matte white volumes, soft shadows, and very little colour. |
| 4 | **Framer Gallery — Software** | https://www.framer.com/community/gallery/categories/software/ | `framer-gallery-software.jpg` | Small floating controls over a full-bleed product. This led to the floating top bar, tool rail and timeline in place of a dashboard frame. |
| 5 | **Framer — Caliper template** (carried over from v1) | https://www.framer.com/marketplace/templates/caliper/ | `../design-research/caliper-live-hero.jpg` | The same tokens as v1: Instrument Sans/Serif, IBM Plex Mono, ink #0B1020, blue #2442FF, orange accent #FF6A1A. The two versions read as one product. |
| 6 | **Awwwards — 3D websites collection** | https://www.awwwards.com/websites/3d/ | `awwwards-3d-collection.jpg` | A survey of how award-winning sites use 3D. Most use it as a backdrop, and few let you act on the scene. That pushed this app to make every object clickable. |
| 7 | **Awwwards — Hubtown (site page)** | https://www.awwwards.com/sites/hubtown | `awwwards-hubtown-sotd.jpg` | A glowing object on a dark field with a small side index. It showed what to avoid: heavy glow and neon would hide the traffic signals, so the night theme is muted. |
| 8 | **Awwwards — search "isometric city"** | https://www.awwwards.com/inspiration_search/?text=isometric%20city | `awwwards-search-isometric-city.jpg` | Isometric city work is mostly illustration. This confirmed an isometric camera preset, but with real data on the streets. |
| 9 | **three.js — instancing performance example** | https://threejs.org/examples/#webgl_instancing_performance | `threejs-instancing-performance.jpg` | Instanced meshes in place of separate meshes. Buildings, trees, lights, stop bars and cars are each one `InstancedMesh`. |
| 10 | **deck.gl — Trips layer example** | https://deck.gl/examples/trips-layer | `deckgl-trips-layer.jpg` | Vehicle trips drawn as routes over a city. This led to the Routes layer, which draws each vehicle's real planned path and shows a rerouted path dashed. |
| 11 | **Mini Motorways** (official page) | https://dinopoloclub.com/games/mini-motorways/ | `mini-motorways.jpg` | A minimal road network that stays readable at a glance. This kept the palette flat and the roads the strongest shapes on screen. |
| 12 | **Cities: Skylines II** (official page) | https://www.paradoxinteractive.com/games/cities-skylines-ii/about | `cities-skylines-ii.jpg` | City builders use information views that recolour the city by one metric. This led to the Heat layer. Here every colour has a legend tied to a real engine count. |
| 13 | **Cesium — Digital twins** | https://cesium.com/use-cases/digital-twins/ | `cesium-digital-twins.jpg` | A digital twin is a 3D view driven by live data. This is the honesty rule of the app: the city only shows the engine's state. |
| 14 | **Townscaper** (official page) | https://www.townscapergame.com/ | `townscaper.jpg` | A procedural town that feels hand-made. Building heights, parks and trees are generated from a seeded hash of each block, so the same city always looks the same. |
| 15 | **three.js — CSM shadows example** | https://threejs.org/examples/#webgl_shadowmap_csm | — (opened, not captured) | Large shadowed scenes. I chose one directional shadow map that is fitted to the city, which is cheaper. |

Two more Awwwards site pages were opened but not captured, so they are not described here:
https://www.awwwards.com/sites/lantern-valley and https://www.awwwards.com/sites/lexis-world.

Two sources could not be reached from the research browser, so they were not used: bruno-simon.com
and the React Three Fiber documentation site (r3f.docs.pmnd.rs). The R3F and drei APIs were checked
through the Context7 documentation service.

### Direction: an architectural model city

Most of the references fall into two groups. Some are beautiful 3D scenes you cannot use, and some
are useful data views with no sense of place. The direction joins the two: a white architectural
model of the city, lit like a studio maquette. The only strong colours are the ones the engine
produces:

- green, yellow and red for the lights;
- blue for vehicles;
- orange for priority vehicles and roadworks.

Everything else is decoration that never touches the simulation, and the docs say so.

## 2. What was built

| Area | What it does | Where the data comes from |
| --- | --- | --- |
| **Intro** | <ul><li>"Watch the city *think*." over a live demo city that slowly orbits.</li><li>Explore, Watch the presentation, or Skip (<kbd>Esc</kbd>).</li><li>No video.</li></ul> | A separate demo session (7 × 5 showcase), ticking for real. The line under the buttons shows its live minute and vehicle count. |
| **3D city** | <ul><li>Roads, crossroads, signal poles, stop bars, queues, cars and labels.</li><li>Decorative buildings, parks and trees, built with instancing.</li></ul> | Roads, lights, queues and vehicles come from the snapshot. The buildings come from a seeded hash and are never sent to the engine. |
| **Camera** | <ul><li>Perspective, isometric and top views; fit; zoom.</li><li>Focus on any object; follow a vehicle; cinematic orbit.</li></ul> | — |
| **Add a vehicle** | Start → destination → route preview (path, minutes, entry light) → regular or priority → confirm. | `route-preview` and `vehicles` endpoints, the engine's own routing. |
| **Close a road** | <ul><li>Click a road with the barrier tool. Barriers appear, and a story card reports the change.</li><li>The camera frames the road, and rerouted vehicles get a dashed path.</li></ul> | `roadworks`. The rerouted set compares each vehicle's `plannedPath` before and after. |
| **Inspect** | Crossroad (four lights, phase, queues, flow and capacity edits), road (both directions, load, travel time), vehicle (status, times, timeline). | Snapshot. |
| **Layers** | City · Heat · Routes · Graph · Dijkstra. | <ul><li>Heat counts vehicles per street lane, and queue columns show the waiting count.</li><li>Graph labels show `travel time · load/capacity`.</li><li>Dijkstra replays the recorded run.</li></ul> |
| **Dijkstra** | Step through or play every settle, relax and skip, with a frontier and settled count. | `path` returns `trace`. The backend wraps the engine's `heapq` calls during the original `shortest_path` and records them; it never re-implements the search. |
| **Scenarios** | Rush hour, Emergency, Road closure, Shortest path and Sandbox, plus the three original console demos. Each card has an animated SVG preview. | Every scenario runs in its own city through the engine; your city is untouched. |
| **Timeline** | <ul><li>Play, pause, step, five speeds, run to completion, restart.</li><li>Event markers on a scrubber; replay of recorded snapshots.</li></ul> | Scrubbing shows snapshots this browser recorded, marked **Replay**. The engine cannot go back in time, and the UI never suggests it can. Pressing **Live** returns to the present. |
| **Presentation** | Eight steps: living city → lights → add vehicles → ambulance → road closes → rerouting → shortest path → results. <kbd>←</kbd>/<kbd>→</kbd>, <kbd>Space</kbd>, <kbd>Esc</kbd>. | Each step calls the engine on the demo city once. The ambulance steps run at 0.5×, so it is still driving when its next road closes. The results come from the engine's own statistics. |
| **Command menu** | <kbd>Ctrl</kbd>/<kbd>⌘</kbd>+<kbd>K</kbd>: layers, tools, views, sheets, actions, and jump to any vehicle or crossroad. | — |
| **Settings** | <ul><li>Day or night theme; 3D or Lite 2D renderer; quality level.</li><li>Sound (off by default); language; new city, showcase, add 8 vehicles.</li></ul> | Saved in `localStorage`. |
| **Languages** | English and Arabic with RTL. The city keeps (0,0) at the north-west corner in both. | All new strings are in `src/i18n/exp.ts`; a test checks that both languages have the same keys and placeholders. |
| **Accessibility** | <ul><li>Full keyboard control; visible focus.</li><li>`prefers-reduced-motion` turns off the camera orbit and fly-tos.</li><li>Every vehicle and crossroad can also be reached from the command menu, without a mouse.</li></ul> | — |
| **Fallbacks** | Without WebGL, or if the 3D scene throws, the app switches to the 2D map automatically. | — |

The previous app is still available unchanged at `/?classic`.

## 3. Screenshots

| File | Shows |
| --- | --- |
| `01-intro.jpg` | Intro over the live demo city |
| `02-city.jpg` | Perspective view of the user city |
| `03-heat-layer.jpg` | Heat layer and its legend |
| `04-graph-layer.jpg` | Engineering graph with weights, load/capacity and light dots |
| `05-presentation-ambulance.jpg` | Presentation step 4: the ambulance is followed and inspected |
| `06-road-closure.jpg` | Presentation step 5: barriers on the closed road, road inspector |
| `07-dijkstra-trace.jpg` | Recorded Dijkstra exploration with settle order and route |
| `08-presentation-results.jpg` | Results step, from engine statistics |
| `09-night-theme.jpg` | Night theme |
| `10-lite-2d.jpg` | Lite 2D renderer |
| `11-arabic-rtl.jpg` | Arabic interface (RTL) with the shortest-path card |

## 4. Testing

| Check | Result |
| --- | --- |
| Original engine tests, `python -m unittest discover -s tests -t .` in `TrafficSim/`, before and after | 59 / 59 passed both times |
| Original files, SHA-256 of every file outside `web/` and `.git/`, before and after | Identical |
| Backend `pytest` (`web/backend`) | 35 passed |
| Frontend `vitest` (geometry, decoration never on roads, vehicle placement, i18n parity) | 11 passed |
| `tsc -b` and `vite build` | Clean (only the size notice for the lazily loaded three.js chunk) |

**Manual checks in Chrome:**

- first load and the intro;
- every camera view;
- the add-vehicle flow, road closure and rerouting;
- every layer and the Dijkstra player;
- every scenario, and all eight presentation steps;
- Arabic RTL; night theme; Lite 2D;
- a 20 × 20 city with 240 vehicles;
- a 390 px phone width (no v2 phone screenshot was saved).

**Fixes made during QA:**

- A blank page when a card's exit animation read cleared state.
- A stale route preview after adding a vehicle.
- Overlapping graph labels.
- A scenario note that showed the wrong city size.
- Hover tips that stayed on screen after the camera moved.
- A night theme that was too dark.
- Too many event cards at once.
- In the presentation, the ambulance arrived before its road closed (now that part runs at 0.5×).
- Rerouting marks from the demo city carried over into the user city.

### Performance

- The instancing keeps a 20 × 20 city with 240 vehicles at 29 draw calls (about 1.6 M triangles).
- Measured CPU cost in that city was about 10 ms per frame in the scene update, plus about 5 ms of
  rendering with a forced GPU finish.
- The automated test browser throttles `requestAnimationFrame` to about 1–2 fps on every page,
  including the plain 2D `/?classic` page. Because of that, **no real FPS number is reported here**.
  The settings sheet shows a live FPS reading on the viewer's own machine.
- Lite 2D and the quality setting (shadows and pixel ratio) are the escape hatches for weak GPUs.

## 5. Honest review

**First-time visitor.** The intro works: within a few seconds it is clear that something real is
moving. "Explore" lands in your own small city, which is paused and quieter than the demo. A short
"press play" hint could help there. The command menu is easy to miss without the ⌘K hint.

**Professor.** Every number can be traced to the engine:

- heat colours come from street counts;
- graph labels come from street weights and capacities;
- the Dijkstra panel replays the actual heap operations.

The replay is clearly labelled as recorded snapshots. The original console demos are still
available next to the new scenarios.

**UI/UX designer.** It is one visual system with v1. The controls are minimal and float over the
city, and the panels are solid rather than glass. Two weak points remain:

- Graph labels get small on dense grids.
- The context panel can cover part of the city on mid-size laptops.

**Engineer.**

- Two separate stores: simulation data in `useApp`, experience state in `useExp`.
- One set of click handlers shared by the 3D city, the graph and the 2D map.
- three.js is loaded lazily, and the scene has an error boundary that falls back to 2D.
- The backend only adds wrappers (showcase, spawn, traced path) around the original engine.
- What is missing: end-to-end browser tests, and an FPS measurement on real hardware.

**Recruiter.** It shows a full-stack range in one project:

- a Python engine, kept untouched;
- an API with tests;
- a 3D, bilingual, accessible frontend;
- a guided presentation that runs the real engine.

The presentation mode makes it easy to demo in two minutes.
