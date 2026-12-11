"""Reproducible experiments on the ORIGINAL TrafficSim engine (no web code involved).

Run from the repository root:  python web/deliverables/assets/data/experiments.py
Writes results.json and charts (PNG) next to this file. Seeds are fixed, so the numbers repeat
exactly; timings (E4, E5) depend on the machine.
"""
import json, os, platform, random, statistics, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "TrafficSim"))

from city import City                      # noqa: E402  (original engine, unchanged)
from shortest_path import find_shortest_path  # noqa: E402

SEEDS = [1, 2, 3, 4, 5]


def random_trips(city, n, seed, priority_share=0.0):
    rng = random.Random(seed)
    trips = []
    while len(trips) < n:
        s = (rng.randrange(city.width), rng.randrange(city.height))
        d = (rng.randrange(city.width), rng.randrange(city.height))
        if s != d:
            trips.append((s, d, rng.random() < priority_share))
    return trips


def run(city, trips, limit=2000):
    for i, (s, d, p) in enumerate(trips):
        city.add_vehicle(f"v{i}", s, d, p)
    while city.active_vehicles() and city.minute < limit:
        city.tick()
    vs = list(city.vehicles.values())
    done = [v for v in vs if v.arrived]
    return {
        "vehicles": len(vs), "arrived": len(done), "minutes_to_clear": city.minute,
        "avg_trip": statistics.mean(v.travel_time for v in done),
        "avg_driving": statistics.mean(v.driving_time for v in done),
        "avg_waiting": statistics.mean(v.waiting_time for v in done),
        "max_trip": max(v.travel_time for v in done),
        "prio_wait": [v.waiting_time for v in done if v.priority],
        "reg_wait": [v.waiting_time for v in done if not v.priority],
    }


def mean_over_seeds(rows, key):
    return round(statistics.mean(r[key] for r in rows), 2)


results = {"machine": f"{platform.system()} {platform.release()}, Python {platform.python_version()}",
           "seeds": SEEDS}

# E1. Load: 5x5 city, all vehicles added at minute 0, run until every vehicle arrives.
e1 = []
for n in (10, 20, 40, 80, 160):
    rows = [run(City(5, 5), random_trips(City(5, 5), n, s)) for s in SEEDS]
    e1.append({"vehicles": n, **{k: mean_over_seeds(rows, k) for k in
               ("minutes_to_clear", "avg_trip", "avg_driving", "avg_waiting", "max_trip")},
               "waiting_share_pct": round(100 * statistics.mean(r["avg_waiting"] / r["avg_trip"] for r in rows), 1)})
results["E1_load_5x5"] = e1

# E2. Priority vs regular: 5x5, 80 vehicles, 10 % priority.
pw, rw = [], []
for s in SEEDS:
    r = run(City(5, 5), random_trips(City(5, 5), 80, s, priority_share=0.10))
    pw += r["prio_wait"]; rw += r["reg_wait"]
results["E2_priority_5x5_80"] = {
    "priority_vehicles": len(pw), "regular_vehicles": len(rw),
    "priority_avg_wait": round(statistics.mean(pw), 2), "regular_avg_wait": round(statistics.mean(rw), 2),
    "priority_median_wait": statistics.median(pw), "regular_median_wait": statistics.median(rw)}

# E3. Roadworks: 5x5, 60 vehicles; close the four roads around the centre crossroad (2,2).
closed_roads = [((2, 2), (2, 1)), ((2, 2), (3, 2)), ((2, 2), (2, 3)), ((2, 2), (1, 2))]
base, works = [], []
for s in SEEDS:
    trips = random_trips(City(5, 5), 60, s)
    trips = [t for t in trips if (2, 2) not in (t[0], t[1])]   # nobody starts/ends at the closed crossroad
    base.append(run(City(5, 5), trips))
    c = City(5, 5)
    for a, b in closed_roads:
        c.set_roadworks(a, b, True)
    works.append(run(c, trips))
results["E3_roadworks_5x5_60"] = {
    "closed": [[list(a), list(b)] for a, b in closed_roads],
    "open": {k: mean_over_seeds(base, k) for k in ("avg_trip", "avg_driving", "avg_waiting", "minutes_to_clear")},
    "closed_centre": {k: mean_over_seeds(works, k) for k in ("avg_trip", "avg_driving", "avg_waiting", "minutes_to_clear")}}

