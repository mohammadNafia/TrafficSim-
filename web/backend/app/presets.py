"""Ready-made cities and web-only scenarios, built ONLY from the engine's public operations.

Everything here calls the same methods a user can call (add a vehicle, tick, close a road,
run until all arrive); nothing changes how the engine behaves. The texts of the web
scenarios live here in English and Arabic, because the original program has no text for
them.
"""

from __future__ import annotations

import random

from . import engine
from .simulation import Simulation

# ----- texts -----------------------------------------------------------------------------------------

TEXTS = {
    "web.closure": {"en": "Road closure: watch the traffic find a new way",
                    "ar": "إغلاق طريق: شاهد المرور يجد طريقًا جديدًا"},
    "web.closure.s1": {"en": "Twelve vehicles cross a 5 × 4 city. Each one follows its Dijkstra route.",
                       "ar": "اثنتا عشرة مركبة تعبر مدينة 5 × 4. كل مركبة تتبع مسارها حسب خوارزمية دايكسترا."},
    "web.closure.s2": {"en": "Three minutes later the traffic is spread over the planned routes.",
                       "ar": "بعد ثلاث دقائق تتوزع المركبات على مساراتها المخططة."},
    "web.closure.s3": {"en": "Roadworks close the street that most planned routes use. The engine replans every route.",
                       "ar": "أعمال طرق تغلق الشارع الذي تستخدمه أكثر المسارات. المحرك يعيد تخطيط كل المسارات."},
    "web.closure.s4": {"en": "Four more minutes: the vehicles drive around the closed road.",
                       "ar": "أربع دقائق أخرى: المركبات تلتف حول الطريق المغلق."},
    "web.closure.s5": {"en": "Run until every vehicle has arrived.",
                       "ar": "التشغيل حتى تصل كل المركبات."},
    "web.emergency": {"en": "Emergency response: an ambulance in heavy traffic",
                      "ar": "استجابة طارئة: سيارة إسعاف وسط ازدحام"},
    "web.emergency.s1": {"en": "Fourteen cars head into the centre of a 5 × 5 city.",
                         "ar": "أربع عشرة سيارة تتجه إلى وسط مدينة 5 × 5."},
    "web.emergency.s2": {"en": "Two minutes: queues form at the central lights.",
                         "ar": "دقيقتان: تتكون طوابير عند الإشارات الوسطى."},
    "web.emergency.s3": {"en": "An ambulance enters at (0,0), heading for (4,4).",
                         "ar": "سيارة إسعاف تدخل من (0,0) متجهة إلى (4,4)."},
    "web.emergency.s4": {"en": "Priority rule: it goes to the front of each queue and may pass red lights.",
                         "ar": "قاعدة الأولوية: تتقدم إلى أول كل طابور ويمكنها عبور الإشارة الحمراء."},
    "web.emergency.s5": {"en": "Run until all arrive and compare the ambulance with the others.",
                         "ar": "التشغيل حتى يصل الجميع ومقارنة سيارة الإسعاف بالبقية."},
    "web.rush": {"en": "City rush hour: queues and congestion build up",
                 "ar": "ساعة الذروة في المدينة: الطوابير والازدحام يتراكمان"},
    "web.rush.s1": {"en": "Thirty-six vehicles enter a 6 × 6 city from the north and west edges.",
                    "ar": "ست وثلاثون مركبة تدخل مدينة 6 × 6 من الحافتين الشمالية والغربية."},
    "web.rush.s2": {"en": "Five minutes: the lights release only their flow per minute, so queues grow.",
                    "ar": "خمس دقائق: كل إشارة تمرر تدفقها في الدقيقة فقط، فتطول الطوابير."},
    "web.rush.s3": {"en": "Five more minutes: the busiest streets fill up.",
                    "ar": "خمس دقائق أخرى: أكثر الشوارع ازدحامًا تمتلئ."},
    "web.rush.s4": {"en": "Run until every vehicle has arrived.",
                    "ar": "التشغيل حتى تصل كل المركبات."},
    "web.closed_road": {"en": "Closed {road}. {count} route(s) changed.",
                        "ar": "تم إغلاق {road}. تغيّر {count} من المسارات."},
    "web.note": {"en": "This scenario runs in its own {w} × {h} city built through the engine; your simulation is not changed.",
                 "ar": "يعمل هذا السيناريو في مدينة خاصة به ({w} × {h}) مبنية عبر المحرك؛ لن تتغير محاكاتك."},
    "web.result": {"en": "All arrived at minute {minute}. Average trip {avg} min. {extra}",
                   "ar": "وصل الجميع في الدقيقة {minute}. متوسط الرحلة {avg} دقيقة. {extra}"},
    "web.ambulance_vs": {"en": "Ambulance: {amb} min; slowest car: {slow} min.",
                         "ar": "سيارة الإسعاف: {amb} دقيقة؛ أبطأ سيارة: {slow} دقيقة."},
}


