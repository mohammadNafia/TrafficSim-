"""Dijkstra's shortest-path algorithm on the city grid.

The city is a graph:
- nodes   = crossroads, written as (x, y)
- edges   = open streets between neighbouring crossroads
- weights = street travel time in minutes (waiting at lights is ignored)
"""

import heapq


def find_shortest_path(city, start, goal):
    """Return (path, total_minutes) from start to goal.

    path is a list of positions, for example [(0, 0), (1, 0), (1, 1)].
    If there is no usable route, return ([], None).
    """
    # Best known travel time from the start to each crossroad.
    distances = {start: 0}
    # For each crossroad, the crossroad we came from on the best route.
    previous = {}
    visited = set()

    # A priority queue (heap) of (distance, position). heapq always gives back
    # the item with the smallest distance, which is exactly what Dijkstra needs.
    to_visit = [(0, start)]

    while to_visit:
        distance, position = heapq.heappop(to_visit)
        if position in visited:
            continue  # an older, longer entry for a crossroad we already finished
        visited.add(position)

        if position == goal:
            break  # the shortest route to the goal is now known

        for neighbour in city.neighbours(position):
            street = city.get_street(position, neighbour)
            if street.closed:
                continue  # never route through roadworks

            new_distance = distance + street.travel_time
            if neighbour not in distances or new_distance < distances[neighbour]:
                distances[neighbour] = new_distance
                previous[neighbour] = position
                heapq.heappush(to_visit, (new_distance, neighbour))

    if goal not in distances:
        return [], None

    # Walk backwards from the goal to the start, then reverse the list.
    path = [goal]
    while path[-1] != start:
        path.append(previous[path[-1]])
    path.reverse()
    return path, distances[goal]
