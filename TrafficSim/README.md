# Manhattan Traffic Simulation — Console (Python, العربية / English)

## 1) Purpose

Simulate vehicles moving through a **Manhattan-style grid city** made of crossroads and streets.

- Every crossroad has **four traffic lights** (North, East, South, West) that **alternate per axis**.
- Streets have a **travel time** and a **capacity**.
- Roads can be closed for **roadworks**.
- **Priority vehicles** (ambulances) may pass red lights.
- Every vehicle follows the **shortest route**, found with **Dijkstra's algorithm**.

The program can be used in **Arabic or English**. Beginners use **numbered menus**. Experienced
users can type commands in an **advanced command mode**.

## 2) Learning goals

- Object-oriented modelling: `Vehicle`, `TrafficLight`, `Street`, `Crossroad`, `City`.
- Lists, dictionaries and queues in practice.
- Discrete-time simulation (one tick = one minute) and a simple state machine (the traffic light).
- Graph algorithms: **Dijkstra** on a grid graph with weighted edges.
- A user-friendly console interface with input validation and translations.

## 3) Requirements and how to run

- Python **3.10 or newer**. Only the standard library is used, so there is nothing to install.

```bash
cd TrafficSim
python main.py          # choose a language, then use the menus (3 x 3 city)
python main.py 5 4      # the same with 5 crossroads wide, 4 high (max 20 x 20)
python main.py --lang ar        # start directly in Arabic   (--lang en = English)
```

On macOS/Linux you may need `python3` instead of `python`.

**Arabic in the Windows console.** Windows consoles cannot write Arabic right-to-left by
themselves: they show the letters backwards and unjoined. So when the program runs in a Windows
console it joins the letters and puts every Arabic line in reading order itself, right-aligned
(see `arabic_display.py`). Numbers, coordinates and English names stay left-to-right. Output
that goes to a file or a pipe is not changed. Two options control this:

```bash
python main.py --fix-arabic     # also turn Arabic on other systems (e.g. a Linux terminal without RTL support)
python main.py --plain-arabic   # print Arabic unchanged (for a terminal that already shows it correctly)
```

Arabic text you type yourself (for example a vehicle name) is echoed by the terminal, so it
still appears in typing order while you type it.

Run the prepared command scripts in the advanced command mode. Lines starting with `#` are
ignored.

```bash
python main.py --lang en --commands < data/test-cases.txt        # every rule, with expected results
python main.py --lang en --commands < data/demo-directions.txt   # four directions, two light axes
python main.py --lang ar --commands < data/test-cases.txt        # the same script, Arabic output
```

Run the automated tests:

```bash
python -m unittest -v
```

## 4) Using the program

### Startup: choose a language

```text
Choose a language / اختر اللغة:
  1. العربية
  2. English
Choose a number / اختر رقمًا:
```

After you choose, every menu, question, help text, report and error message appears in that
language. Main menu option **9** changes the language at any time. Vehicle statuses are stored
as text keys, so even vehicles added earlier are shown in the new language.

### The main menu

```text
Minute 0 | city 3 x 3 | vehicles: 0 on the way, 0 arrived

MAIN MENU
   1. Run a ready-made demo
   2. Start or configure a simulation (new city, streets, lights)
   3. Add a vehicle (choose start and destination)
   4. Close or reopen a road
   5. Advance time (make the traffic move)
   6. View the city and vehicle status
   7. View routes and travel statistics
   8. Help
   9. Change language / تغيير اللغة
  10. Advanced command mode (type commands)
   0. Exit
```

| Choice | What happens |
| ------ | ------------ |
| 1 | Three step-by-step demos (four directions, ambulance + roadworks, rush hour). Each uses its own city, and you press Enter between steps. |
| 2 | Start a new city of any size, change a road's travel time and capacity, or change one light's flow and queue capacity. |
| 3 | Add a vehicle: name → start → destination → priority? The program then shows the planned route, the driving time and the light where the vehicle will wait, and asks you to confirm. |
| 4 | Shows the roads that are closed now. Pick a crossroad, then one of its roads, and confirm: an open road is closed, a closed road is reopened. |
| 5 | Advance 1 minute, several minutes, or run until every vehicle has arrived (the statistics follow). |
| 6 | Light phases, a map of the city, queues per light, busy or closed streets, and every vehicle. |
| 7 | Route and travel time of every vehicle (with totals), or the shortest route between two crossroads. |
| 8 | Explains the rules and how to use the menus. |
| 9 | Choose Arabic or English again. |
| 10 | The command mode below. Type `menu` to come back. |