def text(key: str, lang: str, **values) -> str:
    """A web text, or the original engine text for the same key."""
    if key in TEXTS:
        template = TEXTS[key][lang]
    else:
        template = engine.texts_module.TEXTS[key][lang]
    return template.format(**values) if values else template


# ----- helpers ---------------------------------------------------------------------------------------

def busiest_road(city):
    """The road (both directions) on the most remaining planned routes, from the engine state."""
    counts: dict[tuple, int] = {}
    for vehicle in city.active_vehicles():
        here = vehicle.street.end if vehicle.street is not None else vehicle.current_position
        path = [here] + list(vehicle.planned_path)
        for a, b in zip(path, path[1:]):
            key = tuple(sorted((a, b)))
            counts[key] = counts.get(key, 0) + 1
    if not counts:
        return None
    # Prefer an inner road: closing an edge road rarely shows rerouting.
    def score(item):
        (a, b), n = item
        inner = all(0 < p[0] < city.width - 1 and 0 < p[1] < city.height - 1 for p in (a, b))
        return (inner and n >= 2, n, -a[0], -a[1])
    return max(counts.items(), key=score)[0]


def add_all(sim: Simulation, vehicles):
    for name, start, dest, priority in vehicles:
        sim.add_vehicle(name, start, dest, priority)


