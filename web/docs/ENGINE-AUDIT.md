# Engine audit — observations on the original TrafficSim engine

The original console project in `../TrafficSim/` is **not changed** by the web work (25 files, SHA-256
compared before and after; its 59 unit tests pass before and after). This page records behaviours found
while reading and testing the engine. They are documented, not fixed, because the brief requires the
original project to stay exactly as it is. Each item was reproduced with a short script against the
unchanged engine on 11 December 2026.

Severity: **Design note** = intended or harmless, worth knowing for the defence ·
**Limitation** = can give a surprising result in some situations · **Resource** = grows over time.

## A1. Arrived vehicles are never removed — Resource

`City.vehicles` is the register of every vehicle ever added (`city.py:28`). Arrival only sets
`vehicle.arrived = True` (`city.py:250`); the vehicle stays in the dictionary. Every tick still loops over
all of them (`city.py:209-210`, the call returns at once for arrived ones), and `active_vehicles()`
filters the whole register (`city.py:194-195`).

*Reproduced:* a vehicle from (0,0) to (1,0) in a 2×1 city has arrived after 8 ticks; the register still
has 1 entry.

*Effect:* in a city that runs for hours, memory and per-tick work grow with the total number of vehicles
ever created, not with the number on the road.

*How the web app copes:* private sessions are short; the shared live city is renewed when the register
reaches 2000 vehicles (`TRAFFICSIM_MAX_REGISTER`), and broadcasts include only the 30 newest arrived
vehicles.

## A2. A later priority vehicle overtakes an earlier one — Limitation

`TrafficLight.add_to_queue` puts a priority vehicle at index 0 (`traffic_light.py:69`). A second
ambulance therefore goes **in front of** the first one.

*Reproduced:* adding priority vehicles `A1` then `A2` at the same light gives the queue `['A2', 'A1']`.

*Effect:* among priority vehicles the queue is last-in-first-out. With one ambulance at a time (the usual
case and the console demo) nothing changes.

## A3. Head-of-line blocking when the front vehicle has no route — Limitation

`Crossroad._release_from_light` stops the whole queue when the front vehicle has no open route
(`crossroad.py:75`, comment: "the vehicle (and the queue behind it) waits").

*Reproduced:* in a 3×1 city with the road (1,0)–(2,0) closed, vehicle X (0,0)→(2,0) has no route and
waits at the West light of (0,0). Vehicle Y (0,0)→(1,0), whose road is open, joins behind it and is
still waiting after 12 minutes.

*Effect:* one stranded vehicle can block others that could leave. This follows the engine's stated FIFO
rule; a real driver would turn aside. It clears as soon as a route reopens (routes are replanned on every
road change).

## A4. Vehicles already on a closed street finish driving it — Design note

`Street.advance` does not look at `closed` (`street.py:40-44`); `closed` only stops vehicles **entering**
(`can_enter`, `street.py:30-31`) and Dijkstra skips closed streets (`shortest_path.py:39-40`).

*Reproduced:* with travel time 3, a vehicle on (0,0)→(1,0) when that road is closed still reaches (1,0)
and continues to (2,0).

*Effect:* closing a road does not "teleport" or trap vehicles already on it — a sensible model of
roadworks starting at the entrance.

## A5. One all-red minute every 9 minutes — Design note

Green 3 + Yellow 1 = 4 minutes, but Red = 5 minutes (`traffic_light.py:22-24`). With North/South
starting green and East/West starting red one minute in (`crossroad.py:24-30`), the phases are:

```
minute  1 2 3 4 5 6 7 8 9 | 10 11 12 13 14 15 16 17 18
N/S     G G G Y R R R R R |  G  G  G  Y  R  R  R  R  R
E/W     R R R R G G G Y R |  R  R  R  R  G  G  G  Y  R
```

*Effect:* minutes 9, 18, 27 … are red in every direction. This acts like an all-red clearance interval;
only priority vehicles move then.

## A6. Yellow releases `flow // 2` — Design note

`release_limit` returns `flow_per_minute // 2` on yellow (`traffic_light.py:54`). With the default flow
2 this is 1 vehicle; with flow 1 it is **0** (reproduced), so a light configured with flow 1 releases
nothing on yellow.

## A7. Dijkstra weights ignore waiting — Design note (documented in the code)

The edge weight is the street travel time only (`shortest_path.py:6`, `:42`). Queues and red lights are
not part of the cost, so the planned route is the shortest **driving** route, not always the fastest
trip. The module docstring states this explicitly. The web app shows the same: "Dijkstra (travel time
only)".

## A8. Order of a tick — Design note

`City.tick` (`city.py:205-224`): (0) each vehicle counts the minute as driving or waiting, using its state
**before** anything moves; (1) lights change; (2) streets advance and finished vehicles join the next
light or arrive; (3) crossroads release vehicles onto streets. Because a released vehicle only advances
in step 2 of the **next** minute, no vehicle can cross two streets in one minute. A vehicle that reaches
the end of a street in step 2 can be released in step 3 of the same minute.

## Things checked and found correct

* Dijkstra: lazy deletion with a `visited` set, early exit at the goal, no route returns `([], None)`,
  `start == goal` returns a one-node path. Ties are broken deterministically by the `(distance, (x, y))`
  tuple order.
* A full street or a full queue stops vehicles without losing them; the vehicles behind cannot overtake.
* `set_street` checks the new capacity against both directions before changing anything (no partial
  update).
* The engine raises `ValueError` with a bilingual message for bad sizes, positions outside the grid,
  non-neighbouring crossroads, duplicate names, a full queue, or a capacity below the current load
  (`city.py:21-22, 63-75, 96-98, 108-109, 123-143`). The web backend adds its own range checks
  (`web/backend/app/validation.py`) before calling the engine and reports the engine's own message when
  it refuses.
