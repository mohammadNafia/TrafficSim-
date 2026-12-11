"""Produce the worked examples of the report by RUNNING the original TrafficSim engine.

Nothing in TrafficSim/ is changed: the modules are imported from their folder (sys.path), and the
console program is started as a subprocess with a command script on its standard input. Every
number and every console line in the report's examples comes from src/examples.json, written here.

Run:  python web/deliverables/02-scientific-report/src/make_examples.py
"""
from __future__ import annotations

import heapq as real_heapq
import json
import os
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ENGINE = HERE.parents[3] / "TrafficSim"
sys.path.insert(0, str(ENGINE))

import shortest_path  # noqa: E402  (original module, unchanged)
from city import City  # noqa: E402
from side import Side  # noqa: E402

out = {}

# ----- 1. A traffic-light timeline with a queue (the "rush hour" demo of menu.py) -------------
# Ten regular vehicles F1..F10 drive (0,0) -> (0,1) (South), so they wait at the NORTH light of (0,0).
city = City(3, 3)
for i in range(1, 11):
    city.add_vehicle(f"F{i}", (0, 0), (0, 1))
north = city.get_crossroad((0, 0)).light(Side.NORTH)
east = city.get_crossroad((0, 0)).light(Side.EAST)
rows = []
for minute in range(1, 13):
    before = [v.name for v in north.queue]
    events = city.tick()
    after = [v.name for v in north.queue]
    left = [n for n in before if n not in after]
    arrived = [e.split(": ", 1)[1].split(" arrived")[0] for e in events if " arrived at " in e]
    rows.append({"minute": minute,
                 "ns": north.state.value, "ns_min": north.minutes_in_state,
                 "ew": east.state.value, "ew_min": east.minutes_in_state,
                 "limit": north.release_limit(),
                 "queue_before": len(before), "released": left, "queue_after": after,
                 "arrived": arrived})
out["timeline"] = rows

# ----- 2. Priority insertion and release ------------------------------------------------------
city = City(3, 3)
city.add_vehicle("Car", (1, 0), (0, 0))
city.add_vehicle("Ambulance", (1, 0), (0, 0), priority=True)
light = city.get_crossroad((1, 0)).light(Side.EAST)
queue_before = [v.name for v in light.queue]
state_before = light.state.value
events = city.tick()
out["priority"] = {"queue_after_adding": queue_before, "light_at_minute_1": light.state.value,
                   "light_before": state_before, "events": events,
                   "queue_after_tick": [v.name for v in light.queue],
                   "status": {n: city.vehicles[n].status for n in ("Car", "Ambulance")}}
# A second ambulance goes in front of the first one (audit item A2).
city = City(3, 3)
for name, prio in (("A1", True), ("A2", True), ("Car", False)):
    city.add_vehicle(name, (1, 0), (0, 0), priority=prio)
out["priority_lifo"] = [v.name for v in city.get_crossroad((1, 0)).light(Side.EAST).queue]


# ----- 3. Dijkstra, traced step by step ----------------------------------------------------------
class HeapRecorder:
    """Stands in for the heapq module inside shortest_path for one call; forwards to the real heapq."""

    def __init__(self):
        self.log = []

    def heappush(self, heap, item):
        self.log.append(("push", item))
        real_heapq.heappush(heap, item)

    def heappop(self, heap):
        item = real_heapq.heappop(heap)
        self.log.append(("pop", item))
        return item


def traced(city, start, goal):
    recorder = HeapRecorder()
    shortest_path.heapq = recorder
    try:
        path, minutes = shortest_path.find_shortest_path(city, start, goal)
    finally:
        shortest_path.heapq = real_heapq
    steps, dist, settled, heap = [], {start: 0}, set(), [(0, start)]
    for kind, item in recorder.log:
        if kind == "pop":
            real_heapq.heappop(heap)
            stale = item[1] in settled
            settled.add(item[1])
            steps.append({"pop": [item[0], list(item[1])], "stale": stale, "push": []})
        else:
            real_heapq.heappush(heap, item)
            dist[item[1]] = item[0]
            steps[-1]["push"].append([item[0], list(item[1])])
        # state after this pop and its pushes (overwritten until the next pop)
        steps[-1]["dist"] = {f"{k[0]},{k[1]}": v for k, v in dist.items()}
        steps[-1]["heap"] = [[d, list(p)] for d, p in sorted(heap)]
    return {"path": [list(p) for p in path], "minutes": minutes, "steps": steps}


city = City(3, 3)
city.set_street((0, 0), (1, 0), 10)        # the road (0,0) <-> (1,0) now takes 10 minutes
out["dijkstra"] = traced(city, (0, 0), (1, 0))
out["dijkstra_check"] = shortest_path.find_shortest_path(city, (0, 0), (1, 0))[1]


# ----- 4. Console sessions (the real program, started as a subprocess) --------------------------
def session(args, script):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
    result = subprocess.run([sys.executable, "main.py", *args], input=script, text=True,
                            encoding="utf-8", capture_output=True, cwd=ENGINE, env=env, timeout=60)
    return result.stdout


out["console_commands"] = session(
    ["--lang", "en", "--commands"],
    "add-vehicle Car 1 0 0 0\nadd-vehicle Ambulance 1 0 0 0 priority\ntick\nstatus\n"
    "set-street 0 0 1 0 10\npath 0 0 1 0\nadd-vehicle Bad 0 0 7 7\nexit\n")
out["console_menu"] = session(["--lang", "en"], "3\nCar1\n0\n0\n2\n1\n2\n1\n0\n")
out["console_arabic"] = session(["--lang", "ar", "--commands", "--plain-arabic"],
                                "add-vehicle Car 1 0 0 0\ntick\nexit\n")

(HERE / "examples.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print("examples.json written:", ", ".join(out))
