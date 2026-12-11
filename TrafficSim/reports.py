"""Printing the state of the simulation. Used by both the menus and the command mode.

Every text comes from texts.py, so the output follows the chosen language.
"""

from shortest_path import find_shortest_path
from side import Side
from texts import t
from vehicle import format_position, format_route


def print_added_vehicle(vehicle):
    print(t("rep.added", kind=vehicle.kind(), name=vehicle.name,
            start=format_position(vehicle.start), dest=format_position(vehicle.destination)))
    if vehicle.arrived:
        print(t("rep.already_there"))
    elif vehicle.planned_path:
        print(t("rep.planned_route", route=format_route([vehicle.start] + vehicle.planned_path)))
        print(t("rep.now", status=vehicle.status))
    else:
        print(t("rep.no_route_now"))
        print(t("rep.now", status=vehicle.status))


def run_minutes(city, minutes, quiet_minutes_note=False):
    """Advance the simulation and print every event.

    With quiet_minutes_note=True a short note is printed when nothing special happened
    (helpful in the menus, where the user would otherwise see no reaction at all).
    """
    any_events = False
    for _ in range(minutes):
        for event in city.tick():
            print(event)
            any_events = True
    if quiet_minutes_note and not any_events:
        print(t("rep.no_events"))


def run_until_arrived(city, limit):
    """Tick until every vehicle has arrived (or the limit is reached), then print stats."""
    for _ in range(limit):
        if not city.active_vehicles():
            break
        run_minutes(city, 1)

    still_driving = len(city.active_vehicles())
    if still_driving == 0:
        print(t("rep.all_arrived", minute=city.minute))
    else:
        print(t("rep.stopped", minute=city.minute, count=still_driving))
    print()
    print_stats(city)


def status_header(city):
    return t("rep.status_header", minute=city.minute, width=city.width, height=city.height,
             active=len(city.active_vehicles()), arrived=len(city.arrived_vehicles()))


def print_status(city):
    print(status_header(city))
    # All crossroads use the same timing, so one crossroad shows the phase for all.
    any_crossroad = city.get_crossroad((0, 0))
    print(t("rep.lights_line", ns=any_crossroad.light(Side.NORTH).describe(),
            ew=any_crossroad.light(Side.EAST).describe()))
    print()
    print_map(city)

    print()
    print(t("rep.queues_title"))
    nothing_waiting = True
    for crossroad in city.crossroads.values():
        for side, light in crossroad.lights.items():
            if light.queue:
                nothing_waiting = False
                print(t("rep.queue_line", pos=format_position(crossroad.position), side=side,
                        state=light.state, count=len(light.queue),
                        capacity=light.queue_capacity,
                        names=", ".join(v.name for v in light.queue)))
    if nothing_waiting:
        print(t("rep.none"))

    print()
    print(t("rep.streets_title"))
    busy = [s for s in city.streets.values() if s.load > 0 or s.closed]
    if not busy:
        print(t("rep.none"))
    for street in busy:
        closed = t("rep.closed_mark") if street.closed else ""
        print(t("rep.street_line", street=street.name(), load=street.load,
                capacity=street.capacity, minutes=street.travel_time, closed=closed))

    print()
    print(t("rep.vehicles_title"))
    if not city.vehicles:
        print(t("rep.none"))
    for vehicle in city.vehicles.values():
        print(f"  {vehicle.name}: {vehicle.status}")


def print_map(city):
    """Draw the grid. Each crossroad shows how many vehicles wait at its four lights."""
    for y in range(city.height):
        print("  " + map_crossroad_row(city, y))
        if y < city.height - 1:
            print("  " + map_vertical_roads(city, y))
    print(t("rep.map_legend"))


def map_crossroad_row(city, y):
    """For example "[1] ----[0] -XX-[2]": crossroads and the roads between them."""
    row = ""
    for x in range(city.width):
        row += f"[{city.crossroads[(x, y)].waiting_count()}]".ljust(4)
        if x < city.width - 1:
            closed = city.get_street((x, y), (x + 1, y)).closed
            row += "-XX-" if closed else "----"
    return row


def map_vertical_roads(city, y):
    """For example " |       X       |": the roads going down from row y."""
    symbols = []
    for x in range(city.width):
        closed = city.get_street((x, y), (x, y + 1)).closed
        symbols.append("X" if closed else "|")
    return " " + (" " * 7).join(symbols)


def print_coordinate_grid(city):
    """Show the (x,y) name of every crossroad, so the user knows what to type."""
    print(t("ask.coordinates_help"))
    for y in range(city.height):
        print("  " + "  ".join(format_position((x, y)) for x in range(city.width)))


def road_name(a, b):
    return f"{format_position(a)} <-> {format_position(b)}"


def print_roadworks_result(a, b, closed, messages):
    if closed:
        print(t("rep.roadworks_on", road=road_name(a, b)))
    else:
        print(t("rep.roadworks_off", road=road_name(a, b)))
    print_route_changes(messages)


def print_route_changes(messages):
    for message in messages:
        print(f"  {message}")


def print_street_settings(city, a, b, messages):
    street = city.get_street(a, b)
    print(t("rep.street_set", road=road_name(a, b), minutes=street.travel_time,
            capacity=street.capacity))
    print_route_changes(messages)


def print_light_settings(city, position, side):
    light = city.get_crossroad(position).light(side)
    print(t("rep.light_set", side=side, pos=format_position(position),
            flow=light.flow_per_minute, half=light.flow_per_minute // 2,
            capacity=light.queue_capacity))


def print_shortest_path(city, start, goal):
    path, minutes = find_shortest_path(city, start, goal)
    if not path:
        print(t("rep.no_path", start=format_position(start), goal=format_position(goal)))
    elif start == goal:
        print(t("rep.already_at", pos=format_position(start)))
        print(t("rep.total_zero"))
    else:
        print(t("rep.path_title", start=format_position(start), goal=format_position(goal)))
        print(f"  {format_route(path)}")
        streets = len(path) - 1
        print(t("rep.path_total", minutes=minutes, streets=streets,
                plural="s" if streets > 1 else ""))


def print_stats(city):
    if not city.vehicles:
        print(t("rep.no_vehicles"))
        return

    print(t("rep.stats_title", minute=city.minute))
    for vehicle in city.vehicles.values():
        state = t("word.arrived") if vehicle.arrived else t("word.on_the_way")
        print(t("rep.stats_line", name=vehicle.name, kind=vehicle.kind(), state=state,
                total=vehicle.travel_time, driving=vehicle.driving_time,
                waiting=vehicle.waiting_time))
        print(t("rep.route_line", route=format_route(vehicle.route)))

    arrived = city.arrived_vehicles()
    print(t("rep.total", count=len(city.vehicles), arrived=len(arrived)))
    if arrived:
        average = sum(v.travel_time for v in arrived) / len(arrived)
        print(t("rep.average", average=f"{average:.1f}"))