def spawn(sim: Simulation, count: int, priority_share: float = 0.06, seed: int | None = None):
    """Add up to `count` random vehicles through the normal add-vehicle path.

    A vehicle is skipped when the engine refuses it (for example a full queue). Returns the
    names that were added.
    """
    rng = getattr(sim, "rng", None)
    if rng is None or seed is not None:
        rng = sim.rng = random.Random(seed if seed is not None else 7)
    serial = getattr(sim, "spawn_serial", 0)
    city = sim.city
    added = []
    attempts = 0
    while len(added) < count and attempts < count * 6:
        attempts += 1
        start = (rng.randrange(city.width), rng.randrange(city.height))
        dest = (rng.randrange(city.width), rng.randrange(city.height))
        if abs(start[0] - dest[0]) + abs(start[1] - dest[1]) < max(2, (city.width + city.height) // 3):
            continue
        priority = rng.random() < priority_share
        serial += 1
        name = f"{'A' if priority else 'C'}{serial}"
        while name in city.vehicles:
            serial += 1
            name = f"{'A' if priority else 'C'}{serial}"
        try:
            sim.add_vehicle(name, start, dest, priority)
        except ValueError:
            continue
        added.append(name)
    sim.spawn_serial = serial
    return added


# ----- the showcase city (landing page, presentation and first visit) -------------------------------

def build_showcase(sim: Simulation):
    """A 7 x 5 city already in motion: 18 vehicles and one ambulance."""
    sim.new_city(7, 5, log=False)
    spawn(sim, 18, priority_share=0.0, seed=11)
    sim.add_vehicle("A1", (0, 4), (6, 0), True)
    sim.tick(2)


# ----- web scenarios (steps are (text key, action); actions return output lines) ---------------------

def scenario_closure(sim: Simulation):
    city_size = (5, 4)
    state = {}

    def s1():
        sim.new_city(*city_size, log=False)
        cars = []
        for i, y in enumerate((1, 2, 1, 2, 1, 2)):
            cars.append((f"E{i + 1}", (0, y), (4, (y + i) % 4), False))
        for i, x in enumerate((1, 2, 3, 2, 1, 3)):
            cars.append((f"S{i + 1}", (x, 0), ((x + 2) % 5, 3), False))
        add_all(sim, cars)
        return []

    def s2():
        sim.tick(3)
        return []

    def s3():
        road = busiest_road(sim.city)
        if road is None:
            return []
        state["road"] = road
        messages = sim.set_roadworks(road[0], road[1], True)
        label = f"{engine.format_position(road[0])} <-> {engine.format_position(road[1])}"
        return [("web.closed_road", {"road": label, "count": len(messages)})] + list(messages)

    def s4():
        sim.tick(4)
        return []

    def s5():
        sim.run_until_arrived(100)
        return [result_line(sim)]

    return [("web.closure.s1", s1), ("web.closure.s2", s2), ("web.closure.s3", s3),
            ("web.closure.s4", s4), ("web.closure.s5", s5)]


def scenario_emergency(sim: Simulation):
    def s1():
        sim.new_city(5, 5, log=False)
        cars = []
        edges = [(0, 1), (0, 2), (0, 3), (4, 1), (4, 2), (4, 3), (1, 0), (2, 0), (3, 0),
                 (1, 4), (2, 4), (3, 4), (0, 2), (2, 0)]
        for i, start in enumerate(edges):
            dest = (4 - start[0], 4 - start[1]) if start != (2, 2) else (0, 0)
            cars.append((f"Car{i + 1}", start, dest, False))
        add_all(sim, cars)
        return []

    def s2():
        sim.tick(2)
        return []

    def s3():
        sim.add_vehicle("Ambulance", (0, 0), (4, 4), True)
        return []

    def s4():
        sim.tick(3)
        return []

    def s5():
        sim.run_until_arrived(100)
        cars = [v for v in sim.city.vehicles.values() if not v.priority]
        amb = sim.city.vehicles.get("Ambulance")
        extra = ("web.ambulance_vs", {"amb": amb.travel_time if amb else "-",
                                      "slow": max((v.travel_time for v in cars), default=0)})
        return [result_line(sim, extra)]

    return [("web.emergency.s1", s1), ("web.emergency.s2", s2), ("web.emergency.s3", s3),
            ("web.emergency.s4", s4), ("web.emergency.s5", s5)]


def scenario_rush(sim: Simulation):
    def s1():
        sim.new_city(6, 6, log=False)
        cars = []
        n = 0
        for y in range(6):
            for k in range(3):
                n += 1
                cars.append((f"W{n}", (0, y), (5, (y + 2 * k) % 6), False))
        for x in range(6):
            for k in range(3):
                n += 1
                cars.append((f"N{n}", (x, 0), ((x + 2 * k + 1) % 6, 5), False))
        added = 0
        for car in cars:
            try:
                sim.add_vehicle(*car)
                added += 1
            except ValueError:
                pass
        return []

    def s2():
        sim.tick(5)
        return []

    def s3():
        sim.tick(5)
        return []

    def s4():
        sim.run_until_arrived(100)
        return [result_line(sim)]

    return [("web.rush.s1", s1), ("web.rush.s2", s2), ("web.rush.s3", s3), ("web.rush.s4", s4)]


def result_line(sim: Simulation, extra=None):
    arrived = sim.city.arrived_vehicles()
    avg = round(sum(v.travel_time for v in arrived) / len(arrived), 1) if arrived else "-"
    return ("web.result", {"minute": sim.city.minute, "avg": avg, "extra": extra or ""})


def render_line(line, lang: str) -> str:
    """Output lines are engine messages or (web key, values) pairs."""
    if isinstance(line, tuple):
        key, values = line
        rendered = {k: render_line(v, lang) if isinstance(v, tuple) else v for k, v in values.items()}
        return text(key, lang, **rendered)
    return engine.render(line, lang)


WEB_SCENARIOS = {
    "road_closure": {"title": "web.closure", "steps": scenario_closure, "size": (5, 4)},
    "emergency": {"title": "web.emergency", "steps": scenario_emergency, "size": (5, 5)},
    "city_rush": {"title": "web.rush", "steps": scenario_rush, "size": (6, 6)},
}
