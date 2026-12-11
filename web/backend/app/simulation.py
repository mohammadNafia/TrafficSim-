"""A simulation session: one original ``City`` plus the history the web UI needs.

All mutating methods must be called while holding ``engine.ENGINE_LOCK``
(the routers do this). Every state change goes through the original engine.
"""

from __future__ import annotations

import contextlib
import io
import time
import uuid

from . import engine
from .engine import (City, LightState, Msg, Side, error_text, find_shortest_path, msg,
                     render)

MAX_EVENTS = 2000
MAX_HISTORY = 5000

SIDE_ORDER = [Side.NORTH, Side.EAST, Side.SOUTH, Side.WEST]

EVENT_KINDS = {
    "ev.arrived": "arrived",
    "ev.priority_passed": "priority",
    "ev.vehicle_status": "status",
    "msg.new_route": "route",
    "msg.no_route": "no_route",
    "rep.added": "vehicle_added",
    "rep.roadworks_on": "road_closed",
    "rep.roadworks_off": "road_opened",
    "rep.street_set": "street_set",
    "rep.light_set": "light_set",
    "cfg.city_ready": "city",
    "rep.all_arrived": "run_done",
    "rep.stopped": "run_stopped",
}


def pos_list(position):
    return [position[0], position[1]]


class Simulation:
    """Wraps one City and records events and per-minute metrics from the real engine."""

    def __init__(self, width: int = 3, height: int = 3, *, travel_time=None,
                 street_capacity=None, flow=None, queue_capacity=None):
        self.id = uuid.uuid4().hex
        self.created = time.time()
        self.touched = time.time()
        self.version = 0
        self.events: list[dict] = []
        self.history: list[dict] = []
        self.estimates: dict[str, int | None] = {}
        self._next_event_id = 1
        self.city: City
        self.new_city(width, height, travel_time=travel_time, street_capacity=street_capacity,
                      flow=flow, queue_capacity=queue_capacity, log=False)

    # ----- city lifecycle ------------------------------------------------------------

    def new_city(self, width, height, *, travel_time=None, street_capacity=None, flow=None,
                 queue_capacity=None, log=True):
        kwargs = {}
        if travel_time is not None:
            kwargs["travel_time"] = travel_time
        if street_capacity is not None:
            kwargs["street_capacity"] = street_capacity
        if flow is not None:
            kwargs["flow_per_minute"] = flow
        if queue_capacity is not None:
            kwargs["queue_capacity"] = queue_capacity
        city = City(width, height, **kwargs)
        self.city = city
        self.settings = {
            "travel_time": kwargs.get("travel_time", engine.DEFAULTS["travel_time"]),
            "street_capacity": kwargs.get("street_capacity", engine.DEFAULTS["street_capacity"]),
            "flow": kwargs.get("flow_per_minute", engine.DEFAULTS["flow"]),
            "queue_capacity": kwargs.get("queue_capacity", engine.DEFAULTS["queue_capacity"]),
        }
        self._attach(city)
        self.events = []
        self.history = []
        self.estimates = {}
        if log:
            self.log(msg("cfg.city_ready", width=width, height=height))
        self._record_metrics()
        self.changed()

    def _attach(self, city):
        """Record the events of every tick, whichever code path calls city.tick()."""
        original_tick = city.tick

        def tick():
            events = original_tick()
            for event in events:
                self._log_engine_event(event)
            self._record_metrics()
            return events

        city.tick = tick  # instance attribute: City.tick itself is untouched

    def changed(self):
        self.version += 1
        self.touched = time.time()

    # ----- events ----------------------------------------------------------------------

    def log(self, message: Msg, minute=None, vehicle=None):
        kind = EVENT_KINDS.get(getattr(message, "key", ""), "info")
        if vehicle is None and isinstance(message, Msg):
            vehicle = message.values.get("name")
        self.events.append({
            "id": self._next_event_id,
            "minute": self.city.minute if minute is None else minute,
            "kind": kind,
            "message": message,
            "vehicle": vehicle if isinstance(vehicle, str) else None,
        })
        self._next_event_id += 1
        if len(self.events) > MAX_EVENTS:
            del self.events[: len(self.events) - MAX_EVENTS]

    def _log_engine_event(self, event):
        # Engine events are ev.minute(minute, message=<inner Msg>).
        if isinstance(event, Msg) and event.key == "ev.minute":
            self.log(event.values["message"], minute=event.values["minute"])
        else:
            self.log(event)

    def _record_metrics(self):
        city = self.city
        moving = waiting = 0
        for vehicle in city.active_vehicles():
            if vehicle.street is not None and vehicle.street.minutes_left_for(vehicle) > 0:
                moving += 1
            else:
                waiting += 1
        queued = sum(len(light.queue) for c in city.crossroads.values()
                     for light in c.lights.values())
        on_streets = sum(s.load for s in city.streets.values())
        point = {
            "minute": city.minute,
            "total": len(city.vehicles),
            "active": len(city.active_vehicles()),
            "arrived": len(city.arrived_vehicles()),
            "moving": moving,
            "waiting": waiting,
            "queued": queued,
            "onStreets": on_streets,
        }
        if self.history and self.history[-1]["minute"] == city.minute:
            self.history[-1] = point
        else:
            self.history.append(point)
            if len(self.history) > MAX_HISTORY:
                del self.history[: len(self.history) - MAX_HISTORY]

    # ----- actions (each one calls the original engine) -------------------------------

    def add_vehicle(self, name, start, destination, priority):
        vehicle = self.city.add_vehicle(name, start, destination, priority)
        self.estimates[name] = find_shortest_path(self.city, start, destination)[1]
        self.log(msg("rep.added", kind=msg("kind.priority" if priority else "kind.regular"),
                     name=name, start=engine.format_position(start),
                     dest=engine.format_position(destination)), vehicle=name)
        self._record_metrics()
        self.changed()
        return vehicle

    def tick(self, minutes: int):
        for _ in range(minutes):
            self.city.tick()
        self.changed()

    def run_until_arrived(self, limit: int):
        """Same loop as reports.run_until_arrived, without printing."""
        city = self.city
        for _ in range(limit):
            if not city.active_vehicles():
                break
            city.tick()
        still = len(city.active_vehicles())
        if still == 0:
            self.log(msg("rep.all_arrived", minute=city.minute))
        else:
            self.log(msg("rep.stopped", minute=city.minute, count=still))
        self.changed()
        return still == 0, still

    def set_roadworks(self, a, b, closed):
        messages = self.city.set_roadworks(a, b, closed)
        road = f"{engine.format_position(a)} <-> {engine.format_position(b)}"
        self.log(msg("rep.roadworks_on" if closed else "rep.roadworks_off", road=road))
        for message in messages:
            self.log(message)
        self._record_metrics()
        self.changed()
        return messages

    def set_street(self, a, b, travel_time, capacity):
        messages = self.city.set_street(a, b, travel_time, capacity)
        road = f"{engine.format_position(a)} <-> {engine.format_position(b)}"
        street = self.city.get_street(a, b)
        self.log(msg("rep.street_set", road=road, minutes=street.travel_time,
                     capacity=street.capacity))
        for message in messages:
            self.log(message)
        self.changed()
        return messages

    def set_light(self, position, side, flow, queue_capacity):
        self.city.set_light(position, side, flow, queue_capacity)
        light = self.city.get_crossroad(position).light(side)
        self.log(msg("rep.light_set", side=side, pos=engine.format_position(position),
                     flow=light.flow_per_minute, half=light.flow_per_minute // 2,
                     capacity=light.queue_capacity))
        self.changed()

    # ----- advanced command mode ----------------------------------------------------------

    def run_console(self, line: str, lang: str) -> str:
        """Run one line through the original command mode and return what it printed."""
        buffer = io.StringIO()
        previous = engine.texts_module.get_language()
        engine.texts_module.set_language(lang)
        try:
            with contextlib.redirect_stdout(buffer):
                engine.commands_module.run_command(self.city, line)
        finally:
            engine.texts_module.set_language(previous)
        self._record_metrics()
        self.changed()
        return buffer.getvalue()

    # ----- read-only views ------------------------------------------------------------------

    def shortest_path(self, start, goal):
        self.city.check_inside(start)
        self.city.check_inside(goal)
        path, minutes = find_shortest_path(self.city, start, goal)
        return path, minutes

    def shortest_path_traced(self, start, goal):
        """Run the ORIGINAL find_shortest_path and record what its priority queue did.

        shortest_path.py looks up the module-level name ``heapq`` on every call. For the
        length of this one call (under the engine lock) that name points to a recorder that
        forwards to the real heapq and notes each push and pop. The function itself is not
        changed or copied, so the trace is exactly the algorithm's own execution.
        """
        self.city.check_inside(start)
        self.city.check_inside(goal)
        module = engine.shortest_path_module
        real = module.heapq
        trace = []

        class Recorder:
            @staticmethod
            def heappush(heap, item):
                trace.append(("push", item[0], item[1]))
                real.heappush(heap, item)

            @staticmethod
            def heappop(heap):
                item = real.heappop(heap)
                trace.append(("pop", item[0], item[1]))
                return item

        module.heapq = Recorder
        try:
            path, minutes = module.find_shortest_path(self.city, start, goal)
        finally:
            module.heapq = real
        return path, minutes, trace


