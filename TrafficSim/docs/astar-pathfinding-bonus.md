# Bonus Challenge: A* Pathfinding

> **Difficulty**: Advanced (optional)
> **Prerequisites**: You understand `shortest_path.py` (Dijkstra with `heapq`)
> **Time**: 3–5 hours

This bonus is **not** part of the main project. It describes how you could add A* next to
the existing Dijkstra implementation.

## What you will learn

- **Heuristic search**: using knowledge about the goal to guide the search.
- **Manhattan distance**: a natural estimate for grid cities.
- **Admissibility**: why a good heuristic still gives the optimal route.
- **Measuring algorithms**: counting how many crossroads each algorithm explores.

## The idea

Dijkstra always explores the crossroad with the smallest distance from the start, so it
spreads out in every direction. A* explores the crossroad with the smallest

```text
f(n) = g(n) + h(n)
```

- `g(n)` = real travel time from the start to `n` (same as Dijkstra's distance)
- `h(n)` = estimated travel time from `n` to the goal (the heuristic)

Because `h(n)` gets smaller as we move toward the goal, A* "leans" toward it and usually
explores far fewer crossroads.

## The Manhattan distance heuristic

```python
def manhattan_distance(position, goal):
    return abs(goal[0] - position[0]) + abs(goal[1] - position[1])
```

In a grid you cannot drive diagonally, so you need at least this many streets to reach the
goal. If every street takes **at least 1 minute**, the estimate never overestimates the real
travel time. Such a heuristic is called **admissible**, and with an admissible heuristic A*
always finds the optimal route.

Important: if you allow travel times smaller than 1 minute, multiply the Manhattan distance by
the smallest travel time in the city, otherwise the heuristic may overestimate.

## Implementation sketch

A* is Dijkstra with one change: the heap is ordered by `g + h` instead of `g`.
Create a new file `astar.py`:

```python
import heapq


def manhattan_distance(position, goal):
    return abs(goal[0] - position[0]) + abs(goal[1] - position[1])


def find_path_astar(city, start, goal):
    """Return (path, total_minutes, explored_count). ([], None, n) if no route."""
    best_time = {start: 0}          # g(n)
    previous = {}
    visited = set()
    to_visit = [(manhattan_distance(start, goal), start)]   # heap of (f, position)

    while to_visit:
        _f, position = heapq.heappop(to_visit)
        if position in visited:
            continue
        visited.add(position)
        if position == goal:
            break

        for neighbour in city.neighbours(position):
            street = city.get_street(position, neighbour)
            if street.closed:
                continue
            new_time = best_time[position] + street.travel_time
            if neighbour not in best_time or new_time < best_time[neighbour]:
                best_time[neighbour] = new_time
                previous[neighbour] = position
                f = new_time + manhattan_distance(neighbour, goal)
                heapq.heappush(to_visit, (f, neighbour))

    if goal not in best_time:
        return [], None, len(visited)

    path = [goal]
    while path[-1] != start:
        path.append(previous[path[-1]])
    path.reverse()
    return path, best_time[goal], len(visited)
```

To compare fairly, change Dijkstra in the same way so it also returns `len(visited)`
(or copy it into `astar.py` with a zero heuristic: `h(n) = 0` turns A* back into Dijkstra).

## Add a console command

In `commands.py`, add a function and register it in `COMMANDS`. (To support both languages,
put the output text in `texts.py` with an `"en"` and an `"ar"` version and print it with `t()`.
To offer it in the menus too, add a choice to `stats_menu` in `menu.py`.)

```python
def command_compare_paths(city, args):
    check_argument_count(args, 4, 4, "compare-paths <x1> <y1> <x2> <y2>")
    start = parse_position(city, args[0], args[1])
    goal = parse_position(city, args[2], args[3])

    path, minutes, explored = find_path_astar(city, start, goal)
    print(f"A*: {format_route(path)}  ({minutes} min, explored {explored} crossroads)")
```

## Tests to write

```python
class AStarTests(unittest.TestCase):
    def test_same_cost_as_dijkstra(self):
        city = City(10, 10)
        _path, dijkstra_minutes = find_shortest_path(city, (0, 0), (9, 9))
        _path, astar_minutes, _explored = find_path_astar(city, (0, 0), (9, 9))
        self.assertEqual(astar_minutes, dijkstra_minutes)

    def test_no_route_when_blocked(self):
        city = City(3, 3)
        city.set_roadworks((0, 0), (1, 0), closed=True)
        city.set_roadworks((0, 0), (0, 1), closed=True)
        path, minutes, _explored = find_path_astar(city, (0, 0), (2, 2))
        self.assertEqual((path, minutes), ([], None))
```

Then measure: on a 10 × 10 city from (0,0) to (9,9), how many crossroads does each algorithm
explore? (Tip: on an open grid where all streets are equal, many routes have the same `f`,
so try a target like (9,2) or add some slow streets to see a clearer difference.)

## Discussion questions (answer in your README)

1. Why does Manhattan distance suit this city better than straight-line (Euclidean) distance?
2. What happens if you use `h(n) = 2 * manhattan_distance`? Is the route still optimal?
3. When would you still prefer Dijkstra over A*? (Hint: routes from one start to *every* crossroad.)
4. Where is A* used in the real world? (Games, GPS navigation, robots...)

## Further reading

- Red Blob Games — Introduction to A*: <https://www.redblobgames.com/pathfinding/a-star/introduction.html>
- Wikipedia — A* search algorithm: <https://en.wikipedia.org/wiki/A*_search_algorithm>
