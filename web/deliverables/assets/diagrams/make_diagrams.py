"""Draw the project diagrams as SVG (source of truth) from the real class and module structure.
PNG copies are rendered with headless Chrome by render.sh. Run: python make_diagrams.py"""
import os
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
INK, MUTED, LINE, BLUE, ORANGE, GREEN, RED, AMBER = "#0B1020", "#5B6072", "#9AA0B4", "#2F54EB", "#E8590C", "#12A150", "#D92D20", "#F5A524"
FONT = "font-family='Inter, Segoe UI, Arial, sans-serif'"
MONO = "font-family='Consolas, IBM Plex Mono, monospace'"


class Svg:
    def __init__(self, w, h, title):
        self.w, self.h, self.items = w, h, []
        self.items.append(f"<rect width='{w}' height='{h}' fill='#FFFFFF'/>")
        self.text(24, 34, title, 18, INK, weight=700)

    def text(self, x, y, s, size=12, fill=INK, weight=400, anchor="start", mono=False):
        self.items.append(f"<text x='{x}' y='{y}' {MONO if mono else FONT} font-size='{size}' "
                          f"font-weight='{weight}' fill='{fill}' text-anchor='{anchor}'>{escape(s)}</text>")

    def box(self, x, y, w, h, fill="#F6F7FB", stroke=LINE, r=8, dash=False):
        d = " stroke-dasharray='5 4'" if dash else ""
        self.items.append(f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='{r}' fill='{fill}' stroke='{stroke}' stroke-width='1.4'{d}/>")

    def arrow(self, x1, y1, x2, y2, color=INK, label=None, dash=False, head="arrow", lx=None, ly=None):
        d = " stroke-dasharray='6 4'" if dash else ""
        self.items.append(f"<line x1='{x1}' y1='{y1}' x2='{x2}' y2='{y2}' stroke='{color}' stroke-width='1.5'{d} marker-end='url(#{head})'/>")
        if label:
            self.text(lx if lx is not None else (x1 + x2) / 2 + 6, ly if ly is not None else (y1 + y2) / 2 - 6, label, 11, MUTED)

    def cls(self, x, y, w, name, attrs, methods, stereo=None, fill="#FFFFFF"):
        h = 30 + 16 * len(attrs) + 16 * len(methods) + 16 + (14 if stereo else 0)
        self.box(x, y, w, h, fill=fill, stroke=INK, r=4)
        yy = y + 18
        if stereo:
            self.text(x + w / 2, yy, f"«{stereo}»", 10, MUTED, anchor="middle"); yy += 14
        self.text(x + w / 2, yy + 2, name, 13, INK, 700, "middle")
        yy += 12
        self.items.append(f"<line x1='{x}' y1='{yy}' x2='{x + w}' y2='{yy}' stroke='{INK}'/>")
        yy += 16
        for a in attrs:
            self.text(x + 8, yy, a, 11, INK, mono=True); yy += 16
        self.items.append(f"<line x1='{x}' y1='{yy - 10}' x2='{x + w}' y2='{yy - 10}' stroke='{INK}'/>")
        yy += 6
        for m in methods:
            self.text(x + 8, yy, m, 11, BLUE, mono=True); yy += 16
        return h

    def save(self, name):
        defs = (f"<defs><marker id='arrow' viewBox='0 0 10 10' refX='9' refY='5' markerWidth='8' markerHeight='8' orient='auto-start-reverse'>"
                f"<path d='M0,0 L10,5 L0,10 z' fill='{INK}'/></marker>"
                f"<marker id='diamond' viewBox='0 0 14 10' refX='13' refY='5' markerWidth='14' markerHeight='10' orient='auto-start-reverse'>"
                f"<path d='M0,5 L7,0 L14,5 L7,10 z' fill='{INK}'/></marker>"
                f"<marker id='odiamond' viewBox='0 0 14 10' refX='13' refY='5' markerWidth='14' markerHeight='10' orient='auto-start-reverse'>"
                f"<path d='M0,5 L7,0 L14,5 L7,10 z' fill='#FFFFFF' stroke='{INK}'/></marker>"
                f"<marker id='open' viewBox='0 0 10 10' refX='9' refY='5' markerWidth='8' markerHeight='8' orient='auto-start-reverse'>"
                f"<path d='M0,0 L10,5 L0,10' fill='none' stroke='{INK}'/></marker></defs>")
        svg = f"<svg xmlns='http://www.w3.org/2000/svg' width='{self.w}' height='{self.h}' viewBox='0 0 {self.w} {self.h}'>{defs}{''.join(self.items)}</svg>"
        with open(os.path.join(HERE, name + ".svg"), "w", encoding="utf-8") as f:
            f.write(svg)


# 1. UML class diagram of the original engine -------------------------------------------------
s = Svg(1180, 760, "Figure 1 — UML class diagram of the original TrafficSim engine (TrafficSim/*.py)")
s.cls(40, 70, 330, "City", ["width, height: int", "minute: int", "crossroads: dict[(x,y), Crossroad]",
      "streets: dict[(a,b), Street]", "vehicles: dict[str, Vehicle]", "events: list[str]"],
      ["add_vehicle(name, start, dest, priority)", "set_roadworks(a, b, closed)", "set_street(a, b, time, cap)",
       "set_light(pos, side, flow, qcap)", "plan_route(vehicle, pos): bool", "replan_all_routes()", "tick(): list[str]",
       "neighbours(pos)", "active_vehicles()"], "city.py")
s.cls(440, 70, 300, "Crossroad", ["position: (x, y)", "lights: dict[Side, TrafficLight]", "streets_out: dict[Side, Street]"],
      ["add_vehicle(side, vehicle): bool", "tick()", "release_vehicles(city)", "_release_from_light(...)", "_choose_street(v, city)"], "crossroad.py")
s.cls(810, 70, 330, "TrafficLight", ["state: LightState", "flow_per_minute = 2", "queue_capacity = 50", "minutes_in_state: int",
      "durations: G 3, Y 1, R 5", "queue: list[Vehicle]"], ["tick()", "release_limit(): int", "add_to_queue(v): bool", "is_queue_full()"], "traffic_light.py")
s.cls(440, 380, 300, "Street", ["start, end: (x, y)", "travel_time = 1", "capacity = 100", "closed: bool", "vehicles: list[VehicleOnStreet]"],
      ["enter(v): bool", "advance()", "first_finished_vehicle()", "remove_first()", "can_enter(), is_full()"], "street.py")
s.cls(810, 420, 330, "Vehicle", ["name: str", "start, destination: (x, y)", "priority: bool", "route, planned_path: list",
      "travel/driving/waiting_time: int", "arrived: bool", "street: Street | None"], ["tick(driving)", "next_stop()", "add_hop(pos)"], "vehicle.py · @dataclass")
s.cls(440, 650, 300, "VehicleOnStreet", ["vehicle: Vehicle", "minutes_left: int"], [], "street.py · @dataclass")
s.cls(40, 470, 330, "find_shortest_path(city, start, goal)", ["heap of (distance, position)", "visited set, previous map"],
      ["→ (path: list, minutes) or ([], None)"], "shortest_path.py · function")
s.cls(40, 640, 150, "Side", ["NORTH EAST", "SOUTH WEST"], [], "enum · side.py")
s.cls(220, 640, 150, "LightState", ["GREEN YELLOW", "RED"], [], "enum")
# associations (diamond = composition)
s.arrow(440, 110, 370, 110, head="diamond"); s.text(378, 102, "1..*", 11, MUTED)
s.arrow(810, 110, 740, 110, head="diamond"); s.text(748, 102, "4", 11, MUTED)
s.arrow(205, 362, 205, 470, dash=True, head="open", label="plan_route uses", lx=212, ly=420)
s.arrow(590, 258, 590, 380, head="open", label="streets_out (0..4)", lx=598, ly=368)
s.arrow(440, 470, 368, 366, head="diamond"); s.text(378, 448, "2 per road", 11, MUTED)
s.arrow(975, 420, 975, 276, head="odiamond", label="queue 0..50", lx=982, ly=410)
s.arrow(590, 650, 590, 578, head="diamond", label="0..capacity", lx=598, ly=620)
s.arrow(740, 690, 810, 600, head="open", label="vehicle", lx=752, ly=652)
s.items.append(f"<polyline points='370,330 1160,330 1160,520 1146,520' fill='none' stroke='{INK}' stroke-width='1.5' marker-end='url(#open)'/>")
s.items.append(f"<path d='M370,330 l12,-5 l12,5 l-12,5 z' fill='{INK}'/>")
s.text(640, 322, "vehicles: register of every vehicle ever added (0..*)", 11, MUTED)
s.save("fig1-uml-engine")

# 2. System architecture --------------------------------------------------------------------
s = Svg(1180, 620, "Figure 2 — System architecture: original engine, web backend, browser clients")
s.box(30, 70, 300, 500, fill="#F3F5FF", stroke=BLUE)
s.text(46, 96, "Browsers (laptop, phones)", 14, BLUE, 700)
for i, (t1, t2) in enumerate([("React 19 + TypeScript", "Vite build, Tailwind 4"), ("zustand store", "world: live | user | demo"),
                              ("React Three Fiber city", "three.js, drei; Lite 2D fallback"),
                              ("LiveClient (WebSocket)", "reconnect, resend, ignore old versions"), ("REST client", "private sandbox, scenarios")]):
    s.box(50, 116 + i * 88, 260, 72, fill="#FFFFFF")
    s.text(64, 144 + i * 88, t1, 13, INK, 700); s.text(64, 164 + i * 88, t2, 11, MUTED)
s.box(400, 70, 120, 500, fill="#FFF7F0", stroke=ORANGE)
s.text(460, 96, "Railway edge", 13, ORANGE, 700, "middle")
for i, t1 in enumerate(["HTTPS / WSS", "TLS (Let's Encrypt)", "*.up.railway.app", "health check", "/api/health"]):
    s.text(460, 140 + i * 22, t1, 11, INK, anchor="middle")
s.box(590, 70, 330, 500, fill="#F6F7FB", stroke=INK)
s.text(606, 96, "FastAPI process (1 replica, 1 worker)", 14, INK, 700)
for i, (t1, t2) in enumerate([("main.py", "REST routes, static files, lifespan"), ("live.py · LiveRoom", "WebSocket, clock task, permissions, limits"),
                              ("simulation.py · Simulation", "one City + history + version"), ("engine.py", "imports the original modules, ENGINE_LOCK"),
                              ("validation.py / presets.py / scenarios.py", "input checks, showcase city, demos")]):
    s.box(610, 116 + i * 88, 290, 72, fill="#FFFFFF")
    s.text(624, 144 + i * 88, t1, 13, INK, 700); s.text(624, 164 + i * 88, t2, 11, MUTED)
s.box(990, 70, 165, 500, fill="#EFFAF3", stroke=GREEN)
s.text(1072, 96, "Original engine", 13, GREEN, 700, "middle")
s.text(1072, 114, "TrafficSim/ (unchanged)", 11, MUTED, anchor="middle")
for i, t1 in enumerate(["city.py", "crossroad.py", "traffic_light.py", "street.py", "vehicle.py", "shortest_path.py", "side.py", "texts.py", "commands.py · menu.py"]):
    s.box(1005, 130 + i * 46, 135, 34, fill="#FFFFFF"); s.text(1072, 152 + i * 46, t1, 11, INK, anchor="middle", mono=True)
s.arrow(310, 380, 400, 380, BLUE, "intents (JSON)", lx=318, ly=372)
s.arrow(400, 410, 310, 410, BLUE, "state, version", lx=318, ly=428)
s.arrow(310, 470, 400, 470, INK, "REST", lx=330, ly=462)
s.arrow(520, 390, 610, 230, ORANGE); s.arrow(520, 470, 610, 150, ORANGE)
s.arrow(900, 330, 1005, 330, GREEN, "import, call", lx=912, ly=322)
s.text(30, 600, "Only the server's clock task advances the shared city; browsers send requests and draw the state they receive.", 12, MUTED)
s.save("fig2-architecture")

# 3. Traffic light state machine ------------------------------------------------------------
s = Svg(900, 400, "Figure 3 — Traffic light state machine (traffic_light.py)")
for (x, label, col, d) in [(110, "GREEN", GREEN, "3 min · releases flow"), (390, "YELLOW", AMBER, "1 min · releases flow // 2"), (670, "RED", RED, "5 min · releases 0")]:
    s.items.append(f"<circle cx='{x + 60}' cy='190' r='70' fill='#FFFFFF' stroke='{col}' stroke-width='4'/>")
    s.text(x + 60, 186, label, 16, col, 700, "middle"); s.text(x + 60, 206, d.split(' · ')[0], 12, INK, anchor="middle")
    s.text(x + 60, 296, d.split(' · ')[1], 12, MUTED, anchor="middle")
s.arrow(240, 190, 380, 190, label="time up", lx=280, ly=180)
s.arrow(520, 190, 660, 190, label="time up", lx=560, ly=180)
s.items.append(f"<path d='M730,120 C700,40 230,40 180,118' fill='none' stroke='{INK}' stroke-width='1.5' marker-end='url(#arrow)'/>")
s.text(455, 58, "time up (minutes_in_state > duration → next state, counter = 1)", 12, MUTED, anchor="middle")
s.text(40, 350, "North/South start GREEN at 0; East/West start RED at minute 1 of 5 → they turn green at minute 5.", 12, INK)
s.text(40, 372, "Priority vehicles may pass on any colour if the next street has room. Cycle = 9 minutes, with one all-red minute.", 12, INK)
s.save("fig3-light-state-machine")

# 4. One tick (activity) --------------------------------------------------------------------
s = Svg(900, 560, "Figure 4 — One simulated minute: City.tick() (city.py:205-224)")
steps = [("minute += 1, clear events", "city.py:207-208"),
         ("0. every vehicle counts the minute as driving or waiting", "vehicle.tick(driving=…)"),
         ("1. every crossroad ticks its 4 lights", "Crossroad.tick → TrafficLight.tick"),
         ("2. every street advances; finished vehicles arrive or join the next light", "_advance_street; full queue → wait on street"),
         ("3. every crossroad releases vehicles from the front of each queue", "slots: G=flow, Y=flow//2, R=0; priority passes"),
         ("return events", "")]
for i, (a, b) in enumerate(steps):
    y = 70 + i * 78
    s.box(170, y, 560, 56, fill="#FFFFFF" if i not in (0, 5) else "#F3F5FF", stroke=INK if i not in (0, 5) else BLUE, r=10)
    s.text(450, y + 25, a, 13, INK, 700, "middle"); s.text(450, y + 44, b, 11, MUTED, anchor="middle", mono=True)
    if i < len(steps) - 1:
        s.arrow(450, y + 56, 450, y + 78)
s.save("fig4-tick")

# 5. Live synchronisation (sequence) --------------------------------------------------------
s = Svg(1100, 640, "Figure 5 — Live city: one guest adds a vehicle, everyone sees it (live.py, live/client.ts)")
cols = [(130, "Guest phone"), (420, "LiveRoom (server)"), (700, "Original engine"), (960, "Other browsers")]
for x, n in cols:
    s.box(x - 80, 60, 160, 40, fill="#F3F5FF", stroke=BLUE); s.text(x, 85, n, 13, INK, 700, "middle")
    s.items.append(f"<line x1='{x}' y1='100' x2='{x}' y2='610' stroke='{LINE}' stroke-dasharray='4 4'/>")
msgs = [(130, 420, 140, "action {id, add_vehicle, start, destination}"),
        (420, 420, 180, "dedupe client:id · guest limits · validate"),
        (420, 700, 220, "City.add_vehicle(...) under ENGINE_LOCK"),
        (700, 420, 260, "vehicle (route planned by Dijkstra)"),
        (420, 130, 300, "ack {id, ok, result, version}"),
        (420, 960, 340, "feed {item}  +  state {version, snapshot}"),
        (420, 130, 380, "state {version, snapshot}"),
        (420, 420, 440, "clock task: every 1/speed s"),
        (420, 700, 480, "City.tick()"),
        (420, 960, 520, "state (coalesced per client)"),
        (420, 130, 560, "state")]
for x1, x2, y, label in msgs:
    if x1 == x2:
        s.box(x1 - 150, y - 16, 300, 26, fill="#FFF7F0", stroke=ORANGE, r=6); s.text(x1, y + 2, label, 11, INK, anchor="middle")
    else:
        s.arrow(x1, y, x2, y, BLUE if x2 > x1 else INK)
        s.text((x1 + x2) / 2, y - 6, label, 11, INK, anchor="middle")
s.text(60, 630, "A browser drops any state whose version is lower than the last one it drew. Unanswered actions are resent with the same id after reconnecting.", 11, MUTED)
s.save("fig5-live-sequence")
print("svg written")