# ----- serialisation ------------------------------------------------------------------------

def light_json(light):
    return {
        "state": light.state.value,
        "minute": light.minutes_in_state,
        "duration": light.durations[light.state],
        "flow": light.flow_per_minute,
        "releaseLimit": light.release_limit(),
        "queueCapacity": light.queue_capacity,
        "queue": [v.name for v in light.queue],
    }


def vehicle_locations(city):
    """name -> where the vehicle is right now (taken from the engine's own structures)."""
    where = {}
    for crossroad in city.crossroads.values():
        for side, light in crossroad.lights.items():
            for index, vehicle in enumerate(light.queue):
                where[vehicle.name] = {
                    "kind": "light", "at": pos_list(crossroad.position), "side": side.value,
                    "index": index, "queueLength": len(light.queue),
                }
    for street in city.streets.values():
        for index, item in enumerate(street.vehicles):
            where[item.vehicle.name] = {
                "kind": "street", "from": pos_list(street.start), "to": pos_list(street.end),
                "minutesLeft": item.minutes_left, "travelTime": street.travel_time,
                "index": index, "load": street.load,
            }
    return where


def vehicle_json(vehicle, location, lang, estimate=None):
    if vehicle.arrived:
        location = {"kind": "arrived", "at": pos_list(vehicle.current_position)}
    elif location is None:  # should not happen; keep the UI safe
        location = {"kind": "unknown", "at": pos_list(vehicle.current_position)}
    next_stop = vehicle.next_stop()
    return {
        "name": vehicle.name,
        "priority": vehicle.priority,
        "start": pos_list(vehicle.start),
        "destination": pos_list(vehicle.destination),
        "arrived": vehicle.arrived,
        "route": [pos_list(p) for p in vehicle.route],
        "plannedPath": [pos_list(p) for p in vehicle.planned_path],
        "nextStop": pos_list(next_stop) if next_stop else None,
        "travelTime": vehicle.travel_time,
        "drivingTime": vehicle.driving_time,
        "waitingTime": vehicle.waiting_time,
        "statusKey": vehicle.status_key,
        "status": engine.render_key(vehicle.status_key, vehicle.status_values, lang),
        "noRoute": vehicle.status_key in ("st.no_route", "st.waiting_no_route"),
        "location": location,
        # Dijkstra driving time (no waiting) when the vehicle was added via the web API.
        "estimatedMinutes": estimate,
    }


