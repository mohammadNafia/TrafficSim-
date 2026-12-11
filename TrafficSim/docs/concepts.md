# Manhattan Traffic Simulation — Concepts

## Purpose

Simulate a grid city (like Manhattan) where vehicles move through crossroads controlled by
traffic lights, with roadworks and shortest-path routing.

## Key concepts

1. **Discrete-time simulation**
   - Time advances in fixed steps: one tick = one minute.
   - Each tick: update lights → advance vehicles on streets → release vehicles at crossroads.
   - The order matters: streets move first, so a vehicle can never move twice in one minute.

2. **Crossroads with four sides**
   - Every crossroad has a North, East, South and West side (the `Side` enum in `side.py`).
   - Each side has its own traffic light with its own queue, for vehicles **arriving from that
     side**, and an outgoing street to the neighbour on that side.

3. **State machine**
   - A traffic light cycles Green (3 min) → Yellow (1 min) → Red (5 min) → Green.
   - Lights **alternate per axis**: North/South are green while East/West are red, and the
     other way round. Red (5) is one minute longer than Green + Yellow (4), so each 9-minute
     cycle has one minute where every light is red.

4. **Queues**
   - Vehicles wait in a list at a traffic light; they leave from the front (first in, first out).
   - Priority vehicles (ambulances) jump to the front of the queue.

5. **Graph algorithms**
   - The city is a graph: crossroads are nodes, one-way streets are edges.
   - Dijkstra's algorithm finds the route with the smallest total travel time.
   - Edge weight = street travel time (waiting at lights is ignored).
   - Closed streets are skipped.

6. **Capacity constraints**
   - A street holds at most `capacity` vehicles (default 100).
   - A light's queue holds at most `queue_capacity` vehicles (default 50).
   - When something is full, vehicles wait where they are (upstream).

## Simulation rules

Traffic light flow (per light, per minute):

- Green: release `flow_per_minute` vehicles (default 2).
- Yellow: release `flow_per_minute // 2` vehicles (rounded down).
- Red: release no regular vehicles.

Priority vehicles:

- Jump to the front of the queue.
- May pass a red light.
- Still respect capacity limits (they wait if the next street is full).

Roadworks:

- Close a road (both one-way streets between two neighbours).
- Every vehicle's route is recomputed with Dijkstra (from its crossroad, or from the end of
  the street it is driving on).
- If no route exists, the vehicle waits until a road reopens.

## Example scenario

```text
Grid: 3x3 (coordinates (0,0) to (2,2))
Vehicle "Car1": start (0,0), destination (2,2)
Planned route: (0,0) -> (0,1) -> (0,2) -> (1,2) -> (2,2)
```

1. Car1's first move is South, so it waits at the **North** light of (0,0).
2. North/South is green in minute 1: Car1 drives onto the street (0,0) → (0,1).
3. In minute 2 it reaches (0,1) and joins the **North** light there (it came from the north).
4. Later it turns East at (0,2): it waits at the North light of (0,2) (it arrived from the
   north) and drives East when that light is green.
5. It arrives at (2,2) and its route and travel time are recorded.

## Dijkstra's algorithm (shortest path)

Purpose: find the fastest route from A to B.
Input: city, start position, goal position.
Output: list of positions to visit and the total travel time.

Algorithm (see `shortest_path.py`):

1. Set distance of start = 0; every other crossroad is "unknown" (infinity).
2. Repeatedly take the unvisited crossroad with the smallest distance (a heap does this quickly).
3. For each open street to a neighbour: if `distance + travel_time` is smaller than the
   neighbour's known distance, store the new distance and remember where we came from.
4. Stop when the goal is taken from the heap.
5. Walk back from the goal using the "came from" dictionary and reverse the list.

Why it works:

- Travel times are never negative, so once a crossroad is taken from the heap its distance is final.
- Time: O((V + E) log V) with a heap, where V = crossroads and E = streets.

## Where things live in the code

| Idea | File |
| ---- | ---- |
| North/East/South/West and direction helpers | `side.py` |
| Vehicle data, route history, travel time | `vehicle.py` |
| Light colours, timing, flow, queue | `traffic_light.py` |
| Street travel time, capacity, roadworks flag | `street.py` |
| Four lights per crossroad, releasing vehicles | `crossroad.py` |
| Building the grid, vehicle register, the 3-step tick | `city.py` |
| Dijkstra | `shortest_path.py` |
| Program start, language choice | `main.py` |
| Numbered menus and demos (beginners) | `menu.py` |
| Typed commands (advanced mode) | `commands.py` |
| Printing status, map, statistics, routes | `reports.py` |
| All texts in English and Arabic | `texts.py` |
| Showing Arabic right-to-left in the console | `arabic_display.py` |

## Common pitfalls

- Putting an arriving vehicle in the wrong side's queue (it is the side it came FROM).
- Forgetting to tick every component (lights, streets, vehicles' travel time).
- Letting priority vehicles ignore a full street.
- Rounding yellow flow up instead of down.
- Dijkstra: forgetting to skip closed streets, or forgetting to reverse the path.
