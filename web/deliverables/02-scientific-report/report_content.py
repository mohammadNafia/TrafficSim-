"""Single content source for the TrafficSim scientific report (the Python project only).

build_report.py turns this list of blocks into report.html (-> PDF via headless Chrome) and into a
Word document (python-docx). Numbers come from web/deliverables/FACTS.md and from
web/deliverables/assets/data/results.json; the worked examples come from src/examples.json, which
src/make_examples.py writes by running the original engine. Code listings are read from TrafficSim/
by line range at build time, so they are verbatim and carry their real line numbers.

Inline markup: **bold**, *italic*, `code`, [@key] citations (IEEE numbering in order of first use),
{fig:x} {tab:x} {lst:x} {eq:x} {sec:x} cross-references.
"""
import json
from pathlib import Path

_HERE = Path(__file__).resolve().parent
EX = json.loads((_HERE / "src/examples.json").read_text(encoding="utf-8"))
RES = json.loads((_HERE.parent / "assets/data/results.json").read_text(encoding="utf-8"))

BLANK = "________"

META = {
    "university": "Al-Nahrain University",
    "college": "College of Engineering",
    "department": "Department of Artificial Intelligence and Robotics Engineering",
    "stage": "Third Stage — Section A",
    "title": "TrafficSim: A Discrete-Time Traffic Simulator for a Grid City in Python",
    "subtitle": "Scientific (Technical) Report",
    "students": ["Mohammed Nafea Nadhem", "Mohammed Baqir", "Karrar Ahmed Obais",
                 "Mustafa Lazim Saiwan"],
    "supervisor": "Dr. Maher",
    "running": "TrafficSim — Scientific Report",
}

REFERENCES = {
    "treiber": 'M. Treiber and A. Kesting, *Traffic Flow Dynamics: Data, Models and Simulation*. '
               'Berlin, Germany: Springer, 2013.',
    "nagel": 'K. Nagel and M. Schreckenberg, “A cellular automaton model for freeway traffic,” '
             '*J. Phys. I France*, vol. 2, no. 12, pp. 2221–2229, 1992.',
    "fowler": 'M. Fowler, *UML Distilled: A Brief Guide to the Standard Object Modeling Language*, '
              '3rd ed. Boston, MA, USA: Addison-Wesley, 2004.',
    "webster": 'F. V. Webster, “Traffic signal settings,” Road Research Laboratory, HMSO, '
               'London, U.K., Road Research Technical Paper No. 39, 1958.',
    "kleinrock": 'L. Kleinrock, *Queueing Systems, Volume 1: Theory*. New York, NY, USA: Wiley, 1975.',
    "dijkstra": 'E. W. Dijkstra, “A note on two problems in connexion with graphs,” '
                '*Numerische Mathematik*, vol. 1, pp. 269–271, 1959.',
    "cormen": 'T. H. Cormen, C. E. Leiserson, R. L. Rivest, and C. Stein, *Introduction to '
              'Algorithms*, 4th ed. Cambridge, MA, USA: MIT Press, 2022.',
    "heapq": 'Python Software Foundation, “heapq — Heap queue algorithm,” Python 3 '
             'documentation. Accessed: Dec. 11, 2026. [Online]. Available: '
             'https://docs.python.org/3/library/heapq.html',
    "unicode": 'The Unicode Consortium, “Unicode Standard Annex #9: Unicode Bidirectional '
               'Algorithm.” Accessed: Dec. 11, 2026. [Online]. Available: '
               'https://www.unicode.org/reports/tr9/',
    "unittest": 'Python Software Foundation, “unittest — Unit testing framework,” Python 3 '
                'documentation. Accessed: Dec. 11, 2026. [Online]. Available: '
                'https://docs.python.org/3/library/unittest.html',
}


# ----- block constructors ------------------------------------------------------------------------

def H(level, text, id=None, numbered=True):
    return {"t": "h", "level": level, "text": text, "id": id, "numbered": numbered}


def P(text):
    return {"t": "p", "text": text}


def UL(*items):
    return {"t": "ul", "items": list(items)}


def OL(*items):
    return {"t": "ol", "items": list(items)}


def EQ(id, text):
    return {"t": "eq", "id": id, "text": text}


def TABLE(id, caption, header, rows, widths=None, small=False, lights=False):
    return {"t": "table", "id": id, "caption": caption, "header": header, "rows": rows,
            "widths": widths, "small": small, "lights": lights}