def snapshot(sim: Simulation, lang: str, events_since: int = 0, events_limit: int = 300):
    city = sim.city
    locations = vehicle_locations(city)
    crossroads = []
    for y in range(city.height):
        for x in range(city.width):
            crossroad = city.crossroads[(x, y)]
            crossroads.append({
                "x": x, "y": y,
                "waiting": crossroad.waiting_count(),
                "lights": {side.value: light_json(crossroad.light(side)) for side in SIDE_ORDER},
            })
    streets = []
    for street in city.streets.values():
        streets.append({
            "from": pos_list(street.start), "to": pos_list(street.end),
            "travelTime": street.travel_time, "capacity": street.capacity,
            "load": street.load, "closed": street.closed,
            "vehicles": [[item.vehicle.name, item.minutes_left] for item in street.vehicles],
        })
    vehicles = [vehicle_json(v, locations.get(v.name), lang, sim.estimates.get(v.name))
                for v in city.vehicles.values()]

    reference = city.get_crossroad((0, 0))
    ns, ew = reference.light(Side.NORTH), reference.light(Side.EAST)
    events = [e for e in sim.events if e["id"] > events_since][-events_limit:]
    arrived = city.arrived_vehicles()
    return {
        "id": sim.id,
        "version": sim.version,
        "lang": lang,
        "minute": city.minute,
        "width": city.width,
        "height": city.height,
        "settings": sim.settings,
        "phase": {
            "northSouth": {"state": ns.state.value, "minute": ns.minutes_in_state,
                           "duration": ns.durations[ns.state],
                           "text": engine.render_key(*_describe(ns), lang)},
            "eastWest": {"state": ew.state.value, "minute": ew.minutes_in_state,
                         "duration": ew.durations[ew.state],
                         "text": engine.render_key(*_describe(ew), lang)},
        },
        "crossroads": crossroads,
        "streets": streets,
        "vehicles": vehicles,
        "summary": {
            "total": len(city.vehicles),
            "active": len(city.active_vehicles()),
            "arrived": len(arrived),
            "priority": sum(1 for v in city.vehicles.values() if v.priority),
            "closedRoads": sum(1 for s in city.streets.values() if s.closed) // 2,
            "averageTravelTime": (round(sum(v.travel_time for v in arrived) / len(arrived), 1)
                                  if arrived else None),
        },
        "events": [event_json(e, lang) for e in events],
        "lastEventId": sim.events[-1]["id"] if sim.events else 0,
    }


def _describe(light):
    """Same choice as TrafficLight.describe(), returned as (key, values)."""
    if light.minutes_in_state == 0:
        return "light.not_started", {"state": light.state}
    return "light.minute_of", {"state": light.state, "minute": light.minutes_in_state,
                               "total": light.durations[light.state]}


def event_json(event, lang):
    return {
        "id": event["id"],
        "minute": event["minute"],
        "kind": event["kind"],
        "vehicle": event["vehicle"],
        "text": render(event["message"], lang),
    }


__all__ = ["Simulation", "snapshot", "SIDE_ORDER", "error_text", "LightState"]