Rules for every question:

- A wrong answer is asked again, with a translated message that says what to type, for
  example "Please type a number from 0 to 2." / "من فضلك اكتب رقمًا من 0 إلى 2."
- **An empty answer cancels** the current action ("Cancelled. Nothing was changed.").
- Numbers may be typed with Arabic digits (`٠ ١ ٢ ...`). Yes/no questions accept `1`/`2`,
  `y`/`n` or `نعم`/`لا`.

### Example: adding a vehicle with the menus

```text
Choose a number: 3

ADD A VEHICLE
(Leave an answer empty and press Enter to cancel.)
Crossroads are written (x,y): x = column counted from the left, y = row counted from the top.
  (0,0)  (1,0)  (2,0)
  (0,1)  (1,1)  (2,1)
  (0,2)  (1,2)  (2,2)

Step 1 - Vehicle name (for example Car1): Car1
Step 2 - Start crossroad:
  Column x (0-2): 0
  Row y (0-2): 9
Please type a number from 0 to 2.
  Row y (0-2): 0
Step 3 - Destination crossroad:
  Column x (0-2): 2
  Row y (0-2): 2
Step 4 - Is it a priority vehicle (ambulance, fire truck)? Priority vehicles may pass red lights.
  1. Yes
  2. No
Choose a number: 2

Summary:
  Name:   Car1 (regular)
  Trip:   (0,0) -> (2,2)
  Planned route: (0,0) -> (0,1) -> (0,2) -> (1,2) -> (2,2)
  Driving time without waiting: 4 min
  It will first wait at: the North light of (0,0)
Add this vehicle?
  1. Yes
  2. No
Choose a number: 1
```

The same flow in Arabic starts with `الخطوة 1 - اسم المركبة (مثل Car1):` and ends with
`هل تريد إضافة هذه المركبة؟`.

### Advanced command mode

Choose **10** in the main menu, or start with `python main.py --commands`. The command words
stay in English, so the same scripts work in both languages. The output follows the chosen
language.

| Command | What it does |
| ------- | ------------ |
| `add-vehicle <name> <sx> <sy> <dx> <dy> [priority]` | Add a vehicle at `(sx,sy)` going to `(dx,dy)` |
| `tick [n]` | Advance the simulation `n` minutes (default 1) |
| `run [max_minutes]` | Tick until every vehicle has arrived (default limit 100), then print statistics |
| `status` | Light phases, map, queues per side, busy/closed streets, every vehicle |
| `roadworks <x1> <y1> <x2> <y2> on\|off` | Close (`on`) or reopen (`off`) a road; routes are recomputed |
| `set-street <x1> <y1> <x2> <y2> <minutes> [capacity]` | Change a road's travel time and capacity |
| `set-light <x> <y> <side> <flow> [queue_capacity]` | Change one light (`side` = north/east/south/west, n/e/s/w, or شمال/شرق/جنوب/غرب) |
| `path <x1> <y1> <x2> <y2>` | Show the shortest route and its travel time |
| `stats` | Route and travel time of every vehicle, plus totals |
| `help` | Show all commands |
| `menu` | Go to the numbered menus |
| `exit` | Quit the program |

## 5) Simulation rules

### The grid

- `(0,0)` is the top-left crossroad; `x` grows to the East, `y` grows to the South.
- Every crossroad has four **sides**: North, East, South, West.
  - Each side has its own **traffic light with its own queue**. The light on a side holds the
    vehicles that **arrive from that side** (a vehicle driving East arrives at the **West** light).
  - Each side that has a neighbour has an **outgoing one-way street** to that neighbour.
    So two neighbouring crossroads are joined by two one-way streets.

### Traffic lights

- Each light cycles **Green 3 min → Yellow 1 min → Red 5 min → Green …**
- Lights **alternate per axis**: North + South always show the same colour, East + West too,
  and the two axes never drive at the same time. All crossroads use the same timing:

  ```text
  minute:       1  2  3  4  5  6  7  8  9 | 10 ...   (repeats every 9 minutes)
  North/South:  G  G  G  Y  R  R  R  R  R |  G
  East/West:    R  R  R  R  G  G  G  Y  R |  R
  ```

  Minute 9 is red for both axes (a safety "all red" minute), because Red lasts 5 minutes while
  the other axis only needs 4 (Green 3 + Yellow 1).