def FIG(id, src, caption, width=0.95):
    return {"t": "fig", "id": id, "src": src, "caption": caption, "width": width}


def FIGS(id, items, caption):
    """Several images side by side under one caption: items = [(src, width share, label), ...]."""
    return {"t": "figs", "id": id, "items": items, "caption": caption}


def CODE(id, path, segments, caption):
    return {"t": "code", "id": id, "path": path, "segments": segments, "caption": caption}


def CONSOLE(id, text, caption, rtl=False):
    """Genuine console output (from src/examples.json), numbered like a listing."""
    return {"t": "console", "id": id, "text": text, "caption": caption, "rtl": rtl}


def BOX(title, text, kind="idea"):
    return {"t": "box", "title": title, "text": text, "kind": kind}


def SPECIAL(kind):
    return {"t": "special", "kind": kind}


# ----- helpers that cut genuine console output into pieces -----------------------------------------

def session_part(text, first, last=None):
    """Lines of a console session from the prompt line '> first' up to (not including) '> last'."""
    lines = text.splitlines()
    start = next(i for i, ln in enumerate(lines) if ln.startswith("> " + first))
    end = len(lines)
    if last:
        end = next(i for i, ln in enumerate(lines) if ln.startswith("> " + last))
    return "\n".join(lines[start:end]).rstrip()


def lines_between(text, first, last):
    lines = text.splitlines()
    a = next(i for i, ln in enumerate(lines) if ln.startswith(first))
    b = next(i for i, ln in enumerate(lines) if i > a and ln.startswith(last))
    return "\n".join(lines[a:b + 1])


CMD = EX["console_commands"]
ARABIC = EX["console_arabic"]
MENU = EX["console_menu"]

# timeline table (real run, rush-hour scenario of menu.py)
_TL = EX["timeline"]
_letter = {"Green": "G", "Yellow": "Y", "Red": "R"}
TIMELINE_ROWS = [[str(r["minute"]),
                  f'{_letter[r["ns"]]}{r["ns_min"]}', f'{_letter[r["ew"]]}{r["ew_min"]}',
                  str(r["limit"]), str(r["queue_before"]),
                  ", ".join(r["released"]) or "—", str(len(r["queue_after"])),
                  ", ".join(r["arrived"]) or "—"] for r in _TL]
assert sum(len(r["released"]) for r in _TL[:4]) == 7   # Green 3 x 2 + Yellow 1 = 7 vehicles per cycle

# Dijkstra trace table (real run, heapq recorder)
_DJ = EX["dijkstra"]


def _pt(p):
    return f"({p[0]},{p[1]})"


TRACE_ROWS = []
for i, s in enumerate(_DJ["steps"], 1):
    pushes = ", ".join(f"({d}, {_pt(p)})" for d, p in s["push"]) or "—"
    heap = ", ".join(f"({d}, {_pt(p)})" for d, p in s["heap"]) or "∅"
    TRACE_ROWS.append([str(i), f'({s["pop"][0]}, {_pt(s["pop"][1])})', pushes, heap])
assert _DJ["minutes"] == 3 and EX["dijkstra_check"] == 3
ROUTE = " → ".join(_pt(p) for p in _DJ["path"])

E1, E2, E3, E4, E5 = (RES["E1_load_5x5"], RES["E2_priority_5x5_80"], RES["E3_roadworks_5x5_60"],
                      RES["E4_dijkstra"], RES["E5_tick_7x5"])
assert (E1[0]["avg_trip"], E1[-1]["avg_trip"], E2["priority_avg_wait"], E2["regular_avg_wait"]) == \
    (6.82, 10.43, 1, 4.84)

# ----- the report --------------------------------------------------------------------------------

