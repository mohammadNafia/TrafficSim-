# Manhattan Traffic Simulation (TrafficSim)

A console program, written in Python, that simulates traffic in a grid city like Manhattan.
Vehicles drive between crossroads that have traffic lights, streets have a travel time and a
capacity, roads can be closed for roadworks, ambulances may pass red lights, and every vehicle
follows the shortest route found with **Dijkstra's algorithm**.

The program speaks **Arabic and English**. Beginners use numbered menus. An advanced command
mode is available for experienced users and for running command scripts.

## Quick start

You need Python 3.10 or newer. Nothing else needs to be installed; only the standard library
is used.

```bash
cd TrafficSim
python main.py
```

1. Choose a language: `1` = العربية, `2` = English.
2. Pick a number from the main menu. To start, try **1. Run a ready-made demo**.

On macOS/Linux the command may be `python3`. More details are in [QUICK_START.md](QUICK_START.md)
and in the project README, [TrafficSim/README.md](TrafficSim/README.md).

## Repository layout

```text
its_project_1/
├── README.md          # this file: the project and its requirements
├── QUICK_START.md     # run it and try it in a few minutes
├── LICENSE
└── TrafficSim/
    ├── main.py            # start: language choice, then the menus (or the command mode)
    ├── menu.py            # numbered menus for beginners and the ready-made demos
    ├── commands.py        # advanced command mode (add-vehicle, tick, roadworks, ...)
    ├── reports.py         # status, statistics and route output (shared by both modes)
    ├── texts.py           # every text the user sees, in English and Arabic
    ├── city.py            # the grid, vehicle register, routes, one tick (3 steps)
    ├── crossroad.py       # 4 lights + outgoing streets; releases vehicles
    ├── traffic_light.py   # light colours, timing, flow, queue
    ├── street.py          # one-way street: travel time, capacity, roadworks
    ├── side.py            # North/East/South/West helpers
    ├── vehicle.py         # vehicle data, route history, travel time
    ├── shortest_path.py   # Dijkstra's algorithm
    ├── tests/             # unittest tests
    ├── data/              # examples and command scripts
    └── docs/              # concepts and the optional A* bonus
```

## Testing

```bash
cd TrafficSim
python -m unittest -v                                         # automated tests
python main.py --lang en --commands < data/test-cases.txt     # script covering every rule
python main.py --lang en --commands < data/demo-directions.txt
```

## Project requirements (course brief)

### Goal

Simulate traffic on a **Manhattan-like grid**:

- vehicles move between crossings;
- traffic lights alternate per axis;
- streets have capacities and flows;
- priority vehicles can pass on red;
- roadworks can close a road;
- at the end, each vehicle's route and time are printed, together with totals.

The **final part** adds **shortest-path** routing that uses street travel times only. Reading
the city from a config file is optional.

### Core model

- **Vehicle**: name, destination, priority, route history and travel time.
- **Traffic light**: Red/Yellow/Green states, flow per minute, time per state, capacity, and a
  queue that serves priority vehicles first.
- **Street**: travel time, capacity, and the vehicles on it with their remaining time.
- **Crossroad**: four traffic lights and four streets. Each minute it advances the lights and
  lets vehicles move on, following the flow rules and serving priority vehicles first.
- **City**: a grid of crossroads. It can add vehicles, advance one minute, and close streets for
  roadworks.
- **Vehicle register**: finds a vehicle by its name and keeps track of its route and time.
- **Simulation**: runs for a number of minutes or until every vehicle has arrived, then prints
  the totals.

### Behavioural notes

- Light timing: green per axis, yellow 1 minute, red for the rest of the cycle.
- Flow: X cars per minute on green; **yellow is half the flow, rounded down**.
- Capacity: when a street or queue is full, cars queue upstream.
- Priority vehicles ignore red lights but still respect capacity limits.

### Shortest path (final part)

- The city is a graph: crossroads are nodes and streets are edges, with **weight = street
  travel time**. Waiting at lights is ignored.
- Each vehicle's route is planned in advance with **Dijkstra**. When roadworks close a street,
  the affected routes are recomputed.

### Acceptance checks

- With `flow = 2`, 3 green minutes + 1 yellow minute release **7** vehicles; red releases none.
- A priority vehicle passes a red light but waits when the next street is full.
- Closing a road reroutes vehicles if another route exists; otherwise they wait.
- `path 0 0 1 0` costs 1, `path 0 0 2 2` costs 4, and `path 1 1 1 1` costs 0. On an open grid
  every shortest path equals the Manhattan distance |x2 - x1| + |y2 - y1|.
- A slow street (10 min) is avoided when a faster detour (3 min) exists.

All of these are covered by the automated tests. The design decisions made where the sources
differ are listed in section 9 of [TrafficSim/README.md](TrafficSim/README.md).

### Marking rubric (100 points)

| Category | Points | What is checked |
| -------- | ------ | --------------- |
| Functionality | 40 | Meets the requirements above and gives correct output |
| Code quality & OOP | 25 | Clean, readable classes with clear responsibilities |
| Git/GitHub workflow | 15 | Issues, branches, pull requests, meaningful commits |
| Robustness | 10 | Input validation, friendly errors, edge cases |
| Documentation & demo | 10 | Clear README, examples, a short demo |

## License

MIT. See [LICENSE](LICENSE).