- Flow per light per minute: **Green** = `flow` (default 2), **Yellow** = `flow // 2`
  (half, rounded down), **Red** = 0 regular vehicles.

### One tick (one minute)

1. Update the traffic lights.
2. Advance vehicles already travelling on streets. A vehicle that reaches the end of its
   street joins the light on the side it arrived from (or arrives, if this is its destination).
3. Every light lets vehicles leave from the **front** of its queue onto their next street.

### Queues, priority and capacity

- A queue is first in, first out. **Priority vehicles jump to the front** of the queue.
- A regular vehicle needs a free slot from its light. A priority vehicle may also leave
  **without** a slot, so it **passes red lights**.
- Each street holds at most `capacity` vehicles (default 100); each light queue holds at most
  `queue_capacity` vehicles (default 50). Priority vehicles obey these limits too.
  - If the front vehicle's next street is full, it waits, and so does the queue behind it.
  - If the next light's queue is full, the vehicle waits at the end of its street, and the
    vehicles behind it on that street wait too (no overtaking).

### Roadworks and routing

- A road between two neighbours can be closed and reopened (both one-way streets).
  Vehicles already driving on it finish; no new vehicles enter.
- Every vehicle's route is computed with **Dijkstra** when it is added, using **street travel
  time** as the weight (waiting at lights is ignored).
- When roads change (roadworks, street settings) **every route is recomputed**: a vehicle at
  a light plans from that crossroad, a vehicle on a street plans from the end of that street.
- If no open route exists, the vehicle waits at its crossroad until a road reopens.

### Statistics

- Each vehicle records every crossroad it visited and its **travel time** from the moment it was
  added until it arrived, split into **driving** and **waiting** minutes.
- "Run until every vehicle has arrived" (menu 5) / `run`, and the statistics (menu 7) / `stats`,
  print each vehicle's route and time, plus the totals.

### Where a new vehicle waits

A new vehicle is placed at its start crossroad, in the queue of the light **opposite to its
first move**, as if it had just driven straight in. For example, a vehicle that will drive East
first waits at the West light, so it uses the East/West lights. The menu shows this light in
the summary before you confirm.

## 6) Example session (command mode)

```text
> add-vehicle Car1 0 0 2 2
Added regular vehicle Car1: (0,0) -> (2,2)
  Planned route: (0,0) -> (0,1) -> (0,2) -> (1,2) -> (2,2)
  Now waiting at (0,0) North light
> add-vehicle Ambulance 2 0 0 2 priority
Added priority vehicle Ambulance: (2,0) -> (0,2)
  Planned route: (2,0) -> (1,0) -> (0,0) -> (0,1) -> (0,2)
  Now waiting at (2,0) East light
> tick
Minute 1: Ambulance (priority) passed the red light at (2,0) East light
Now at minute 1.
> roadworks 0 1 0 2 on
Roadworks started: (0,1) <-> (0,2) is closed in both directions.
  Car1 has a new route: (0,1) -> (1,1) -> (1,2) -> (2,2)
  Ambulance has a new route: (1,0) -> (1,1) -> (1,2) -> (0,2)
> run
Minute 2: Ambulance (priority) passed the red light at (1,0) East light
Minute 5: Ambulance arrived at (0,2) after 5 min
Minute 11: Car1 arrived at (2,2) after 11 min
All vehicles have arrived. Now at minute 11.

Vehicle statistics at minute 11:
  Car1 (regular, arrived) - 11 min (4 driving, 7 waiting)
    route: (0,0) -> (0,1) -> (1,1) -> (1,2) -> (2,2)
  Ambulance (priority, arrived) - 5 min (4 driving, 1 waiting)
    route: (2,0) -> (1,0) -> (1,1) -> (1,2) -> (0,2)
Total: 2 vehicle(s), 2 arrived.
Average travel time of arrived vehicles: 8.0 min
```

Car1 drives South first, so it waits at the North light (North/South is green in minute 1).
The ambulance drives West, so it waits at the East light; East/West is red, but it may pass.
The same scenario is menu demo **1 → 2**.

More examples with real output are in [`data/examples.txt`](data/examples.txt).

## 7) Project files