ABSTRACT = [
    "Urban traffic emerges from simple local rules — traffic lights, limited road capacity, "
    "queues and route choice — whose combined effect is hard to predict by hand. This report "
    "presents **TrafficSim**, a discrete-time simulator of a Manhattan-style grid city written in "
    "standard-library Python (13 modules, 2 733 lines). Every crossroad has four traffic lights "
    "with a Green 3 / Yellow 1 / Red 5 minute cycle and a first-in-first-out queue each; streets "
    "are one-way links with a travel time and a capacity; priority vehicles jump to the front of "
    "a queue and may pass a red light; roadworks close roads and trigger re-routing; and every "
    "vehicle follows a shortest route computed with Dijkstra’s algorithm on a binary heap. The "
    "program is used through bilingual (English/Arabic) numbered menus or a typed command mode. "
    "The report explains the object-oriented design and each algorithm with a flowchart and a "
    "worked example produced by running the program itself. All 59 unit tests pass. Seeded "
    "experiments on a 5×5 city show that raising the load from 10 to 160 vehicles increases the "
    "mean trip from 6.82 to 10.43 minutes while driving time stays near 3.2 minutes, that "
    "priority vehicles wait 1.00 minute against 4.84 for regular ones, and that one route query "
    "on a 40×40 city takes about 10.4 ms.",
]

KEYWORDS = ("Keywords — traffic simulation, discrete-time model, object-oriented design, traffic "
            "signals, queues, Dijkstra’s algorithm, Python.")

