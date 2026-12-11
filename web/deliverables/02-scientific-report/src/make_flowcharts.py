"""Flowcharts and the worked-example grid of the report, drawn as SVG and rendered to PNG (2x) with
headless Chrome. Every box names the function (file:line) of the original TrafficSim engine it describes.

Run:  python web/deliverables/02-scientific-report/src/make_flowcharts.py
Writes figures/flow-*.svg/png and figures/grid-dijkstra.svg/png.
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
FIG = HERE.parent / "figures"
CHROME = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
ONLY = set(sys.argv[1:])   # optional: names of the charts to render

INK, MUTED, LINE = "#0B1020", "#5B6072", "#3A3F52"
BLUE, ORANGE, GREEN, RED, AMBER = "#2F54EB", "#E8590C", "#12A150", "#D92D20", "#F5A524"
FONT = "font-family='Segoe UI, Inter, Arial, sans-serif'"
MONO = "font-family='Consolas, monospace'"

STYLE = {  # kind -> (fill, stroke)
    "term": ("#EEF2FF", BLUE),
    "proc": ("#FFFFFF", INK),
    "dec": ("#FFF4EC", ORANGE),
    "io": ("#ECFDF3", GREEN),
    "end_bad": ("#FEF2F2", RED),
}


def screenshot(html, png, w, h):
    """Headless Chrome screenshot at 2x, with a fresh profile; retried if Chrome hangs."""
    for attempt in range(3):
        profile = tempfile.mkdtemp(prefix="trafficsim-report-chrome-")
        proc = subprocess.Popen([str(CHROME), "--headless=new", "--disable-gpu", "--hide-scrollbars",
                                 f"--user-data-dir={profile}", "--no-first-run", "--disable-extensions",
                                 "--force-device-scale-factor=2", f"--window-size={w},{h}",
                                 f"--screenshot={png}", html.as_uri()],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            proc.wait(timeout=40)
            return
        except subprocess.TimeoutExpired:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
    raise RuntimeError(f"Chrome did not render {png.name}")


class Node:
    def __init__(self, kind, cx, cy, w, h):
        self.kind, self.cx, self.cy, self.w, self.h = kind, cx, cy, w, h

    @property
    def t(self):
        return (self.cx, self.cy - self.h / 2)

    @property
    def b(self):
        return (self.cx, self.cy + self.h / 2)

    @property
    def l(self):
        return (self.cx - self.w / 2, self.cy)

    @property
    def r(self):
        return (self.cx + self.w / 2, self.cy)


class Chart:
    def __init__(self, w, h, fs=13):
        self.w, self.h, self.fs, self.items = w, h, fs, []

    def text(self, x, y, s, size=None, fill=INK, weight=400, anchor="middle", mono=False, italic=False):
        st = " font-style='italic'" if italic else ""
        self.items.append(f"<text x='{x:.1f}' y='{y:.1f}' {MONO if mono else FONT} font-size='{size or self.fs}' "
                          f"font-weight='{weight}' fill='{fill}' text-anchor='{anchor}'{st}>{escape(s)}</text>")

    def node(self, kind, cx, cy, w, text, code=None, h=None):
        lines = text.split("\n")
        lh = self.fs * 1.25
        need = lh * len(lines) + (self.fs * 1.1 if code else 0) + 16
        if kind == "dec":
            need = need * 1.55
        h = h or need
        fill, stroke = STYLE[kind]
        x, y = cx - w / 2, cy - h / 2
        if kind in ("term", "end_bad"):
            self.items.append(f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='{h / 2}' fill='{fill}' stroke='{stroke}' stroke-width='1.8'/>")
        elif kind == "proc":
            self.items.append(f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='5' fill='{fill}' stroke='{stroke}' stroke-width='1.5'/>")
        elif kind == "io":
            k = 12
            self.items.append(f"<polygon points='{x + k},{y} {x + w},{y} {x + w - k},{y + h} {x},{y + h}' fill='{fill}' stroke='{stroke}' stroke-width='1.6'/>")
        elif kind == "dec":
            self.items.append(f"<polygon points='{cx},{y} {x + w},{cy} {cx},{y + h} {x},{cy}' fill='{fill}' stroke='{stroke}' stroke-width='1.6'/>")
        total = lh * len(lines) + (self.fs * 1.1 if code else 0)
        yy = cy - total / 2 + self.fs * 0.95
        for ln in lines:
            self.text(cx, yy, ln, weight=600 if kind in ("term", "end_bad") else 400)
            yy += lh
        if code:
            self.text(cx, yy - lh + self.fs * 1.15 + 2, code, self.fs - 2.5, MUTED, mono=True)
        return Node(kind, cx, cy, w, h)

    def edge(self, *pts, label=None, at=None, anchor="start", color=LINE, arrow=True):
        d = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        mk = " marker-end='url(#ah)'" if arrow else ""
        self.items.append(f"<polyline points='{d}' fill='none' stroke='{color}' stroke-width='1.5'{mk}/>")
        if label:
            if at is None:
                (x1, y1), (x2, y2) = pts[0], pts[1]
                at = ((x1 + x2) / 2 + 5, (y1 + y2) / 2 - 4)
            self.text(at[0], at[1], label, self.fs - 1.5, MUTED, 600, anchor)

    def note(self, x, y, s, anchor="start", size=None):
        self.text(x, y, s, size or self.fs - 2, MUTED, anchor=anchor, italic=True)

    def save(self, name):
        defs = (f"<defs><marker id='ah' viewBox='0 0 10 10' refX='9' refY='5' markerWidth='7' markerHeight='7' "
                f"orient='auto-start-reverse'><path d='M0,0 L10,5 L0,10 z' fill='{LINE}'/></marker></defs>")
        svg = (f"<svg xmlns='http://www.w3.org/2000/svg' width='{self.w}' height='{self.h}' viewBox='0 0 {self.w} {self.h}'>"
               f"{defs}<rect width='{self.w}' height='{self.h}' fill='#FFFFFF'/>{''.join(self.items)}</svg>")
        svg_path = FIG / f"{name}.svg"
        svg_path.write_text(svg, encoding="utf-8")
        html = FIG / f"_{name}.html"
        html.write_text(f"<html><body style='margin:0'>{svg}</body></html>", encoding="utf-8")
        if ONLY and name not in ONLY:
            html.unlink()
            return
        screenshot(html, FIG / (name + ".png"), self.w, self.h)
        html.unlink()
        print(name, self.w, "x", self.h)


# ================================================================================================
# 1. Program start, main menu and command mode  (main.py, menu.py, commands.py)
# ================================================================================================
c = Chart(790, 690)
X, K = 190, 540
s = c.node("term", X, 30, 320, "python main.py [W H] [--lang] [--commands]")
p1 = c.node("proc", X, 100, 300, "read the arguments, build City(W, H)\n(default 3 × 3)", "main.py:356-368")
d1 = c.node("dec", X, 190, 190, "--lang given?")
io1 = c.node("io", X, 275, 300, "ask: 1 = Arabic, 2 = English", "menu.choose_language")
d2 = c.node("dec", X, 365, 190, "--commands?")
io2 = c.node("io", X, 462, 300, "print the status header and\nthe main menu (1–10, 0 = Exit)", "MenuApp.run · menu.py:122")
d3 = c.node("dec", X, 562, 150, "choice?")
e1 = c.node("term", X, 655, 130, "Goodbye")
a1 = c.node("proc", 560, 470, 280, "run the chosen action (1–9);\n10 = advanced command mode", "empty answer → Cancelled")
c.edge(s.b, p1.t)
c.edge(p1.b, d1.t)
c.edge(d1.b, io1.t, label="no")
c.edge(d1.r, (355, 190), (355, 320), (X, 320), label="yes", at=(300, 183))
c.edge(io1.b, (X, 320), d2.t)
c.edge(d2.b, io2.t, label="no")
c.edge(io2.b, d3.t)
c.edge(d3.b, e1.t, label="0")
c.edge(d3.r, (560, 562), a1.b, label="1–10", at=(300, 555))
c.edge(a1.l, (340, 470), label="back", at=(372, 488))
# command mode
k1 = c.node("io", K, 150, 240, "read a line “> …”", "commands.command_mode")
k2 = c.node("dec", K, 245, 200, "exit or menu?")
k3 = c.node("proc", K, 345, 240, "COMMANDS[word](city, args)\nValueError → “Error: …”", "commands.run_command")
c.edge(d2.r, (378, 365), (378, 150), k1.l, label="yes", at=(300, 358))
c.edge(k1.b, k2.t)
c.edge(k2.b, k3.t, label="neither")
c.edge(k3.r, (770, 345), (770, 150), k1.r, label="next line", at=(668, 338))
c.edge(k2.l, (400, 245), (400, 440), (330, 440), label="menu", at=(404, 238))
c.edge(k2.r, (688, 245), label="exit", at=(650, 238))
c.text(692, 250, "Goodbye", c.fs, INK, 600, "start")
c.save("flow-program")

# ================================================================================================
# 2. Adding a vehicle and inserting it into a queue (city.py:116-150, traffic_light.py:60-72)
# ================================================================================================
c = Chart(480, 760, fs=13)
X = 190
s = c.node("term", X, 30, 300, "add_vehicle(name, start, dest, priority)")
d1 = c.node("dec", X, 112, 230, "name empty or used,\nposition outside?")
bad1 = c.node("end_bad", 395, 112, 130, "ValueError")
d2 = c.node("dec", X, 212, 200, "start = dest?")
arr = c.node("term", 395, 212, 130, "arrived at once")
p1 = c.node("proc", X, 296, 300, "plan_route: Dijkstra start → dest;\nfirst target = next stop on the route", "city.py:137-138")
p2 = c.node("proc", X, 372, 300, "entry side = OPPOSITE of the first move\n(drive East → wait at the West light)", "city.py:152-155")
d3 = c.node("dec", X, 462, 200, "queue full?")
bad2 = c.node("end_bad", 395, 462, 130, "ValueError")
d4 = c.node("dec", X, 560, 180, "priority?")
pa = c.node("proc", 80, 650, 150, "queue.insert(0, v)\nFRONT of the queue")
pb = c.node("proc", 300, 650, 150, "queue.append(v)\nBACK of the queue")
e = c.node("term", X, 728, 300, "status “waiting at …”, add to register")
c.edge(s.b, d1.t)
c.edge(d1.r, bad1.l, label="yes", at=(312, 105))
c.edge(d1.b, d2.t, label="no")
c.edge(d2.r, arr.l, label="yes", at=(298, 205))
c.edge(d2.b, p1.t, label="no")
c.edge(p1.b, p2.t)
c.edge(p2.b, d3.t)
c.edge(d3.r, bad2.l, label="yes", at=(298, 455))
c.edge(d3.b, d4.t, label="no")
c.edge(d4.l, (80, 560), pa.t, label="yes", at=(88, 552))
c.edge(d4.r, (300, 560), pb.t, label="no", at=(284, 552))
c.edge(pa.b, (80, 700), (X - 20, 700), (X - 20, e.t[1]))
c.edge(pb.b, (300, 700), (X + 20, 700), (X + 20, e.t[1]))
c.save("flow-add-vehicle")

# ================================================================================================
# 3. Releasing vehicles from one light (crossroad.py:64-91) - step 3 of a tick
# ================================================================================================
c = Chart(480, 780, fs=13)
X = 200
s = c.node("term", X, 30, 330, "slots = release_limit()\nGreen: flow · Yellow: flow // 2 · Red: 0")
d1 = c.node("dec", X, 122, 190, "queue empty?")
stop = c.node("term", 400, 122, 110, "done")
p1 = c.node("proc", X, 200, 230, "v = vehicle at the FRONT")
d2 = c.node("dec", X, 286, 230, "slots = 0 and\nv is regular?")
stop2 = c.node("term", 400, 286, 120, "no slot: stop")
d3 = c.node("dec", X, 392, 240, "open street to the next\nstop? (replan if closed)")
stop3 = c.node("end_bad", 400, 392, 120, "queue waits")
d4 = c.node("dec", X, 494, 190, "street full?")
stop4 = c.node("end_bad", 400, 494, 120, "queue waits")
p2 = c.node("proc", X, 578, 270, "pop v, street.enter(v),\nplanned_path.pop(0)")
d5 = c.node("dec", X, 664, 150, "slots > 0?")
pa = c.node("proc", 66, 730, 110, "slots −= 1")
pb = c.node("proc", 330, 730, 230, "log “priority passed the\n{colour} light”")
c.edge(s.b, d1.t)
c.edge(d1.r, stop.l, label="yes", at=(302, 115))
c.edge(d1.b, p1.t, label="no")
c.edge(p1.b, d2.t)
c.edge(d2.r, stop2.l, label="yes", at=(320, 279))
c.edge(d2.b, d3.t, label="no")
c.edge(d3.r, stop3.l, label="no", at=(324, 385))
c.edge(d3.b, d4.t, label="yes")
c.edge(d4.r, stop4.l, label="yes", at=(298, 487))
c.edge(d4.b, p2.t, label="no")
c.edge(p2.b, d5.t)
c.edge(d5.l, (66, 664), pa.t, label="yes", at=(78, 656))
c.edge(d5.r, (330, 664), pb.t, label="no", at=(282, 656))
c.edge(pa.l, (10, 730), (10, 122), d1.l)
c.edge(pb.b, (330, 768), (10, 768), (10, 730), arrow=False)
c.note(16, 112, "next", "start")
c.save("flow-release")

# ================================================================================================
# 4. One tick = one simulated minute (city.py:205-264)
# ================================================================================================
c = Chart(830, 560, fs=13)
X = 210
s = c.node("term", X, 30, 220, "City.tick()")
p0 = c.node("proc", X, 92, 330, "minute += 1, events = []", "city.py:207-208")
p1 = c.node("proc", X, 170, 330, "0. every vehicle on its way counts the\nminute: driving (on a street) or waiting", "Vehicle.tick · city.py:209-210")
p2 = c.node("proc", X, 262, 330, "1. every light: minutes_in_state += 1;\nif > duration → next colour, counter = 1", "TrafficLight.tick · city.py:213-214")
p3 = c.node("proc", X, 354, 330, "2. every street: minutes_left −= 1 for\nits vehicles; handle finished vehicles →", "_advance_street · city.py:217-218")
p4 = c.node("proc", X, 446, 330, "3. every crossroad releases vehicles from\nthe front of its 4 queues (Fig. 3b)", "release_vehicles · city.py:221-222")
e = c.node("term", X, 520, 220, "return events")
for a, b in ((s, p0), (p0, p1), (p1, p2), (p2, p3), (p3, p4), (p4, e)):
    c.edge(a.b, b.t)
# detail of step 2
Y, R = 570, 765
top = c.node("term", Y, 36, 300, "no more: next street (then step 3)")
q1 = c.node("dec", Y, 130, 250, "front vehicle at the\nend of the street?")
q2 = c.node("dec", Y, 246, 230, "street end = its\ndestination?")
q3 = c.node("dec", Y, 366, 230, "next light’s queue\nhas room?")
r1 = c.node("proc", R, 246, 110, "arrived;\nlog event")
r2 = c.node("proc", Y, 462, 250, "join the queue on the arrival\nside (from West → West light)")
r3 = c.node("end_bad", R, 366, 120, "wait on street")
c.edge(p3.r, (420, 354), (420, 130), q1.l)
c.edge(q1.t, top.b, label="no")
c.edge(q1.b, q2.t, label="yes")
c.edge(q2.r, r1.l, label="yes", at=(687, 239))
c.edge(q2.b, q3.t, label="no")
c.edge(q3.r, r3.l, label="no", at=(687, 359))
c.edge(q3.b, r2.t, label="yes")
c.edge(r2.l, (433, 462), (433, 130), arrow=False)
c.edge(r1.t, (R, 130), q1.r)
c.note(R, 404, "vehicles behind", "middle")
c.note(R, 418, "cannot overtake", "middle")
c.save("flow-tick")

# ================================================================================================
# 5. Dijkstra (shortest_path.py:9-56)
# ================================================================================================
c = Chart(760, 730, fs=13)
X = 200
s = c.node("term", X, 30, 330, "find_shortest_path(city, start, goal)")
p0 = c.node("proc", X, 100, 360, "distances = {start: 0}, previous = {},\nvisited = ∅, heap = [(0, start)]", "shortest_path.py:15-23")
d1 = c.node("dec", X, 196, 170, "heap empty?")
p1 = c.node("proc", X, 276, 260, "(d, p) = heappop(heap)\n← the smallest d first")
d2 = c.node("dec", X, 362, 190, "p already\nvisited?")
p2 = c.node("proc", X, 440, 200, "visited.add(p)")
d3 = c.node("dec", X, 514, 160, "p = goal?")
d4 = c.node("dec", X, 616, 220, "another neighbour\nn of p?")
d6 = c.node("dec", 560, 196, 220, "goal in distances?")
r1 = c.node("end_bad", 560, 100, 190, "return ([], None)")
r2 = c.node("term", 560, 292, 300, "return (path, distances[goal])")
c.note(560, 330, "path: follow previous[] back from goal, reverse", "middle")
d5 = c.node("dec", 540, 616, 320, "street p→n open, and\nd + travel_time < distances[n]\n(or n not seen yet)?")
p4 = c.node("proc", 560, 450, 300, "distances[n] = d + travel_time\nprevious[n] = p\nheappush(heap, (distances[n], n))", "relaxation")
c.edge(s.b, p0.t)
c.edge(p0.b, d1.t)
c.edge(d1.b, p1.t, label="no")
c.edge(p1.b, d2.t)
c.edge(d2.b, p2.t, label="no")
c.edge(p2.b, d3.t)
c.edge(d3.b, d4.t, label="no")
c.edge(d1.r, d6.l, label="yes", at=(298, 189))
c.edge(d3.r, (370, 514), (370, 196), arrow=False, label="yes: break", at=(286, 507))
c.edge(d6.t, r1.b, label="no")
c.edge(d6.b, r2.t, label="yes")
c.edge(d4.r, d5.l, label="yes", at=(314, 609))
c.edge(d5.t, (540, 528), (560, 528), p4.b, label="yes", at=(546, 548))
c.edge(p4.r, (735, 450), (735, 712), (X, 712), d4.b)
c.edge(d5.b, (540, 712), arrow=False, label="no", at=(546, 690))
c.edge(d4.l, (30, 616), (30, 196), d1.l, label="no more", at=(36, 606))
c.edge(d2.l, (30, 362), arrow=False, label="yes: stale", at=(36, 354))
c.save("flow-dijkstra")

# ================================================================================================
# 6. The worked Dijkstra example on a 3 x 3 city, drawn from src/examples.json (real trace)
# ================================================================================================
import json  # noqa: E402

ex = json.loads((HERE / "examples.json").read_text(encoding="utf-8"))["dijkstra"]
final = ex["steps"][-1]["dist"]
order = {tuple(s["pop"][1]): i + 1 for i, s in enumerate(ex["steps"]) if not s["stale"]}
route = [tuple(p) for p in ex["path"]]
on_route = {frozenset((route[i], route[i + 1])) for i in range(len(route) - 1)}
c = Chart(560, 520, fs=13)
G, O = 170, 75          # spacing, origin


def pos(x, y):
    return (O + 40 + x * G, O + y * G)


for y in range(3):
    for x in range(3):
        for nx, ny in ((x + 1, y), (x, y + 1)):
            if nx < 3 and ny < 3:
                (x1, y1), (x2, y2) = pos(x, y), pos(nx, ny)
                slow = {(x, y), (nx, ny)} == {(0, 0), (1, 0)}
                used = frozenset(((x, y), (nx, ny))) in on_route
                colour = RED if slow else (BLUE if used else "#B8BDCB")
                width = 5 if used else (3 if slow else 2)
                dash = " stroke-dasharray='8 6'" if slow else ""
                c.items.append(f"<line x1='{x1}' y1='{y1}' x2='{x2}' y2='{y2}' stroke='{colour}' stroke-width='{width}'{dash}/>")
                mx, my = (x1 + x2) / 2, (y1 + y2) / 2
                w = "10 min" if slow else "1"
                c.items.append(f"<rect x='{mx - (26 if slow else 9)}' y='{my - 10}' width='{52 if slow else 18}' height='20' rx='4' fill='#FFFFFF'/>")
                c.text(mx, my + 5, w, 12, RED if slow else MUTED, 700 if slow else 400)
for y in range(3):
    for x in range(3):
        cx, cy = pos(x, y)
        key = f"{x},{y}"
        reached = key in final
        settled = (x, y) in order
        fill = "#EEF2FF" if settled else ("#FFFFFF" if reached else "#F3F4F6")
        stroke = BLUE if settled else ("#9AA0B4" if reached else "#D0D4DD")
        c.items.append(f"<circle cx='{cx}' cy='{cy}' r='30' fill='{fill}' stroke='{stroke}' stroke-width='2'/>")
        c.text(cx, cy - 4, f"({x},{y})", 12, INK, 600)
        c.text(cx, cy + 13, f"d = {final[key]}" if reached else "—", 12, BLUE if settled else MUTED, 700 if settled else 400)
        if settled:
            c.items.append(f"<circle cx='{cx + 26}' cy='{cy - 26}' r='11' fill='{ORANGE}'/>")
            c.text(cx + 26, cy - 22, str(order[(x, y)]), 11, "#FFFFFF", 700)
c.text(pos(0, 0)[0], 28, "start", 12, BLUE, 700)
c.text(pos(1, 0)[0], 28, "goal", 12, BLUE, 700)
c.note(280, 505, "orange = order in which crossroads are settled · d = final distance · "
       "grey = never reached", "middle", 11)
c.save("grid-dijkstra")