# E4. Dijkstra time per query (corner to corner), median of 200 runs.
e4 = []
for n in (5, 10, 20, 40):
    c = City(n, n)
    ts = []
    for _ in range(200):
        t0 = time.perf_counter(); path, minutes = find_shortest_path(c, (0, 0), (n - 1, n - 1))
        ts.append((time.perf_counter() - t0) * 1000)
    e4.append({"grid": f"{n}x{n}", "crossroads": n * n, "streets": len(c.streets),
               "path_length": len(path), "minutes": minutes, "median_ms": round(statistics.median(ts), 3)})
results["E4_dijkstra"] = e4

# E5. Tick time vs vehicles on the way (7x5 city, vehicles added at minute 0), first 20 minutes.
e5 = []
for n in (25, 50, 100, 200, 400):
    c = City(7, 5)
    for i, (s, d, p) in enumerate(random_trips(c, n, 11)):
        try:
            c.add_vehicle(f"v{i}", s, d, p)
        except ValueError:
            pass
    ts = []
    for _ in range(20):
        t0 = time.perf_counter(); c.tick(); ts.append((time.perf_counter() - t0) * 1000)
    e5.append({"vehicles": len(c.vehicles), "median_tick_ms": round(statistics.median(ts), 3)})
results["E5_tick_7x5"] = e5

with open(os.path.join(HERE, "results.json"), "w", encoding="utf-8") as f:
    json.dump(results, f, indent=2)
print(json.dumps(results, indent=2))

# Charts
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ink, blue, orange, grey = "#0B1020", "#2F54EB", "#E8590C", "#8A8FA3"
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": grey,
                         "axes.labelcolor": ink, "xtick.color": ink, "ytick.color": ink})

    fig, ax = plt.subplots(figsize=(6.4, 3.6), dpi=200)
    x = [r["vehicles"] for r in e1]
    ax.bar([str(v) for v in x], [r["avg_driving"] for r in e1], color=blue, label="driving")
    ax.bar([str(v) for v in x], [r["avg_waiting"] for r in e1], bottom=[r["avg_driving"] for r in e1],
           color=orange, label="waiting")
    ax.set_xlabel("vehicles added at minute 0 (5×5 city)"); ax.set_ylabel("average trip (minutes)")
    ax.spines[["top", "right"]].set_visible(False); ax.legend(frameon=False)
    fig.tight_layout(); fig.savefig(os.path.join(HERE, "chart-e1-load.png")); plt.close(fig)

    fig, ax = plt.subplots(figsize=(6.4, 3.4), dpi=200)
    e3 = results["E3_roadworks_5x5_60"]
    labels = ["average trip", "driving", "waiting"]
    keys = ["avg_trip", "avg_driving", "avg_waiting"]
    import numpy as np
    xs = np.arange(len(labels))
    ax.bar(xs - 0.2, [e3["open"][k] for k in keys], 0.4, color=blue, label="all roads open")
    ax.bar(xs + 0.2, [e3["closed_centre"][k] for k in keys], 0.4, color=orange, label="4 roads at (2,2) closed")
    ax.set_xticks(xs, labels); ax.set_ylabel("minutes"); ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(); fig.savefig(os.path.join(HERE, "chart-e3-roadworks.png")); plt.close(fig)

    fig, ax = plt.subplots(figsize=(6.4, 3.4), dpi=200)
    ax.plot([r["crossroads"] for r in e4], [r["median_ms"] for r in e4], "o-", color=blue)
    for r in e4:
        ax.annotate(r["grid"], (r["crossroads"], r["median_ms"]), textcoords="offset points", xytext=(4, 6), fontsize=8)
    ax.set_xlabel("crossroads (nodes)"); ax.set_ylabel("Dijkstra, median ms per query")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(); fig.savefig(os.path.join(HERE, "chart-e4-dijkstra.png")); plt.close(fig)
    print("charts written")
except ImportError:
    print("matplotlib not installed: charts skipped")