BODY = [
    # ======================================================================== 1
    H(1, "Introduction", "sec:intro"),
    P("A city’s traffic is the result of many small rules: a light lets a few vehicles pass per "
      "minute, a street holds a limited number of vehicles, a vehicle that cannot move blocks "
      "the ones behind it, and drivers pick routes that look short. Simulation is the standard "
      "tool for studying such systems: a model encodes the local rules, a clock advances time, "
      "and the global behaviour is observed and measured [@treiber]. TrafficSim is a "
      "*mesoscopic* model: vehicles are individual objects, but a street is described only by a "
      "travel time and a capacity and a crossroad by four queues, which is much simpler than "
      "microscopic models with continuous positions or the cellular automaton of Nagel and "
      "Schreckenberg [@nagel], while still showing queues, spill-back and detours."),
    P("**Objectives.** The project had five goals:"),
    OL("model a W×H grid city with four lights per crossroad, one-way streets with travel time "
       "and capacity, bounded queues, priority vehicles and roadworks;",
       "route every vehicle along a shortest path (Dijkstra) and re-route all vehicles when a "
       "road changes;",
       "advance the simulation in fixed one-minute ticks with a well-defined order of steps;",
       "offer an easy bilingual console interface (menus for beginners, commands for scripts) "
       "with statistics, a text map and shortest-path queries;",
       "verify every rule with automated tests and measure the behaviour of the model."),
    BOX("The project at a glance",
        "Python, standard library only (`heapq`, `dataclasses`, `enum`) · 13 modules, 2 733 lines "
        "· 7 core modules, 723 lines · 59 unit tests (632 lines) · English and Arabic · run with "
        "`python main.py` (3×3 city) or `python main.py 5 4 --lang en`."),

    # ======================================================================== 2
    H(1, "System Design", "sec:design"),
    H(2, "Modules", "sec:modules"),
    P("The program is split into small modules with one responsibility each ({tab:modules}). The "
      "seven core modules contain the model; the other six contain the console interface and its "
      "texts, so the model never prints anything itself — it returns events and statuses that "
      "the interface shows in the chosen language."),
    TABLE("tab:modules", "Modules of `TrafficSim/` (lines including comments and blank lines).",
          ["Module", "Lines", "Responsibility", "Module", "Lines", "Responsibility"],
          [["`city.py`", "264", "grid, vehicle register, roadworks, re-routing, tick",
            "`main.py`", "118", "program start, arguments, language"],
           ["`crossroad.py`", "111", "four lights, releasing vehicles",
            "`menu.py`", "454", "numbered menus, three demos"],
           ["`traffic_light.py`", "79", "state machine, release limit, queue",
            "`commands.py`", "200", "advanced command mode"],
           ["`street.py`", "65", "one-way street: time, capacity, closed",
            "`reports.py`", "201", "status, map, statistics, routes"],
           ["`vehicle.py`", "84", "vehicle data, route, driving/waiting time",
            "`texts.py`", "731", "every text in English and Arabic"],
           ["`shortest_path.py`", "56", "Dijkstra’s algorithm",
            "`arabic_display.py`", "306", "right-to-left Arabic in the console"],
           ["`side.py`", "64", "N/E/S/W, steps, directions", "**Total**", "**2 733**", "13 modules"]],
          widths=[0.15, 0.06, 0.29, 0.15, 0.06, 0.29], small=True),
    H(2, "Classes and object-oriented design", "sec:classes"),
    P("{fig:uml} shows the classes as a UML class diagram [@fowler]. A `City` *composes* its "
      "crossroads, its one-way streets (two per road) and a register of all vehicles; each "
      "`Crossroad` owns four `TrafficLight` objects, one per `Side`; a light holds a list of "
      "waiting `Vehicle` objects; a `Street` holds `VehicleOnStreet` records (a vehicle and the "
      "minutes it still needs). Routing is a free function, `find_shortest_path`, that reads the "
      "city as a graph."),
    FIG("fig:uml", "fig1-uml-engine.png",
        "UML class diagram of the TrafficSim engine (`TrafficSim/*.py`).", 0.9),
    UL("**Encapsulation:** each class changes only its own state — a light changes colour in "
       "`TrafficLight.tick`, a street moves its vehicles in `Street.advance`, a vehicle counts its "
       "own time in `Vehicle.tick`. `City` coordinates them but does not reach inside.",
       "**Enumerations** (`Side`, `LightState`) replace strings and magic numbers; dictionaries "
       "such as `NEXT_STATE`, `STEPS` and `OPPOSITE` turn rules into data.",
       "**Data classes** (`Vehicle`, `VehicleOnStreet`) give compact records with defaults.",
       "**Separation of model and interface:** statuses are stored as a text key plus values "
       "(`status_key`, `status_values`) and translated only when printed, so the same vehicle "
       "can be shown in English or Arabic."),
    H(2, "The city as a graph", "sec:graph"),
    P("The grid has W×H crossroads at (x, y), with (0, 0) at the top-left, x growing East and y "
      "growing South (`city.py:31-34`). Each pair of neighbours is joined by two one-way streets "
      "(`city.py:36-43`), so the city is a directed graph with |V| = W·H nodes and"),
    EQ("eq:edges", "|E| = 2[(W − 1)H + W(H − 1)] = 4WH − 2W − 2H"),
    P("edges — 80 streets for a 5×5 city, 6 240 for 40×40. Defaults (`city.py:11-14`): travel "
      "time 1 min, street capacity 100, flow 2 vehicles/min, queue capacity 50."),

    # ======================================================================== 3
    H(1, "Core Algorithms with Examples", "sec:algorithms"),
    H(2, "Traffic-light cycle", "sec:light"),
    P("A light is a three-state machine Green → Yellow → Red → Green ({fig:fsm}). Each tick "
      "increments `minutes_in_state`; when it exceeds the duration of the state, the light moves "
      "to the next state and the counter restarts at 1 ({lst:light}). The *release limit* is the "
      "number of regular vehicles the light lets through in that minute: `flow` on green, "
      "`flow // 2` on yellow, 0 on red. North and South start green; East and West start red "
      "with one minute already counted (`crossroad.py:23-31`), so they turn green at minute 5. "
      "Because Green + Yellow = 4 minutes but Red = 5, the cycle is 9 minutes with one all-red "
      "minute (minutes 9, 18, …), which acts as a clearance interval as in fixed-time signal "
      "plans [@webster]."),
    FIG("fig:fsm", "fig3-light-state-machine.png",
        "State machine of one traffic light (`traffic_light.py`).", 0.55),
    CODE("lst:light", "TrafficSim/traffic_light.py", [(42, 55)],
         "The transition rule and the release limit."),
    P("Per 9-minute cycle a light with flow q releases 3q vehicles on green and ⌊q/2⌋ on yellow, "
      "so its throughput is"),
    EQ("eq:throughput", "s = (3q + ⌊q/2⌋) / 9 vehicles per minute;  s(q = 2) = 7/9 ≈ 0.78"),
    P("**Example 1 — a queue through two cycles.** Ten regular vehicles F1–F10 are added at "
      "(0, 0) with destination (0, 1) (the “rush hour” demo of `menu.py`). Their first move is "
      "South, so they all wait at the **North** light. {tab:timeline} is the program’s own record "
      "of the next 12 minutes: exactly 7 vehicles leave in the first cycle (2 + 2 + 2 on green, "
      "1 on yellow), F8–F10 wait through red, and they leave when North/South is green again at "
      "minute 10. A vehicle needs one minute on the street, so it arrives one minute after it "
      "leaves."),
    TABLE("tab:timeline", "Example 1, produced by running the engine: lights of crossroad (0, 0) "
          "(state and minute in state, e.g. G1 = first green minute), slots of the North light, "
          "and its queue of 10 vehicles.",
          ["Min.", "N/S", "E/W", "Slots", "Queue before", "Released this minute", "Queue after",
           "Arrived at (0,1)"], TIMELINE_ROWS,
          widths=[0.06, 0.07, 0.07, 0.07, 0.1, 0.2, 0.1, 0.33], small=True, lights=True),

    H(2, "Adding vehicles, queues and priority", "sec:queues"),
    P("{fig:addrel} shows the two queue algorithms. **Adding** a vehicle (`City.add_vehicle`) "
      "validates the input, plans the route and puts the vehicle at the light *opposite* to its "
      "first move, as if it had just driven in: a vehicle about to drive East waits at the West "
      "light. Regular vehicles join the back of the queue; a priority vehicle (ambulance) is "
      "inserted at the front (`traffic_light.py:68-71`). **Releasing** (step 3 of every tick) "
      "takes vehicles from the front while the light has slots; a priority vehicle may leave "
      "without a slot, even on red, but still waits if its next street is full. If the front "
      "vehicle cannot leave, nobody behind it can: each queue is strictly first-in-first-out, "
      "the basic discipline of queueing theory [@kleinrock]."),
    FIGS("fig:addrel", [("flow-add-vehicle.png", 0.4, "(a) adding a vehicle"),
                        ("flow-release.png", 0.4, "(b) releasing vehicles from one light")],
         "Flowcharts of `City.add_vehicle` with `TrafficLight.add_to_queue` (city.py:116-155, "
         "traffic_light.py:60-72) and of `Crossroad._release_from_light` (crossroad.py:64-91)."),
    P("**Example 2 — an ambulance passes a red light.** A regular car and then an ambulance are "
      "added at (1, 0), both driving West to (0, 0). They wait at the East light, which is red "
      f"at minute 1. Although the car came first, the queue is "
      f"[{', '.join(EX['priority']['queue_after_adding'])}]; after one tick the ambulance is "
      f"{EX['priority']['status']['Ambulance']} while the car is still "
      f"{EX['priority']['status']['Car']} ({{lst:prio}})."),
    CONSOLE("lst:prio", session_part(CMD, "add-vehicle Car", "status"),
            "Example 2 — real output of `python main.py --lang en --commands`."),

    H(2, "One simulated minute (the tick)", "sec:tick"),
    P("`City.tick` advances time by one minute in a fixed order ({fig:tick}): (0) every vehicle "
      "on its way counts the minute as driving or waiting, using its state *before* anything "
      "moves; (1) every light advances its state machine; (2) every street moves its vehicles one "
      "minute forward, and a vehicle that reaches the end either arrives, joins the light on the "
      "side it came from, or — if that queue is full — waits on the street and blocks the "
      "vehicles behind it; (3) every crossroad releases vehicles as in {fig:addrel}b."),
    FIG("fig:tick", "flow-tick.png",
        "Flowchart of one tick, `City.tick` and `City._advance_street` (city.py:205-264).", 0.72),
    BOX("Why the order matters",
        "A vehicle released in step 3 can only move in step 2 of the *next* minute, so no vehicle "
        "can cross two streets in one minute. Lights change before release, so step 3 always uses "
        "the colour of the current minute. One tick costs O(|V| + |E| + N), where N is the number "
        "of vehicles ever added."),

    H(2, "Shortest routes with Dijkstra’s algorithm", "sec:dijkstra"),
    P("Each vehicle follows the route returned by `find_shortest_path` ({fig:dijkstra}, "
      "{lst:dijkstra}). The weight of a street is its travel time and closed streets are skipped. "
      "The function keeps a tentative distance for every reached crossroad and always settles "
      "the unsettled crossroad with the smallest distance; since weights are non-negative, a "
      "settled distance is final [@dijkstra]. A binary heap from Python’s `heapq` gives the "
      "smallest entry; `heapq` has no decrease-key, so an improved distance is simply pushed "
      "again and the old entry is skipped when it is popped (*lazy deletion*) [@heapq]. The "
      "search stops as soon as the goal is popped; if the goal is never reached the function "
      "returns `([], None)`. Routes are planned when a vehicle is added and re-planned for every "
      "vehicle on its way whenever a road is closed, reopened or changed (`city.py:169-192`)."),
    FIG("fig:dijkstra", "flow-dijkstra.png",
        "Flowchart of `find_shortest_path` (shortest_path.py:9-56).", 0.62),
    CODE("lst:dijkstra", "TrafficSim/shortest_path.py", [(28, 46)],
         "The main loop of Dijkstra’s algorithm: pop, skip stale entries, stop at the goal, relax."),
    P("**Complexity.** Each crossroad is settled once and has at most four outgoing streets, so "
      "at most |E| entries are pushed and each push or pop costs O(log |V|) [@cormen]:"),
    EQ("eq:dijkstra", "T = O((|V| + |E|) log |V|) = O(|V| log |V|) on the grid, since |E| < 4|V|"),
    P("**Example 3 — avoiding a slow street.** In a 3×3 city the road (0, 0)–(1, 0) is given a "
      "travel time of 10 minutes (`set-street 0 0 1 0 10`). {tab:trace} is the real sequence of "
      "heap operations recorded while the unchanged function searched from (0, 0) to (1, 0) (a "
      "recorder object was put in place of the module’s `heapq` for this one call). The direct "
      "street first gives (1, 0) the distance 10; at step 4 the detour through (1, 1) improves it "
      f"to 3 and a second entry is pushed. The goal is popped at step 5, so the route is "
      f"{ROUTE}, 3 minutes ({{fig:grid}}); the stale entry (10, (1,0)) is never used."),
    FIGS("fig:grid", [("grid-dijkstra.png", 0.48, "")],
         "Example 3 on the 3×3 city: final distances, order of settling and the route found."),
    TABLE("tab:trace", "Example 3: heap operations of `find_shortest_path` (recorded, not re-implemented).",
          ["Step", "Popped (d, node)", "Pushed (d, node)", "Heap after the step"], TRACE_ROWS,
          widths=[0.07, 0.2, 0.3, 0.43], small=True),

    # ======================================================================== 4
    H(1, "Implementation Highlights", "sec:impl"),
    H(2, "Program flow: menus and commands", "sec:menus"),
    P("`main.py` reads the optional city size and the options `--lang` and `--commands`, builds "
      "the city and starts one of two interfaces ({fig:program}). The **numbered menus** "
      "(`menu.py`) ask one short question at a time, repeat a question until the answer is "
      "valid, and cancel the action when an answer is left empty. Before a vehicle is added, the "
      "menu shows the planned route, its driving time and the light where the vehicle will "
      "wait ({lst:menu}). The **command mode** (`commands.py`) reads lines such as "
      "`add-vehicle Car1 0 0 2 2 priority` and dispatches them through a dictionary of ten "
      "commands (`add-vehicle`, `tick`, `run`, `status`, `roadworks`, `set-street`, `set-light`, "
      "`path`, `stats`, `help`). Command words are always English, so the same script works in "
      "both languages, and a script can be piped in: "
      "`python main.py --lang en --commands < data/test-cases.txt`."),
    FIG("fig:program", "flow-program.png",
        "Flowchart of the program: start-up, main menu and command mode (main.py, menu.py, commands.py).",
        0.68),
    CONSOLE("lst:menu", lines_between(MENU, "Summary:", "Tip:"),
            "End of adding a vehicle through menu 3 (real output, after the name, start, "
            "destination and priority questions): the route and the waiting light are shown before confirmation."),
    H(2, "Reports and the text map", "sec:reports"),
    P("`reports.py` prints everything the user sees about the simulation: the status header, the "
      "phase of the lights, a text map of the grid in which each crossroad shows the number of "
      "waiting vehicles and `X` marks a closed road, every non-empty queue, every busy street and "
      "each vehicle’s status, as well as shortest paths and per-vehicle statistics (total, "
      "driving and waiting minutes and the route actually driven). {lst:status} continues the "
      "session of Example 2: the status after minute 1, then a slow street that makes the waiting "
      "car re-plan its route, a shortest-path query, and a friendly error for a position outside "
      "the city."),
    CONSOLE("lst:status", session_part(CMD, "status", "exit"),
            "Continuation of the command session of {lst:prio} (real output)."),
    H(2, "Bilingual texts and Arabic in the console", "sec:arabic"),
    P("All 731 lines of `texts.py` are a dictionary of keys, each with an English and an Arabic "
      "text and the same `{placeholders}`; `t(key, **values)` returns the text in the current "
      "language, and enum values such as `Side.NORTH` are translated automatically. The Windows "
      "console prints Arabic letters unjoined and left-to-right, so `arabic_display.py` (enabled "
      "only in a real Windows console) shapes each letter into its joined form and reorders each "
      "line for display, following a simplified version of the Unicode bidirectional algorithm "
      "[@unicode]; numbers and English words keep their left-to-right order. {lst:arabic} shows "
      "the same kind of session in Arabic (logical text, as written by the program)."),
    CONSOLE("lst:arabic", session_part(ARABIC, "add-vehicle", "exit"),
            "The program in Arabic: `python main.py --lang ar --commands --plain-arabic` (real output).",
            rtl=True),

    # ======================================================================== 5
    H(1, "Testing", "sec:testing"),
    P("The engine has 59 automated tests written with Python’s `unittest` framework [@unittest] "
      "in `tests/test_traffic_sim.py` (632 lines). Each test builds a small city, performs a "
      "few actions and checks one rule of the specification ({tab:tests}). The full suite, run "
      "with `python -m unittest discover -s tests -t .` in `TrafficSim/`, passed: **59 tests, "
      "OK** (11–12 December 2026). In addition, `data/test-cases.txt` is a commented command "
      "script with the expected result written next to each step (flow, priority, shortest "
      "paths, roadworks, capacity and input errors) for checking by eye."),
    SPECIAL("engine_tests_table"),

    # ======================================================================== 6
    H(1, "Experiments and Results", "sec:results"),
    P("Five experiments were run directly on the program by `assets/data/experiments.py`. Trips "
      "have a random start and destination generated with fixed seeds 1–5, so the results repeat "
      "exactly; all vehicles are added at minute 0 and the city is ticked until every vehicle "
      "has arrived; values are means over the five seeds. Times E4–E5 are medians on one machine "
      "(Windows 11, Python 3.14.0) and are only indicative. The charts are drawn directly from "
      "`results.json`."),
    FIG("fig:e1", "chart-e1-load.png",
        "E1 — effect of load on a 5×5 city: mean trip time split into driving and waiting.", 0.7),
    P("**E1 — load.** Driving time hardly changes (3.06–3.31 min), because with travel time 1 it "
      "equals the number of streets on the route — the Manhattan distance, whose expected value "
      "for random distinct points on a 5×5 grid is 3.2 · 25/24 ≈ 3.33. Waiting dominates even at "
      "light load (54.6 %), since each axis is green only 3 minutes in 9, and it grows with "
      "load as vehicles also wait behind each other: with 160 vehicles the mean trip is 10.43 "
      "min (68.2 % waiting) and the city needs 29.8 min to clear, against 11.4 min for 10 "
      "vehicles. This is the typical signature of signalised networks: delay is flat at low "
      "demand and rises as demand approaches the capacity of the lights given by equation {eq:throughput}."),
    FIG("fig:e2e3", "chart-e2-e3.png",
        "E2 — waiting time of priority and regular vehicles (80 vehicles, 10 % priority); "
        "E3 — closing the four roads around the centre crossroad (2, 2) (60 trips).", 0.92),
    P("**E2 — priority.** The 42 priority vehicles waited 1.00 min on average (median 1), the "
      "358 regular ones 4.84 min (median 5). One minute is the floor for every vehicle: a new "
      "vehicle is in a queue when its first minute is counted (step 0 of the tick). Every "
      "ambulance therefore reached the minimum possible waiting time. **E3 — roadworks.** "
      "Closing the centre costs little driving (3.22 → 3.28 min) because a grid has many "
      "equally short paths, but more waiting (4.44 → 4.88 min, +9.9 %), since the traffic is "
      "concentrated on the surrounding crossroads; the mean trip grows from 7.66 to 8.17 min. "
      "Dijkstra’s weights contain only travel time, so the router cannot see this extra "
      "queueing."),
    FIG("fig:e4e5", "chart-e4-e5.png",
        "E4 — median time of one corner-to-corner Dijkstra query (200 runs); "
        "E5 — median time of `City.tick()` on a 7×5 city.", 0.92),
    P("**E4 — routing cost.** Every route found had W + H − 2 minutes (e.g. 78 on 40×40), the "
      "Manhattan distance. The time grows from 0.105 ms (25 nodes) to 10.361 ms (1 600 nodes): a "
      "factor 98.7 for 64 times more nodes, below the factor of about 171 given by the "
      "(|V| + |E|) log |V| bound of {eq:dijkstra}, which is an upper bound. **E5 — tick cost.** "
      "One tick of a 7×5 city takes 0.208–0.748 ms for 25–400 vehicles and grows roughly "
      "linearly above 50 vehicles; the fixed cost of visiting 35 crossroads, 140 lights and 116 "
      "streets dominates below that. The simulation is therefore far from being limited by "
      "computation."),

    # ======================================================================== 7
    H(1, "Observed Behaviours and Limitations", "sec:audit"),
    P("While the program was read and tested, eight behaviours worth knowing were found; each "
      "was reproduced with a short script against the unchanged code ({tab:audit}). They are "
      "*design notes* (intended or harmless), *limitations* (can surprise) or a *resource* "
      "issue (grows over time)."),
    TABLE("tab:audit", "Observed behaviours of the engine (A1–A8).",
          ["ID", "Observation", "Kind", "Code", "Effect"],
          [["A1", "Arrived vehicles stay in the register", "Resource", "`city.py:28, 194-195, 250`",
            "memory and per-tick work grow with every vehicle ever added"],
           ["A2", "A later priority vehicle overtakes an earlier one", "Limitation",
            "`traffic_light.py:69`",
            f"queue after adding A1, A2 (both priority), Car: [{', '.join(EX['priority_lifo'])}]"],
           ["A3", "Head-of-line blocking by a vehicle with no route", "Limitation",
            "`crossroad.py:75`", "a stranded vehicle blocks vehicles that could leave, until a road reopens"],
           ["A4", "Vehicles already on a closed street finish it", "Design note",
            "`street.py:30-31, 40-44`", "closing a road only stops vehicles entering it"],
           ["A5", "One all-red minute every 9 minutes", "Design note",
            "`traffic_light.py:22-24`", "acts as a clearance interval (minutes 9, 18, …)"],
           ["A6", "Yellow releases `flow // 2`", "Design note", "`traffic_light.py:54`",
            "with flow 1 nothing passes on yellow"],
           ["A7", "Route weights ignore waiting", "Design note", "`shortest_path.py:6, 42`",
            "routes are shortest in driving time, not always fastest"],
           ["A8", "Fixed order of the tick steps", "Design note", "`city.py:205-224`",
            "no vehicle crosses two streets in a minute; the first minute counts as waiting"]],
          widths=[0.05, 0.3, 0.11, 0.2, 0.34], small=True),
    P("The engine was also checked and found correct in the following respects: Dijkstra returns "
      "`([], None)` when no route exists and a one-node path when start equals goal; full streets "
      "and full queues stop vehicles without losing them; `set_street` validates the new capacity "
      "of both directions before changing anything; and every invalid input raises `ValueError` "
      "with a message in the user’s language. The model itself is deliberately simple: time is "
      "discrete, vehicles have no continuous speed, lights follow a fixed plan rather than "
      "adapting to queues, demand is not calibrated against real data, and the experiments use "
      "five seeds without confidence intervals."),

    # ======================================================================== 8
    H(1, "Conclusion and Future Work", "sec:conclusion"),
    P("TrafficSim is a complete, tested traffic simulator for a grid city in about 2 700 lines "
      "of standard-library Python. Its object-oriented design keeps each rule in one class: "
      "lights are three-state machines with a 9-minute Green 3 / Yellow 1 / Red 5 plan, queues are "
      "bounded and first-in-first-out with priority vehicles at the front, streets have travel "
      "time and capacity, and Dijkstra’s algorithm with a binary heap routes every vehicle in "
      "O((V + E) log V) and re-routes all of them after roadworks. A fixed four-step tick makes "
      "the behaviour predictable, as the worked examples produced by the program show. All 59 "
      "tests pass. The experiments show that waiting at lights dominates trip time and grows "
      "with load (54.6 % to 68.2 % of the trip), that priority vehicles reach the one-minute "
      "floor, that closing the centre costs more in queueing than in distance, and that a tick "
      "or a route query costs at most milliseconds."),
    P("**Future work:**"),
    OL("waiting-aware routing that adds the expected delay at lights and queues to the edge "
       "weights (A7), evaluated on E3;",
       "adaptive signal control (longer green for long queues) and Webster-style timing [@webster];",
       "fixes for A1–A3: archive arrived vehicles, keep priority vehicles first-in-first-out among "
       "themselves, and let a vehicle without a route leave its queue;",
       "vehicles arriving over time (e.g. Poisson demand) and more seeds with confidence intervals."),
]