```text
TrafficSim/
├── main.py            # start: reads --lang / --commands / size, asks the language, opens the menus
├── menu.py            # numbered menus, step-by-step questions, input checks, ready-made demos
├── commands.py        # advanced command mode (add-vehicle, tick, run, status, ...)
├── reports.py         # prints status, map, statistics and routes (used by both modes)
├── texts.py           # every user-visible text in English and Arabic, and t(key, ...)
├── arabic_display.py  # joins Arabic letters and writes them right-to-left in Windows consoles
├── city.py            # builds the grid, vehicle register, routes, one tick (the 3 steps)
├── crossroad.py       # one crossroad: 4 lights + outgoing streets; releases vehicles
├── traffic_light.py   # LightState enum + TrafficLight (colour cycle, flow, waiting queue)
├── street.py          # one-way street: travel time, capacity, roadworks, vehicles on it
├── side.py            # Side enum (North/East/South/West) and small direction helpers
├── vehicle.py         # Vehicle dataclass: name, start, destination, priority, route, time
├── shortest_path.py   # Dijkstra's algorithm
├── tests/
│   └── test_traffic_sim.py     # unittest tests (simulation, translations, menus)
├── data/
│   ├── examples.txt            # example commands with real output
│   ├── test-cases.txt          # command script covering every rule
│   └── demo-directions.txt     # command script: four directions, two light axes
└── docs/
    ├── concepts.md                 # the ideas behind the simulation
    └── astar-pathfinding-bonus.md  # optional bonus: A* search
```

How the pieces work together:

- `City` owns all `Crossroad`s (dictionary keyed by `(x, y)`), all `Street`s
  (keyed by `(start, end)`) and the vehicle register (`vehicles`, keyed by name).
- Each `Crossroad` has a dictionary `lights` (`Side` → `TrafficLight`) and a dictionary
  `streets_out` (`Side` → `Street`), like the original C# `CrossRoad`.
- `City.tick()` runs the three steps; `Crossroad.release_vehicles()` applies the light,
  priority and capacity rules; `find_shortest_path()` plans routes.
- The simulation classes never print anything. Their messages come from `texts.t()`.
  `reports.py` prints, and `menu.py` and `commands.py` only handle the user's input.
- Adding a language means adding one more entry next to `"en"` and `"ar"` in `texts.py`.
  A test checks that every text exists in every language.

## 8) Acceptance checks (all covered by the automated tests)

- Every crossroad has four separate lights; North/South and East/West alternate.
- With `flow = 2`, 3 minutes Green + 1 minute Yellow releases **7** vehicles; Red releases none.
- A North/South vehicle drives at minute 1 while an East/West vehicle waits until minute 5.
- A priority vehicle passes a red light, but still waits when the next street is full.
- Closing a road reroutes vehicles if another route exists; otherwise they wait.
- On a 2 × 2 grid (all streets 1 min) the shortest path from (0,0) to (1,1) uses **2 streets**.
- A slow street (10 min) is avoided when a faster detour (3 min) exists.
- Menus: a vehicle is only added after confirmation, wrong answers are asked again, an empty
  answer cancels, and the language can be changed. All texts exist in Arabic and English.

## 9) Decisions where the original sources differ

The original C# project (`origin/implementation` branch), the course brief (now in the root
`README.md`) and `docs/concepts.md` were used as the source of truth. Where they disagree:

- **Yellow flow:** the C# code used `max(1, flow / 2)`, the brief says "half flow (round down)".
  This version rounds down (`flow // 2`).
- **Start colours:** the C# code started every light Green; the brief says lights "alternate
  per axis". This version uses the axis rule (North/South start Green, East/West start Red).
- **Light timing:** C# timing (Green 3, Yellow 1, Red 5) is kept; together with the axis rule
  this gives one all-red minute per 9-minute cycle. Green 3 + Yellow 1 = 7 vehicles (flow 2).
- **Travel time:** the C# street counted only driving minutes; the comments said "every tick".
  This version shows the total and the split (driving / waiting).
- **Turns:** the brief mentions "move to the opposite street" and "random turns"; the final
  part replaces this with Dijkstra routes, so vehicles turn wherever their route says.
- **Roadworks** close both one-way streets of a road (the command names a road by its two ends).
- Not implemented (optional in the brief): reading the city from a config file. Use a command
  script with `python main.py --commands < file.txt` instead.
