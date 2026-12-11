"""Single content source for the TrafficSim scientific report.

build_report.py turns this list of blocks into report.html (-> PDF via headless Chrome) and into a
Word document (python-docx). Numbers come from web/deliverables/FACTS.md and from
assets/data/results.json; code listings are read from the repository by line range at build time,
so they are always verbatim and carry their real line numbers.

Inline markup: **bold**, *italic*, `code`, [@key] citations (IEEE numbering in order of first use),
{fig:x} {tab:x} {lst:x} {eq:x} {sec:x} cross-references.
"""

BLANK = "________"

META = {
    "university": "Al-Nahrain University",
    "college": "College of Engineering",
    "department": "Department of Artificial Intelligence and Robotics Engineering",
    "stage": "Third Stage — Section A",
    "title": "TrafficSim: A Grid Traffic Simulator with a Shared Real-Time 3D Web Interface",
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
    "sumo": 'D. Krajzewicz, J. Erdmann, M. Behrisch, and L. Bieker, “Recent development and '
            'applications of SUMO – Simulation of Urban MObility,” *Int. J. Advances in '
            'Systems and Measurements*, vol. 5, no. 3&4, pp. 128–138, 2012.',
    "webster": 'F. V. Webster, “Traffic signal settings,” Road Research Laboratory, HMSO, '
               'London, U.K., Road Research Technical Paper No. 39, 1958.',
    "dijkstra": 'E. W. Dijkstra, “A note on two problems in connexion with graphs,” '
                '*Numerische Mathematik*, vol. 1, pp. 269–271, 1959.',
    "cormen": 'T. H. Cormen, C. E. Leiserson, R. L. Rivest, and C. Stein, *Introduction to '
              'Algorithms*, 4th ed. Cambridge, MA, USA: MIT Press, 2022.',
    "heapq": 'Python Software Foundation, “heapq — Heap queue algorithm,” Python 3 '
             'documentation. Accessed: Dec. 11, 2026. [Online]. Available: '
             'https://docs.python.org/3/library/heapq.html',
    "rfc6455": 'I. Fette and A. Melnikov, “The WebSocket Protocol,” IETF, RFC 6455, '
               'Dec. 2011.',
    "fastapi": '“FastAPI documentation.” Accessed: Dec. 11, 2026. [Online]. Available: '
               'https://fastapi.tiangolo.com',
    "react": '“React documentation.” Accessed: Dec. 11, 2026. [Online]. Available: '
             'https://react.dev',
    "threejs": '“three.js documentation.” Accessed: Dec. 11, 2026. [Online]. Available: '
               'https://threejs.org/docs',
    "railway": '“Railway documentation.” Accessed: Dec. 11, 2026. [Online]. Available: '
               'https://docs.railway.com',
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


def TABLE(id, caption, header, rows, widths=None, note=None, small=False):
    return {"t": "table", "id": id, "caption": caption, "header": header, "rows": rows,
            "widths": widths, "note": note, "small": small}


def FIG(id, src, caption, width=0.95):
    return {"t": "fig", "id": id, "src": src, "caption": caption, "width": width}


def CODE(id, path, segments, caption, lang="python"):
    return {"t": "code", "id": id, "path": path, "segments": segments, "caption": caption,
            "lang": lang}


def PB():
    return {"t": "pagebreak"}


def SPECIAL(kind):
    return {"t": "special", "kind": kind}


# ----- the report --------------------------------------------------------------------------------

ABSTRACT = [
    "Urban traffic emerges from interacting mechanisms \u2014 signals, finite road capacity, "
    "queueing and route choice \u2014 that are hard to reason about without simulation. This report presents **TrafficSim**, a discrete-time simulator of a "
    "Manhattan-style grid city, and a web layer that turns it into a shared, real-time 3D "
    "experience. The engine, written in standard-library Python (13 modules, 2 733 lines), models "
    "four traffic lights per crossroad with a Green 3 / Yellow 1 / Red 5 minute cycle, one-way "
    "streets with travel time and capacity, first-in-first-out queues with priority vehicles, "
    "roadworks, and Dijkstra routing on a binary heap. A FastAPI backend wraps the engine without "
    "modifying it (25 original files verified identical by SHA-256), a React/three.js frontend "
    "renders the city, and a server-authoritative WebSocket room, deployed on Railway, lets every "
    "visitor see and change one shared city. All 59 engine, 48 backend and 11 frontend tests pass; "
    "a production test with eight concurrent clients passed 16 of 16 checks, and a vehicle added by "
    "one client appeared on the other seven after a median of 100 ms. Seeded experiments on a "
    "5\u00d75 city show that raising the load from 10 to 160 vehicles increases the mean trip from "
    "6.82 to 10.43 minutes while driving time stays between 3.06 and 3.31 minutes, and that priority "
    "vehicles wait 1.00 minute against 4.84 for regular ones; a Dijkstra query on a 40\u00d740 grid "
    "takes about 10.4 ms. An audit of eight engine behaviours and the scaling limits of the live "
    "city are reported openly.",
]

KEYWORDS = ("Keywords — traffic simulation, discrete-time model, traffic signals, queueing, "
            "Dijkstra’s algorithm, WebSocket, server-authoritative state, FastAPI, three.js.")

BODY = [
    # ======================================================================== 1
    H(1, "Introduction", "sec:intro"),
    H(2, "Motivation and problem statement", "sec:problem"),
    P("Road traffic in a city is a system of many small, local rules. A traffic light lets a few "
      "vehicles pass per minute; a street holds a limited number of vehicles; a vehicle that cannot "
      "enter the next street waits and blocks the vehicles behind it; drivers choose routes that "
      "look short. None of these rules is difficult on its own, but together they produce queues, "
      "spill-back and detours that are difficult to predict by hand. Simulation is the standard "
      "tool for studying such systems: a model encodes the local rules, a clock advances time, and "
      "the global behaviour is observed and measured [@treiber]."),
    P("The project started from a console assignment: simulate a grid city in which vehicles move "
      "between crossroads controlled by traffic lights, with roadworks, priority vehicles and "
      "shortest-path routing. A console program is a good vehicle for the algorithms but a poor "
      "medium for explaining them: queues, light phases and reroutes are spatial and temporal "
      "phenomena that are easier to understand when they are seen. The second problem addressed "
      "by this work is therefore one of presentation and interaction: how can the *same* engine be "
      "shown live, in three dimensions, to a whole class at once — each person on their own "
      "laptop or phone — while every screen shows exactly the same city and the engine itself "
      "remains unchanged?"),
    H(2, "Objectives", "sec:objectives"),
    OL("Build a discrete-time traffic engine for a W×H grid city with four traffic lights per "
       "crossroad (Green 3 / Yellow 1 / Red 5 minutes), one-way streets with travel time and "
       "capacity, bounded queues, priority vehicles, roadworks and Dijkstra routing.",
       "Verify the engine with automated tests that encode every rule of the specification.",
       "Expose the engine through a web API and a 3D browser interface **without modifying a single "
       "file** of the original engine, and prove that it was not modified.",
       "Provide one shared, live city that many people can watch and change simultaneously, with "
       "the server as the single source of truth, and deploy it publicly.",
       "Measure the behaviour of the model (load, priority, roadworks) and the cost of its "
       "algorithms (routing, one simulation tick), and measure the real-time latency of the "
       "deployed system.",
       "Document the limitations of the engine and of the deployment honestly."),
    H(2, "Scope", "sec:scope"),
    P("The engine is a teaching-scale model. Time is discrete (one tick is one simulated minute); "
      "vehicles do not have continuous positions, speeds or accelerations; lights follow a fixed "
      "schedule and are not optimised or actuated; routing minimises driving time only. The web "
      "layer is designed for a classroom audience: one server process, one shared city kept in "
      "memory, guests with rate limits and one host who controls the clock. Calibration against "
      "real traffic data, signal optimisation and multi-server scaling are outside the scope and "
      "are discussed as future work in {sec:future}."),
    H(2, "Contributions", "sec:contrib"),
    UL("A compact, fully tested traffic engine (13 Python modules, 2 733 lines; 59 unit tests) "
       "whose core rules are expressed in 723 lines (`city.py`, `crossroad.py`, "
       "`traffic_light.py`, `street.py`, `vehicle.py`, `shortest_path.py`, `side.py`).",
       "An integration technique that wraps an unmodified engine for concurrent web use: runtime "
       "binding of the engine’s translation function, per-instance wrapping of `tick`, a "
       "recorder substituted for `heapq` to trace Dijkstra’s own execution, and one global "
       "engine lock ({sec:integration}).",
       "A server-authoritative live city over WebSockets with versioned state, idempotent "
       "actions, state coalescing for slow clients, guest limits and a host role, deployed on "
       "Railway and verified with a 16-check production test ({sec:live}, {sec:prodtest}).",
       "A reproducible experimental study (five experiments, fixed seeds) of the model and of its "
       "algorithms ({sec:results}), and an audit of eight engine behaviours ({sec:audit})."),
    H(2, "Organisation of the report", "sec:org"),
    P("{sec:background} reviews traffic simulation approaches, signal timing, shortest paths and "
      "real-time synchronisation. {sec:model} defines the model: the city graph, the light state "
      "machine, queues and priority, the tick algorithm and routing. {sec:impl} describes the "
      "implementation of the engine, the web backend, the live room, the frontend and the "
      "deployment. {sec:testing} presents the verification, {sec:results} the experimental "
      "results, and {sec:audit} the engine audit and limitations. {sec:conclusion} concludes. "
      "Appendices contain further code listings, the WebSocket protocol and instructions to "
      "reproduce every experiment."),

    # ======================================================================== 2
    H(1, "Background and Related Work", "sec:background"),
    H(2, "Approaches to traffic simulation", "sec:approaches"),
    P("Traffic models are usually classified by the level of detail at which they represent "
      "vehicles [@treiber]. **Macroscopic** models describe traffic as a continuum with density, "
      "flow and mean speed, related by conservation laws; they are efficient for large networks "
      "but do not track individual vehicles. **Microscopic** models represent every vehicle and its "
      "interaction with the vehicle ahead, for example through car-following models with "
      "continuous position and speed. **Mesoscopic** models sit between the two: vehicles are "
      "individual entities, but their movement along a link is described by aggregate rules such "
      "as a travel time and a capacity, and intersections are represented by queues."),
    P("A well-known microscopic model that is discrete in space and time is the cellular "
      "automaton of Nagel and Schreckenberg [@nagel]. A road is divided into cells that are empty "
      "or hold one vehicle with an integer speed, and every time step applies four rules in "
      "parallel: acceleration, braking to avoid the vehicle ahead, random slowing, and movement. "
      "Despite its simplicity the model reproduces spontaneous traffic jams. Its lesson for this "
      "project is methodological: a small number of local rules applied in a carefully defined "
      "order per time step is enough to produce non-trivial global behaviour, and the *order* of "
      "the rules within a step matters."),
    P("At the other end of the spectrum, SUMO (Simulation of Urban MObility) is an open-source, "
      "microscopic, multi-modal simulator designed for large road networks, with support for "
      "traffic lights, routing and coupling to external applications [@sumo]. Tools of this class "
      "are the reference for research and planning studies, but their size and configuration "
      "effort make them unsuitable as a teaching exercise in which students implement every rule "
      "themselves."),
    P("TrafficSim is deliberately at the mesoscopic level ({tab:approaches}). A street is a "
      "first-in-first-out delay line with a travel time (in minutes) and a capacity; a crossroad "
      "is a set of four point queues, one per approach, each controlled by its own light. This "
      "keeps the model small enough to implement and test completely, while still exhibiting "
      "queueing, spill-back across streets and rerouting."),
    TABLE("tab:approaches", "Levels of detail in traffic simulation and the position of TrafficSim.",
          ["Level", "Vehicle representation", "Typical time/space", "Example"],
          [["Macroscopic", "Density and flow fields; no individual vehicles",
            "Continuous (PDE) or coarse cells", "Flow models [@treiber]"],
           ["Microscopic (CA)", "One vehicle per cell, integer speed",
            "Discrete cells, 1 s steps", "Nagel–Schreckenberg [@nagel]"],
           ["Microscopic", "Position, speed and acceleration per vehicle",
            "Continuous space, small steps", "SUMO [@sumo]"],
           ["Mesoscopic (this work)", "Individual vehicles in link queues",
            "Links with travel time; 1-minute ticks", "TrafficSim"]],
          widths=[0.2, 0.33, 0.25, 0.22]),
    H(2, "Traffic signal timing", "sec:signals"),
    P("A fixed-time traffic signal repeats a *cycle* divided into *phases*; each phase gives right "
      "of way to a group of movements. Between conflicting phases an intergreen period — an "
      "amber (yellow) interval, often followed by an all-red interval — clears the "
      "intersection. Webster’s classic study derived an approximately optimal cycle length "
      "from the lost time per cycle and the flow ratios of the critical approaches [@webster]:"),
    EQ("eq:webster", "C₀ = (1.5 L + 5) / (1 − Y)"),
    P("where C₀ is the cycle length in seconds, L the total lost time per cycle in seconds and "
      "Y the sum of the critical flow ratios. TrafficSim does not optimise its timing: every light "
      "follows the fixed schedule Green 3, Yellow 1, Red 5 minutes, and the two axes of a "
      "crossroad are offset so that the cycle is 9 minutes with one all-red minute "
      "({sec:light}). Equation {eq:webster} is nevertheless a useful reference point when the "
      "results of {sec:results} are interpreted: waiting at red is the dominant component of trip "
      "time in this model, which is exactly the quantity that signal optimisation targets."),
    H(2, "Shortest paths", "sec:sp-background"),
    P("Route choice in TrafficSim is a single-source shortest-path problem on a directed graph "
      "with non-negative edge weights, for which Dijkstra’s algorithm is the classical "
      "solution [@dijkstra]. The algorithm keeps a tentative distance for every node, repeatedly "
      "settles the unsettled node with the smallest tentative distance, and relaxes its outgoing "
      "edges. Because weights are non-negative, a settled node’s distance is final. With a "
      "binary-heap priority queue the running time is O((V + E) log V) for V nodes and E edges "
      "[@cormen]. Python’s standard `heapq` module provides a binary min-heap on a list; it "
      "has no decrease-key operation, so the usual implementation pushes a new entry when a "
      "distance improves and discards outdated entries when they are popped (*lazy deletion*), as "
      "described in the module’s documentation [@heapq]. TrafficSim’s "
      "`find_shortest_path` follows exactly this pattern ({sec:routing})."),
    H(2, "Real-time state synchronisation on the web", "sec:sync"),
    P("Showing one simulation to many browsers requires a channel on which the server can push "
      "updates without being asked. The WebSocket protocol provides a full-duplex, message-based "
      "channel over a single TCP connection, opened by an HTTP Upgrade handshake and therefore "
      "compatible with ordinary web infrastructure, including TLS (`wss://`) [@rfc6455]."),
    P("Two broad strategies exist for keeping several participants consistent. In a "
      "*peer-simulated* design, every client runs the simulation and only inputs are exchanged; "
      "this saves bandwidth but requires bit-exact determinism on every device. In a "
      "*server-authoritative* design, one server owns the state and the only clock; clients send "
      "*intents* and display the states they receive. The second design is simpler and robust to "
      "heterogeneous devices, at the cost of sending state snapshots. TrafficSim uses the "
      "server-authoritative design because the engine is Python code that runs only on the server, "
      "and because correctness (every screen shows the engine’s real state) matters more than "
      "bandwidth at classroom scale. Three supporting techniques are used: a monotonically "
      "increasing *state version* so that a client can drop out-of-order snapshots; *idempotent "
      "actions* identified by a client-made id, so that a retry after a reconnect is never applied "
      "twice; and *coalescing*, so that a slow client receives only the newest snapshot."),
    P("The implementation relies on widely used open-source frameworks: FastAPI for the Python "
      "web API and WebSocket endpoint [@fastapi], React for the user interface [@react], three.js "
      "for WebGL rendering [@threejs], and the Railway platform for container hosting [@railway]."),

    # ======================================================================== 3
    H(1, "System Model and Design", "sec:model"),
    P("This chapter defines the simulation model independently of the web layer. Every rule is "
      "given with the location of the code that implements it; the code is analysed further in "
      "{sec:impl}. {fig:uml} shows the classes of the engine and their relations."),
    FIG("fig:uml", "fig1-uml-engine.png",
        "UML class diagram of the original TrafficSim engine (`TrafficSim/*.py`). A City "
        "composes crossroads, one-way streets and the vehicle register; each Crossroad owns four "
        "TrafficLight objects with queues.", 1.0),
    H(2, "The city as a graph", "sec:graph"),
    P("A city is a grid of W×H crossroads with coordinates (x, y), where (0, 0) is the "
      "top-left corner, x grows to the East and y grows to the South (`city.py:31-34`). Every pair "
      "of horizontally or vertically neighbouring crossroads is joined by **two one-way streets**, "
      "one in each direction (`city.py:36-43`). The city is therefore a directed graph G = (V, E) "
      "with |V| = W·H nodes and"),
    EQ("eq:edges", "|E| = 2[(W − 1)H + W(H − 1)] = 4WH − 2W − 2H"),
    P("directed edges. For the 5×5 city used in most experiments this gives 25 nodes and 80 "
      "streets; for a 40×40 city, 1 600 nodes and 6 240 streets, which matches the counts "
      "reported by the engine in {tab:e4}. Since every node has at most four outgoing edges, "
      "|E| < 4|V|, so the graph is sparse. The default parameters of the model are listed in "
      "{tab:defaults}."),
    TABLE("tab:defaults", "Default parameters of the model (`city.py:11-14`, `traffic_light.py:22-24`).",
          ["Parameter", "Default", "Meaning"],
          [["Travel time", "1 min", "Minutes needed to drive along a street"],
           ["Street capacity", "100 vehicles", "Maximum number of vehicles on one street"],
           ["Flow", "2 vehicles/min", "Vehicles a green light releases per minute"],
           ["Queue capacity", "50 vehicles", "Vehicles that can wait at one light"],
           ["Green / Yellow / Red", "3 / 1 / 5 min", "Duration of each light state"]],
          widths=[0.25, 0.22, 0.53]),
    H(2, "Traffic light state machine", "sec:light"),
    P("Each crossroad has four lights, one per side (North, East, South, West). The light on a "
      "side controls the queue of vehicles **arriving from** that side. A light is a three-state "
      "machine (Green → Yellow → Red → Green) with a counter `minutes_in_state`; "
      "on every tick the counter is incremented, and when it exceeds the duration of the current "
      "state the light moves to the next state and the counter restarts at 1 ({fig:fsm}, "
      "{lst:light}). The number of regular vehicles a light may release in a minute is its "
      "*release limit*: `flow` on green, `flow // 2` (rounded down) on yellow and 0 on red."),
    FIG("fig:fsm", "fig3-light-state-machine.png",
        "Traffic light state machine (`traffic_light.py`). Transitions fire when "
        "`minutes_in_state` exceeds the duration of the current state.", 0.82),
    CODE("lst:light", "TrafficSim/traffic_light.py", [(14, 24), (42, 55)],
         "State order, timing constants, the transition rule and the release limit."),
    P("The lights of a crossroad alternate per axis. North and South start Green; East and West "
      "start Red with one minute already elapsed (`crossroad.py:23-31`). With Green + Yellow = 4 "
      "minutes but Red = 5 minutes, the resulting phase plan has a period of 9 minutes and one "
      "minute in which every light is red ({tab:phases}). This all-red minute acts as a clearance "
      "interval; only priority vehicles can move in it."),
    TABLE("tab:phases", "Phase plan of every crossroad over two cycles (G = Green, Y = Yellow, R = Red).",
          ["Minute", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13", "14", "15",
           "16", "17", "18"],
          [["N / S", "G", "G", "G", "Y", "R", "R", "R", "R", "R", "G", "G", "G", "Y", "R", "R", "R",
            "R", "R"],
           ["E / W", "R", "R", "R", "R", "G", "G", "G", "Y", "R", "R", "R", "R", "R", "G", "G", "G",
            "Y", "R"]],
          widths=[0.1] + [0.05] * 18, small=True),
    P("The phase plan fixes the capacity of each approach. Per 9-minute cycle, a light with flow q "
      "releases 3q vehicles on green and ⌊q/2⌋ on yellow, so its saturation throughput is"),
    EQ("eq:throughput", "s = (3q + ⌊q/2⌋) / 9  vehicles per minute,  "
                        "s(q = 2) = 7/9 ≈ 0.78 vehicles per minute"),
    P("With the default flow of 2 this is 7 vehicles per cycle, a value that is checked directly "
      "by the engine test `test_green_then_yellow_releases_seven_vehicles`. Because a street "
      "with travel time 1 can deliver vehicles every minute, the lights — not the streets "
      "— are the bottleneck of the default city, which is consistent with the dominance of "
      "waiting time observed in {sec:e1}."),
    H(2, "Queues, capacity and priority vehicles", "sec:queues"),
    P("Every light holds a bounded queue (default capacity 50). Regular vehicles join at the back "
      "and leave from the front: the queue is first in, first out. A priority vehicle (for example "
      "an ambulance) is inserted at the front (`traffic_light.py:68-71`) and may leave **without** "
      "a release slot, that is even on red, but it still respects capacity: if the street it needs "
      "is full, it waits ({lst:release}). Three further rules complete the queueing model:"),
    UL("**Entry side.** A new vehicle is placed at the light *opposite* to its first move, as if it "
       "had just driven straight in: a vehicle whose first move is East waits at the West light "
       "(`city.py:152-155`).",
       "**Arrival side.** A vehicle that reaches the end of a street joins the light of the next "
       "crossroad on the side facing where it came from (`city.py:239-240`); if that queue is "
       "full, it waits at the end of the street and the vehicles behind it cannot overtake "
       "(`city.py:259-264`).",
       "**Head-of-line blocking.** If the vehicle at the front of a queue cannot leave (its "
       "street is full, or it has no route), the whole queue behind it waits "
       "(`crossroad.py:73-80`)."),
    P("A consequence of the per-approach lights is that a vehicle obeys the light of the side it "
      "*arrived* from, whatever direction it leaves in. The model therefore has no separate "
      "turning phases: right of way depends only on the axis of arrival."),
    CODE("lst:release", "TrafficSim/crossroad.py", [(64, 91)],
         "Releasing vehicles from one light: slots, priority vehicles, full streets and "
         "head-of-line blocking."),
    H(2, "The tick algorithm", "sec:tick"),
    P("Time advances in ticks of one minute. `City.tick` performs four steps in a fixed order "
      "({fig:tick}, {lst:tick}): (0) every vehicle counts the minute as driving or waiting, using "
      "its state *before* anything moves; (1) every light advances its state machine; (2) every "
      "street advances its vehicles by one minute, and vehicles that reach the end either arrive "
      "or join the next queue; (3) every crossroad releases vehicles from the front of its queues "
      "onto their next street."),
    FIG("fig:tick", "fig4-tick.png",
        "One simulated minute: the steps of `City.tick()` (`city.py:205-224`).", 0.7),
    CODE("lst:tick", "TrafficSim/city.py", [(205, 224)], "`City.tick`: one simulated minute."),
    P("The order of the steps guarantees an important invariant: a vehicle released onto a street "
      "in step 3 can only advance in step 2 of the *next* minute, so **no vehicle can traverse two "
      "streets in one minute**. Conversely, a vehicle that reaches the end of a street in step 2 "
      "can be released in step 3 of the same minute if its light allows it. Lights change before "
      "release, so the colour used in step 3 is the colour of the current minute. The cost of one "
      "tick is linear in the size of the city and in the number of registered vehicles: "
      "O(|V| + |E| + N), where N counts every vehicle ever added, because the register is never "
      "pruned (audit item A1, {sec:audit})."),
    H(2, "Routing with Dijkstra’s algorithm", "sec:routing"),
    P("Each vehicle follows a planned path computed by `find_shortest_path` ({lst:dijkstra}). The "
      "weight of a street is its travel time; closed streets are skipped. The function uses a "
      "binary heap of (distance, position) tuples with lazy deletion: a `visited` set discards "
      "stale entries, and the search stops as soon as the goal is popped. If the goal is "
      "unreachable the function returns `([], None)`. Ties are broken deterministically by the "
      "tuple order of (distance, (x, y))."),
    CODE("lst:dijkstra", "TrafficSim/shortest_path.py", [(9, 56)],
         "Dijkstra’s algorithm with a binary heap and lazy deletion (complete function)."),
    P("**Complexity.** Each node is settled at most once and each of its at most four outgoing "
      "edges is relaxed once, so at most |E| entries are pushed onto the heap; every push and pop "
      "costs O(log |E|) = O(log |V|). The running time is therefore"),
    EQ("eq:dijkstra", "T(V, E) = O((|V| + |E|) log |V|) = O(|V| log |V|)  for the grid, since |E| < 4|V|"),
    P("The memory use is O(|V| + |E|) for the distance and predecessor maps and the heap. "
      "Routes are planned when a vehicle is added and **replanned for every vehicle on its way** "
      "whenever a road is closed, reopened or changed (`city.py:169-192`); a vehicle on a street "
      "replans from the end of that street. A road change therefore costs O(A·|V| log |V|) "
      "for A active vehicles. The edge weight ignores queues and lights, so the planned route is "
      "the shortest *driving* route, not necessarily the fastest trip (audit item A7). Measured "
      "query times are reported in {sec:e4}."),

    # ======================================================================== 4
    H(1, "Implementation", "sec:impl"),
    H(2, "The engine modules", "sec:modules"),
    P("The original engine is a Python program that uses only the standard library (`heapq`, "
      "`dataclasses`, `enum`). Its 13 modules total 2 733 lines including comments and blank "
      "lines; the tests add 632 lines. {tab:modules} lists the modules. The seven core modules "
      "implement the model of {sec:model}; the remaining modules implement the bilingual "
      "(English/Arabic) console interface, which offers numbered menus for beginners and a typed "
      "command language for advanced users."),
    TABLE("tab:modules", "Modules of the original engine (`TrafficSim/`), lines including comments and blanks.",
          ["Module", "Lines", "Responsibility"],
          [["`city.py`", "264", "Grid construction, vehicle register, roadworks, replanning, the tick"],
           ["`crossroad.py`", "111", "Four lights per crossroad, releasing vehicles onto streets"],
           ["`traffic_light.py`", "79", "Light state machine, release limit, bounded queue"],
           ["`street.py`", "65", "One-way street: travel time, capacity, closed flag, vehicles"],
           ["`vehicle.py`", "84", "Vehicle data, route history, driving/waiting time"],
           ["`shortest_path.py`", "56", "Dijkstra’s algorithm on the city graph"],
           ["`side.py`", "64", "North/East/South/West, steps and direction helpers"],
           ["`main.py`", "118", "Program start, arguments, language choice"],
           ["`menu.py`", "454", "Numbered menus and the three demonstrations"],
           ["`commands.py`", "200", "Advanced command mode (parser and commands)"],
           ["`reports.py`", "201", "Status, map, statistics and route printing"],
           ["`texts.py`", "731", "Every text in English and Arabic"],
           ["`arabic_display.py`", "306", "Right-to-left Arabic output in the Windows console"],
           ["**Total**", "**2 733**", "13 modules; tests: `tests/test_traffic_sim.py`, 632 lines, 59 tests"]],
          widths=[0.24, 0.1, 0.66]),
    H(2, "Integrating the engine without modifying it", "sec:integration"),
    P("A hard requirement of the web work was that the original project stays exactly as it is. "
      "The backend (`web/backend/app/`, 2 829 lines including tests) therefore imports the engine "
      "as a library and adapts it from the outside. Four techniques were needed."),
    P("**1. Importing the flat modules.** The engine uses flat imports (`from crossroad import "
      "Crossroad`), so `engine.py` puts the `TrafficSim/` folder on `sys.path` and imports the "
      "original modules ({lst:engine}). No file is copied."),
    CODE("lst:engine", "web/backend/app/engine.py", [(31, 52), (89, 102)],
         "Importing the original modules, the global engine lock, and the runtime binding of the "
         "translation function."),
    P("**2. Bilingual messages by runtime binding.** The engine formats every event and error "
      "immediately with `texts.t(key, **values)` in a *global* current language. A web server "
      "with many users needs each message in both languages at any time. The adapter replaces the "
      "name `t` inside the `city`, `crossroad` and `vehicle` modules with `tracked_t`, which calls "
      "the original `t` and returns a `Msg`: a subclass of `str` with exactly the same text that "
      "also remembers the key and the values. Engine code that prints or compares the text sees "
      "no difference, while the web layer can render the same message again in the other "
      "language. The source files are untouched; only module attributes are rebound at run time."),
    P("**3. Recording without changing behaviour.** To record events and per-minute metrics, the "
      "`Simulation` class wraps `tick` *per instance* (`simulation.py:91-102`): the bound method "
      "of one `City` object is replaced by a closure that calls the original and then records, "
      "while the class `City.tick` stays unchanged. To show Dijkstra’s execution step by "
      "step, `shortest_path_traced` temporarily points the module-level name `heapq` of "
      "`shortest_path` at a recorder that forwards every call to the real `heapq` and notes each "
      "push and pop (`simulation.py:245-276`, Appendix A). The trace is thus the algorithm’s "
      "own execution, not a re-implementation."),
    P("**4. One engine lock.** Because the language is a module global and the command mode "
      "prints to standard output, every call into the engine is made while holding one "
      "re-entrant lock, `ENGINE_LOCK` (`engine.py:52`). This serialises engine work, which is "
      "acceptable because a tick takes well under a millisecond ({sec:e5})."),
    H(2, "Web API and private sessions", "sec:api"),
    P("`main.py` exposes a REST API built with FastAPI [@fastapi]. Each browser can create a "
      "private *session* that holds its own `City`; at most 200 sessions are kept in memory and "
      "the least recently used are dropped first (`main.py:29`). Every request returns a full, "
      "versioned JSON snapshot serialised from the engine objects: crossroads with their four "
      "lights and queues, streets with load and closed flag, vehicles with route, planned path, "
      "times and status, and recent events. The API covers creating cities, adding vehicles, "
      "previewing a route, ticking, running until all vehicles arrive, roadworks, street and "
      "light settings, the traced shortest path, per-minute history, the original command mode "
      "and the console demonstrations. Errors raised by the engine (`ValueError`) are returned as "
      "HTTP 400 with a localised message. The shared live city can be *read* through the same "
      "routes, but every write to it is refused with HTTP 403 `live_readonly` "
      "(`main.py:119-124`), so the WebSocket path with its checks is the only way to change it."),
    H(2, "The shared live city", "sec:live"),
    P("The live city implements the server-authoritative design of {sec:sync}. {fig:arch} shows "
      "the architecture and {fig:seq} the message sequence when a guest adds a vehicle."),
    FIG("fig:arch", "fig2-architecture.png",
        "System architecture: browser clients, the Railway edge, the single FastAPI process and "
        "the unchanged engine. Only the server’s clock task advances the shared city.", 1.0),
    P("**Ownership and clock.** One `LiveRoom` object, created in FastAPI’s `lifespan` "
      "handler, owns one `Simulation` — a 7×5 showcase city that starts with 18 vehicles "
      "and one ambulance. An asyncio task is the only code that advances its time: it sleeps "
      "1/speed seconds (speeds 0.5, 1, 2 and 4), ticks the engine in a worker thread under "
      "`ENGINE_LOCK`, and broadcasts the new state ({lst:clock}). When nobody is connected or the "
      "host has paused, the clock does nothing. If fewer than 8 vehicles are on their way, the "
      "server adds 4 ambient vehicles so that the city never looks empty, and when the vehicle "
      "register reaches 2 000 entries the city is renewed (a mitigation of audit item A1)."),
    CODE("lst:clock", "web/backend/app/live.py", [(169, 190)],
         "The live clock: the only code that advances the shared city’s time."),
    P("**Intents, versions and idempotency.** Browsers never simulate. They send *actions* such as "
      "`add_vehicle` or `roadworks`, each with a unique id. The server first looks the pair "
      "(client, id) up in an LRU map of the last 3 000 answers; a repeated id receives the "
      "original answer and is not applied again ({lst:dedupe}). Otherwise the action is checked "
      "(types, ranges, permissions and guest limits), applied to the engine under the lock, and "
      "answered with an `ack`. Every change increments `Simulation.version`, and every state "
      "message carries that version."),
    CODE("lst:dedupe", "web/backend/app/live.py", [(376, 394)],
         "Handling an action: de-duplication by (client, action id), acknowledgement and broadcast."),
    FIG("fig:seq", "fig5-live-sequence.png",
        "Live city sequence: one guest adds a vehicle and every browser receives the new state "
        "(`live.py`, `live/client.ts`).", 1.0),
    P("**Slow clients.** Each participant has an outbox and a writer task. Small messages "
      "(acknowledgements, feed items, presence) are queued in order, while state messages are "
      "*coalesced*: if a newer state is ready before the previous one was sent, only the newest is "
      "kept (`live.py:118-126`). A send that takes more than 10 s closes that connection with code "
      "4408, and the browser reconnects. Each broadcast is trimmed to all active vehicles, the 30 "
      "newest arrived vehicles and the 80 newest events, so its size does not grow with the age "
      "of the city."),
    P("**Permissions and limits.** Whoever connects with the secret host key (compared in "
      "constant time with `hmac.compare_digest`) is the host and may pause, change speed, step, "
      "reset, build a new city, toggle ambient traffic, change streets and lights and reopen all "
      "roads. Guests may add vehicles and close or reopen roads within the limits of "
      "{tab:limits}. Browser connections from a foreign `Origin` are refused."),
    TABLE("tab:limits", "Limits enforced by the server for the live city (`live.py:42-57`).",
          ["Limit", "Value", "Setting"],
          [["People in the room", "150", "`TRAFFICSIM_MAX_PARTICIPANTS`"],
           ["Connections from one IP address", "12", "`TRAFFICSIM_MAX_PER_IP`"],
           ["Active vehicles in the city", "120", "`TRAFFICSIM_MAX_ACTIVE`"],
           ["Vehicle register before renewal", "2 000", "`TRAFFICSIM_MAX_REGISTER`"],
           ["Active vehicles per guest", "6", "constant"],
           ["Time between two vehicles from one guest", "1.5 s", "constant"],
           ["Time between two road changes from one guest", "4 s", "constant"],
           ["Roads closed by guests at once", "3", "constant"],
           ["Size of one client message", "4 096 bytes", "constant"]],
          widths=[0.5, 0.18, 0.32]),
    P("**Persistence.** The live city is kept in memory only; there is no database. A redeploy or "
      "restart builds a fresh city, every browser reconnects and receives it in its `welcome` "
      "message, and nicknames survive because they are stored in the browsers. This is a "
      "deliberate choice for a classroom demonstration: no personal data is stored on the server."),
    H(2, "Frontend", "sec:frontend"),
    P("The frontend (`web/frontend/src/`, 11 703 lines of TypeScript/TSX) is a single-page "
      "application built with React [@react] and rendered in 3D with three.js [@threejs] through "
      "React Three Fiber ({tab:stack}). The design rule is that **the city only shows the "
      "engine’s state**: roads, lights, queues and vehicles come from the snapshot, and "
      "vehicles are interpolated only between two real positions returned by the server (a queue "
      "slot, or the progress along a street computed from `minutesLeft` and `travelTime`). "
      "Buildings, parks and trees are decoration generated from a seeded hash and are never sent "
      "to the engine. Buildings, trees, lights, stop bars and cars are drawn as instanced meshes. "
      "The interface offers five layers (City, Heat, Routes, Graph, Dijkstra), tools to add "
      "vehicles and close roads, inspection cards, scenarios, an eight-step presentation mode, "
      "English and Arabic with right-to-left layout, and an automatic fallback to a 2D map when "
      "WebGL is unavailable. {fig:city} and {fig:trace} show the local build and {fig:prod} the "
      "deployed live city."),
    TABLE("tab:stack", "Technology stack and versions (as installed).",
          ["Layer", "Technology"],
          [["Engine", "Python, standard library only (`heapq`, `dataclasses`, `enum`)"],
           ["Backend", "FastAPI 0.167.0, Uvicorn 0.56.0, Pydantic 2.14.4 (production image, Python 3.13-slim)"],
           ["Frontend", "React 19.3, TypeScript 7.0, Vite 8.4, Tailwind CSS 4.3, zustand 5.1"],
           ["3D", "three.js 0.187, @react-three/fiber 9.8, @react-three/drei 10.7"],
           ["Other UI", "motion 15, recharts 3.11, qrcode 1.5"],
           ["Tests", "unittest (engine), pytest (backend), Vitest 5.1 (frontend)"],
           ["Hosting", "Railway, Docker build, 1 replica, region europe-west4, HTTPS (Let’s Encrypt)"]],
          widths=[0.18, 0.82]),
    FIG("fig:city", "02-city.jpg",
        "The 3D city view (local build): roads, signal poles and stop bars coloured by the engine’s "
        "light states, queues and vehicles; buildings are decoration.", 0.8),
    FIG("fig:trace", "07-dijkstra-trace.jpg",
        "The Dijkstra layer replaying the recorded execution of the original `find_shortest_path`: "
        "settled crossroads are labelled with their distance and the final route is drawn.", 0.8),
    P("**The live client.** `live/client.ts` keeps one WebSocket open and reopens it after a drop "
      "with exponential back-off — 0.5, 1, 2, 4 and at most 8 s, with ±20 % jitter. When "
      "the socket opens again it re-sends every unanswered action *with the same id*, which the "
      "server’s de-duplication turns into a safe retry. A state whose version is lower than "
      "the one already shown is ignored, so a late message can never move the city backwards on "
      "screen ({lst:client}). An action without an answer after 15 s fails with a message."),
    CODE("lst:client", "web/frontend/src/live/client.ts", [(224, 245)],
         "Browser side: re-sending pending actions, back-off with jitter, and the version guard.",
         lang="ts"),
    FIG("fig:prod", "prod-live-desktop-ar.jpg",
        "The deployed live city on a desktop browser in Arabic: a guest’s vehicle card "
        "(left), the shared 3D city, and the live panel with presence and the activity feed (right).",
        0.85),
    H(2, "Deployment", "sec:deploy"),
    P("The application is deployed on Railway [@railway] as one Docker image built from "
      "`web/Dockerfile` with the repository root as build context: a Node 22 stage builds the "
      "frontend, and a Python 3.13-slim stage copies the unchanged `TrafficSim/` folder, the "
      "backend and the built frontend, and runs Uvicorn with **exactly one worker** as a non-root "
      "user ({tab:deploy}). One process serves the API, the WebSocket and the static files. The "
      "single replica is not an accident: the live city lives in the memory of one process, and a "
      "second replica would create a second, different city ({sec:scaling})."),
    TABLE("tab:deploy", "Deployment record.",
          ["Item", "Value"],
          [["Public URL", "https://trafficsim-web-production.up.railway.app"],
           ["Join link (QR code)", "https://trafficsim-web-production.up.railway.app/?join"],
           ["Source", "https://github.com/mohammadNafia/TrafficSim-"],
           ["Build", "`web/Dockerfile` (Node 22 builds the frontend; Python 3.13-slim runs it)"],
           ["Process", "`uvicorn app.main:app --workers 1 --proxy-headers`"],
           ["Replicas / region", "1 / europe-west4"],
           ["Health check", "`GET /api/health`, restart policy ON_FAILURE (5 retries)"],
           ["TLS", "Let’s Encrypt certificate for `*.up.railway.app`; WebSocket over `wss://`"],
           ["Secrets", "`TRAFFICSIM_HOST_KEY` only in the platform’s variables, never committed"]],
          widths=[0.25, 0.75]),

    # ======================================================================== 5
    H(1, "Testing and Verification", "sec:testing"),
    P("Verification was organised in layers, from the engine’s rules up to the deployed "
      "system. All test runs reported here were performed on 11 December 2026. {tab:tests} "
      "summarises the results."),
    TABLE("tab:tests", "Summary of automated and production tests.",
          ["Level", "Tool / command", "Result"],
          [["Engine unit tests", "`python -m unittest discover -s tests` in `TrafficSim/`", "59 tests OK"],
           ["Engine unchanged", "SHA-256 of 25 original files before and after the web work", "25 / 25 identical"],
           ["Backend", "`pytest` in `web/backend` (41 test functions, some parametrised)", "48 passed"],
           ["Frontend", "`tsc -b`; `vitest run`; Vite production build", "clean; 11 passed; build OK"],
           ["Production", "Multi-client WSS test against the public URL", "16 / 16 checks passed"],
           ["QR code", "Independent decoding with OpenCV", "decodes to the join URL"]],
          widths=[0.2, 0.55, 0.25]),
    H(2, "Engine unit tests", "sec:enginetests"),
    P("The 59 engine tests are grouped by rule ({tab:enginetests}). They check the light cycle and "
      "the per-axis alternation, the entry and arrival sides, flow on green and yellow (including "
      "the 7 vehicles per cycle of {eq:throughput}), full streets and full queues, priority "
      "vehicles passing red while respecting capacity, roadworks in both directions with "
      "rerouting, Dijkstra on small grids, statistics, the command line, the translations and the "
      "Arabic console display."),
    SPECIAL("engine_tests_table"),
    H(2, "Proof that the engine was not modified", "sec:hashes"),
    P("The SHA-256 digests of 25 files of the original project were recorded before the web work "
      "and compared afterwards: 25 of 25 were identical. The 59 engine tests pass both before and "
      "after. Together with the integration technique of {sec:integration}, this shows that every "
      "rule executed by the web application is the original engine’s code."),
    H(2, "Backend tests", "sec:backendtests"),
    P("The backend suite has 41 test functions — 28 in `test_api.py` and 13 in "
      "`test_live.py` — which expand to 48 test cases through parametrisation; all 48 pass. "
      "The API tests cover response shapes and limits up to a 20×20 city, entry-side waiting, "
      "priority vehicles passing red, flow per light state, full streets and queues, rerouting "
      "and unreachable destinations, localised errors and concurrent sessions. **Parity tests** "
      "run the original console program as a subprocess on its own command script "
      "(`data/test-cases.txt`) and on a demonstration script, in English and in Arabic, and "
      "require the web command mode to produce the same output line by line. The 13 live-city "
      "tests are listed in {tab:livetests}."),
    TABLE("tab:livetests", "Tests of the live city (`web/backend/tests/test_live.py`).",
          ["Test function", "What it verifies"],
          [["`test_welcome_and_late_join_get_the_same_authoritative_state`", "Early and late joiners receive the same state"],
           ["`test_vehicle_added_by_one_client_reaches_every_client`", "An action by one client is broadcast to all"],
           ["`test_repeated_action_id_is_applied_once`", "Idempotency of actions"],
           ["`test_guests_cannot_use_host_actions`", "Host-only actions refused with `not_host`"],
           ["`test_host_controls_the_clock_and_the_city`", "Host actions work"],
           ["`test_wrong_host_key_is_a_guest`", "A wrong key gives a guest"],
           ["`test_rest_cannot_change_the_live_city_but_can_read_it`", "REST is read-only for the live city"],
           ["`test_invalid_input_is_rejected_with_a_reason`", "Validation of positions and types"],
           ["`test_rate_limit_and_personal_limit`", "1.5 s interval and 6 active vehicles per guest"],
           ["`test_city_capacity_limit`", "120 active vehicles in the city"],
           ["`test_guest_road_closures_are_limited_and_reroute`", "At most 3 guest closures; rerouting"],
           ["`test_foreign_origin_is_refused`", "Cross-origin WebSocket refused"],
           ["`test_concurrent_adds_from_many_clients_are_all_applied`", "Five concurrent senders"]],
          widths=[0.58, 0.42], small=True),
    H(2, "Frontend tests", "sec:fronttests"),
    P("The TypeScript compiler (`tsc -b`) reports no errors, the 11 Vitest tests pass (map "
      "geometry, and a check that English and Arabic have the same translation keys and "
      "placeholders), and the Vite production build succeeds. There is **no** automated "
      "end-to-end browser test suite; the user interface was checked by hand in Chrome at desktop, "
      "tablet and phone widths in both languages."),
    H(2, "Production multi-client test", "sec:prodtest"),
    P("A script (`deliverables/assets/verification/prodtest.py`) connected to the public URL over "
      "`wss://` from the development machine with eight simultaneous clients, a host and extra "
      "clients, and performed the 16 checks of {tab:prodtest}; all passed. The raw results are "
      "stored in `production-multiclient-test.json`."),
    SPECIAL("prod_checks_table"),
    P("In addition, `GET /api/health` answered 200, plain HTTP was redirected to HTTPS with "
      "status 301, and the live city was checked by hand in a desktop browser in Arabic and in "
      "two phone-size views side by side, both connected to the same city at the same minute."),
    H(2, "QR code verification", "sec:qr"),
    P("The QR code used to invite the audience encodes the join link "
      "`https://trafficsim-web-production.up.railway.app/?join`. It was generated at 2 048 px "
      "with error-correction level H and decoded independently with OpenCV from the PNG at full "
      "size, from a version down-scaled to 300 px and from the rasterised SVG; every decoding "
      "gave the join URL, which answers with HTTP 200."),
    H(2, "What was not tested", "sec:nottested"),
    UL("**150 concurrent users were not tested.** The room accepts up to 150 people, but the "
       "production test used 8–12 clients. Behaviour at the limit is estimated in "
       "{sec:scaling}, not measured.",
       "No automated end-to-end browser tests; no frame-rate figure is claimed for the 3D view, "
       "because the test browser throttled animation frames.",
       "Latency was measured from one location on one day; it depends on the network between "
       "the viewer and the region europe-west4 and is not a guarantee.",
       "Multi-replica operation, persistence across restarts and long-running stability (hours "
       "of continuous operation) were not tested; the design excludes the first two."),

    # ======================================================================== 6
    H(1, "Results and Discussion", "sec:results"),
    H(2, "Experimental setup", "sec:setup"),
    P("Five experiments (E1–E5) were run directly on the **original engine**, without any web "
      "code, by the script `web/deliverables/assets/data/experiments.py`; the results are stored "
      "in `results.json` next to it. Random trips are generated with Python’s `random.Random` "
      "and the fixed seeds 1–5, so the simulation results are exactly reproducible (Appendix "
      "C). Unless stated otherwise the city uses the defaults of {tab:defaults}: all vehicles are "
      "added at minute 0 and the city is ticked until every vehicle has arrived, and results are "
      "means over the five seeds. Timing experiments (E4, E5) report medians measured with "
      "`time.perf_counter` on the development machine (Windows 11, Python 3.14.0); they depend on "
      "the machine and are indicative only."),
    H(2, "E1 — Effect of load", "sec:e1"),
    P("A 5×5 city receives N random trips (N = 10 … 160) at minute 0. {tab:e1} and "
      "{fig:e1} report the mean minutes until the city is clear, and the mean trip time split "
      "into driving and waiting."),
    TABLE("tab:e1", "E1: load on a 5×5 city (means over seeds 1–5; times in minutes).",
          ["Vehicles", "Minutes to clear", "Avg. trip", "Avg. driving", "Avg. waiting", "Waiting share"],
          [["10", "11.4", "6.82", "3.06", "3.76", "54.6 %"],
           ["20", "15.2", "7.26", "3.16", "4.10", "56.7 %"],
           ["40", "17.8", "7.38", "3.12", "4.25", "57.7 %"],
           ["80", "21.8", "7.99", "3.20", "4.79", "59.9 %"],
           ["160", "29.8", "10.43", "3.31", "7.12", "68.2 %"]]),
    FIG("fig:e1", "chart-e1-load.png",
        "E1: mean trip time split into driving (blue) and waiting (orange) for 10–160 vehicles "
        "on a 5×5 city.", 0.7),
    P("**Driving time is almost constant.** Between 10 and 160 vehicles the mean driving time "
      "varies only between 3.06 and 3.31 minutes. This is expected: with travel time 1, the "
      "driving time of a vehicle equals the number of streets on its route, which is the "
      "Manhattan distance between start and destination. For start and destination drawn "
      "uniformly and independently on a 5×5 grid, the expected distance per axis is "
      "(n² − 1)/(3n) = 1.6 for n = 5, i.e. 3.2 in total, or 3.2 · 25/24 ≈ 3.33 "
      "when start and destination must differ, as in the experiment. The measured means lie close "
      "to this value, which is a useful sanity check of both the routing and the time accounting."),
    P("**Waiting dominates and grows with load.** Even at the lowest load more than half of the "
      "trip (54.6 %) is spent waiting, because a vehicle usually reaches a light that is not green "
      "for its axis: in the 9-minute cycle each axis is green for only 3 minutes "
      "({tab:phases}). As the load grows, vehicles also wait behind other vehicles, since a light "
      "releases at most 7 vehicles per cycle ({eq:throughput}). Between 80 and 160 vehicles the "
      "mean waiting time rises from 4.79 to 7.12 minutes and the waiting share from 59.9 % to "
      "68.2 %; the mean trip grows by 53 % (6.82 → 10.43 minutes) over a 16-fold increase in "
      "load, and the time to clear the city from 11.4 to 29.8 minutes. The model therefore "
      "reproduces the qualitative signature of signalised networks: travel time is insensitive to "
      "demand at low load and increasingly dominated by queueing delay as demand approaches the "
      "capacity of the intersections."),
    H(2, "E2 — Priority vehicles", "sec:e2"),
    P("A 5×5 city receives 80 random trips, each a priority vehicle with probability 10 %. Over "
      "the five seeds this produced 42 priority and 358 regular vehicles ({tab:e2})."),
    TABLE("tab:e2", "E2: waiting time of priority and regular vehicles (5×5 city, 80 vehicles, "
          "10 % priority, seeds 1–5).",
          ["Vehicle type", "Count", "Mean waiting (min)", "Median waiting (min)"],
          [["Priority", "42", "1.00", "1"],
           ["Regular", "358", "4.84", "5"]]),
    P("Priority vehicles waited exactly one minute on average and in median, against 4.84 "
      "minutes (median 5) for regular vehicles. The remaining minute is a consequence of the tick "
      "order ({sec:tick}): a new vehicle is in a queue at the start of its first tick, so step 0 "
      "counts that minute as waiting before step 3 releases it. Afterwards a priority vehicle "
      "that reaches a crossroad in step 2 is released in step 3 of the same minute, whatever the "
      "colour, so no further waiting is counted unless the next street is full or another "
      "priority vehicle is ahead. One minute is therefore the floor for any vehicle in this "
      "model. With 42 priority vehicles, a mean of 1.00 minute means that every one of them waited "
      "exactly this floor: none was delayed by a full street or by another priority vehicle. The "
      "experiment therefore did not exercise the case of several ambulances in one queue, where "
      "the last-in-first-out ordering of audit item A2 would matter."),
    H(2, "E3 — Roadworks", "sec:e3"),
    P("For each seed, 60 random trips were generated on a 5×5 city and the trips starting or "
      "ending at the centre crossroad (2, 2) were removed. The same trips were then run twice: "
      "with all roads open, and with the four roads around (2, 2) closed, which removes the centre "
      "from the graph ({tab:e3}, {fig:e3})."),
    TABLE("tab:e3", "E3: effect of closing the four roads around (2, 2) (means over seeds 1–5; minutes).",
          ["Metric", "All roads open", "4 roads closed", "Change"],
          [["Average trip", "7.66", "8.17", "+0.51 (+6.7 %)"],
           ["Average driving", "3.22", "3.28", "+0.06 (+1.9 %)"],
           ["Average waiting", "4.44", "4.88", "+0.44 (+9.9 %)"],
           ["Minutes to clear", "18.6", "19.2", "+0.6 (+3.2 %)"]]),
    FIG("fig:e3", "chart-e3-roadworks.png",
        "E3: mean trip, driving and waiting time with all roads open (blue) and with the four roads "
        "at (2, 2) closed (orange).", 0.7),
    P("The detour cost in driving time is small (+0.06 minutes): on a grid most origin–"
      "destination pairs have many shortest paths of equal length, and only pairs whose every "
      "shortest path passes through the centre must drive further. The larger effect is on "
      "waiting (+0.44 minutes, +9.9 %): the traffic that used to spread over the centre is "
      "concentrated on the surrounding crossroads, whose queues grow. This illustrates a point "
      "that is invisible to the router itself: Dijkstra’s weights contain only travel time "
      "(audit item A7), so the planned detours are the shortest driving routes, and the "
      "congestion they create is paid for in waiting time."),
    H(2, "E4 — Cost of a Dijkstra query", "sec:e4"),
    P("The original `find_shortest_path` was timed from corner (0, 0) to the opposite corner of "
      "square grids from 5×5 to 40×40 (median of 200 runs; {tab:e4}, {fig:e4}). "
      "Corner-to-corner is close to the worst case for this implementation, because the early "
      "exit at the goal happens only after almost every node has been settled. The two right-hand "
      "columns of {tab:e4} are derived from the measured values: the time normalised by the "
      "smallest grid, and the theoretical growth of (|V| + |E|) log₂ |V| normalised in the "
      "same way."),
    TABLE("tab:e4", "E4: Dijkstra corner to corner (median of 200 runs). Path = nodes on the route; "
          "minutes = route length.",
          ["Grid", "Nodes |V|", "Streets |E|", "Path", "Minutes", "Median time (ms)",
           "Time ratio", "(V+E)log V ratio"],
          [["5×5", "25", "80", "9", "8", "0.105", "1.0", "1.0"],
           ["10×10", "100", "360", "19", "18", "0.470", "4.5", "6.3"],
           ["20×20", "400", "1 520", "39", "38", "2.193", "20.9", "34.0"],
           ["40×40", "1 600", "6 240", "79", "78", "10.361", "98.7", "171.1"]]),
    FIG("fig:e4", "chart-e4-dijkstra.png",
        "E4: median time of one Dijkstra query against the number of crossroads.", 0.7),
    P("Every route found has W + H − 1 nodes and W + H − 2 minutes, the Manhattan "
      "distance, confirming the correctness of the search on these grids. The measured time grows "
      "by a factor 98.7 when the graph grows by a factor 64 in nodes, i.e. slightly faster than "
      "linearly, and clearly below the factor 171 predicted by the (|V| + |E|) log |V| bound. The "
      "bound is an upper bound: with lazy deletion and an early exit, the heap holds far fewer "
      "than |E| entries at any time, and constant per-node costs (dictionary and set operations, "
      "neighbour generation) dominate on small graphs. In absolute terms a query on a 1 600-node "
      "city takes about 10 ms, and a query on the 7×5 live city is well below 1 ms. Since "
      "every road change replans every active vehicle, a road change in the live city with its "
      "limit of 120 active vehicles costs on the order of 120 small queries."),
    H(2, "E5 — Cost of one tick", "sec:e5"),
    P("A 7×5 city — the size of the live city — was loaded with 25 to 400 vehicles at "
      "minute 0, and the median duration of `City.tick()` was measured over the first 20 minutes "
      "({tab:e5}). Separately, the tick of the live room itself (7×5 showcase city with "
      "100–120 active vehicles) was measured over 60 minutes on the development laptop."),
    TABLE("tab:e5", "E5: median time of one `City.tick()` on a 7×5 city.",
          ["Vehicles", "25", "50", "100", "200", "400", "Live room (100–120 active)"],
          [["Median tick (ms)", "0.228", "0.208", "0.308", "0.408", "0.748", "0.60 (p95 1.06)"]]),
    P("The tick time grows roughly linearly with the number of vehicles beyond about 50 vehicles "
      "(0.308 → 0.748 ms from 100 to 400); below that, the fixed cost of visiting 35 "
      "crossroads, 140 lights and 116 streets dominates and the small difference between 25 and "
      "50 vehicles is within measurement noise. At speed 1× the live clock ticks once per "
      "second, so a median tick of 0.60 ms uses about 0.06 % of the interval, and even the 95th "
      "percentile (1.06 ms) is negligible. The engine is therefore not the bottleneck of the live "
      "city; serialising and sending state to many sockets is ({sec:scaling})."),
    H(2, "Real-time performance in production", "sec:latency"),
    P("{tab:latency} reports the latencies measured by the production test of {sec:prodtest} "
      "from the development machine to the deployment in region europe-west4."),
    TABLE("tab:latency", "Production measurements (public URL, 11 December 2026).",
          ["Measurement", "Value"],
          [["Join of 8 clients at once (TLS + WebSocket + first full state)", "median 701 ms, max 749 ms"],
           ["Action acknowledged (add vehicle)", "91 ms"],
           ["New vehicle visible on the 7 other clients", "median 100 ms, max 103 ms"],
           ["Host “step” acknowledged", "82 ms"],
           ["Reconnect after a drop (state version newer than before)", "439 ms"],
           ["State broadcasts at 1×", "5 in 5 s, about 53 KB each (uncompressed JSON)"],
           ["Welcome message", "about 48 KB"]],
          widths=[0.62, 0.38]),
    P("A vehicle added by one participant appeared on every other screen about 100 ms later, "
      "with a spread of only 3 ms across seven clients, and the acknowledgement to the sender "
      "arrived after 91 ms; at the scale of a minute-based simulation shown at one minute per "
      "second, this is perceived as immediate. The join time of about 0.7 s includes the TLS "
      "handshake, the WebSocket upgrade and a first full state of about 48 KB. The clock produced "
      "exactly 5 broadcasts in 5 s at 1×, confirming that the server, not the clients, sets "
      "the pace. After a forced drop, the client rejoined in 439 ms and received a state whose "
      "version (62) was newer than the one before the drop (59), which shows that reconnection "
      "needs no replay."),
    H(2, "Discussion", "sec:discussion"),
    P("The results support three conclusions. First, the model behaves plausibly: driving time "
      "matches the geometric expectation, waiting at fixed-time signals dominates trip time and "
      "grows with load, priority vehicles reach the minimum possible waiting time, and closing a "
      "central crossroad costs more in queueing than in distance. Second, the algorithms are cheap "
      "at the scales used: a tick costs well under a millisecond and a route query on a 1 600-node "
      "city about 10 ms. Third, the server-authoritative live city delivers updates to every "
      "client within about 100 ms at classroom scale. The experiments have limits: five seeds give "
      "means but no confidence intervals, all vehicles start at minute 0 rather than arriving over "
      "time, timings come from a single machine, and the production latencies from one location "
      "and one day. These threats to validity are revisited in {sec:validity}."),

    # ======================================================================== 7
    H(1, "Engine Audit and Limitations", "sec:audit"),
    H(2, "Engine audit", "sec:auditlist"),
    P("While the engine was integrated and tested, eight behaviours worth knowing were found and "
      "each was reproduced with a short script against the unchanged engine "
      "(`web/docs/ENGINE-AUDIT.md`). They are documented, not fixed, because the original project "
      "had to stay unchanged. {tab:audit} lists them; the severity is *Design note* (intended or "
      "harmless), *Limitation* (can give a surprising result) or *Resource* (grows over time)."),
    TABLE("tab:audit", "Engine audit (A1–A8).",
          ["ID", "Observation", "Severity", "Code", "Effect / mitigation"],
          [["A1", "Arrived vehicles are never removed from the register", "Resource",
            "`city.py:28, 194-195, 209-210, 250`",
            "Memory and per-tick work grow with every vehicle ever added; the live city is renewed at 2 000 vehicles and sends only the 30 newest arrivals"],
           ["A2", "A later priority vehicle overtakes an earlier one", "Limitation",
            "`traffic_light.py:69`", "Priority vehicles are last-in-first-out among themselves; harmless with one ambulance at a time"],
           ["A3", "Head-of-line blocking when the front vehicle has no route", "Limitation",
            "`crossroad.py:75`", "One stranded vehicle blocks vehicles that could leave (reproduced: still waiting after 12 minutes); clears when a route reopens"],
           ["A4", "Vehicles already on a closed street finish driving it", "Design note",
            "`street.py:30-31, 40-44`", "Closing a road stops entry only; a sensible model of roadworks starting at the entrance"],
           ["A5", "One all-red minute every 9 minutes", "Design note",
            "`traffic_light.py:22-24`, `crossroad.py:24-30`", "Acts as an all-red clearance interval ({tab:phases})"],
           ["A6", "Yellow releases `flow // 2`", "Design note",
            "`traffic_light.py:54`", "With flow 1 a light releases nothing on yellow"],
           ["A7", "Dijkstra weights ignore waiting", "Design note",
            "`shortest_path.py:6, 42`", "Routes are shortest in driving time, not always fastest; stated in the code and in the UI"],
           ["A8", "Order of a tick", "Design note",
            "`city.py:205-224`", "No vehicle crosses two streets in one minute; the first minute always counts as waiting"]],
          widths=[0.05, 0.25, 0.11, 0.2, 0.39], small=True),
    P("The engine was also checked for errors and found correct in the following respects: "
      "Dijkstra uses lazy deletion with a visited set, exits early at the goal, returns "
      "`([], None)` when there is no route and a one-node path when start equals goal; full "
      "streets and queues stop vehicles without losing them and the vehicles behind cannot "
      "overtake; `set_street` validates the new capacity against both directions before changing "
      "anything; and invalid input raises `ValueError` with a bilingual message."),
    P("Two items deserve discussion. **A1** is the only item that grows without bound: the "
      "register is also used for statistics, so removing arrived vehicles would change the "
      "engine’s reports; the web layer therefore bounds it from outside by renewing the live "
      "city. **A3** follows the specification’s strict first-in-first-out rule; a real driver "
      "would turn aside. Fixing it would require a rule change (for example letting a stranded "
      "vehicle leave the queue), which is listed as future work."),
    H(2, "Scaling limits of the live city", "sec:scaling"),
    P("The limits of the deployment follow from its design and are stated explicitly "
      "(`web/docs/REALTIME.md` §9):"),
    UL("**One process, one worker, one replica.** The room lives in the memory of one process. "
       "Two replicas or two workers would create two different cities, and people would see "
       "different traffic depending on which one they reached. The deployment is therefore fixed "
       "to one replica and one worker.",
       "**Bandwidth, not the engine, is the bottleneck.** A live tick costs about 0.6 ms "
       "({sec:e5}), but each state broadcast is about 53 KB. At 1×, 150 participants would "
       "require roughly 53 KB × 150 ≈ 8 MB of outgoing traffic per second (more at higher "
       "speeds). **This was not load-tested**: the production test used 8–12 clients.",
       "**Scaling further** would need a shared state store plus a single elected “ticker” "
       "among replicas, or sticky routing by room, and delta-encoded rather than full snapshots. "
       "The project does not do this.",
       "**Shared IP addresses.** The per-IP limit uses the first `X-Forwarded-For` address set by "
       "the platform’s proxy; many phones on one campus Wi-Fi may share one public address, "
       "which is why the limit is 12 connections per IP.",
       "**No persistence.** A redeploy or restart loses the live city, its feed and the list of "
       "participants; browsers reconnect to a fresh city automatically."),
    H(2, "Other limitations", "sec:otherlimits"),
    UL("All engine work is serialised by one lock. This is adequate for a classroom or a "
       "demonstration but not for a multi-tenant service.",
       "Vehicles cannot be removed or edited, because the engine offers no operation for it, and "
       "the web layer does not invent one.",
       "The browser’s timeline “replay” shows snapshots recorded by that browser; the "
       "engine cannot go back in time."),
    H(2, "Threats to validity", "sec:validity"),
    P("*Internal validity:* the experiments use the unchanged engine and fixed seeds, so they are "
      "reproducible, but five seeds are a small sample and no confidence intervals were computed. "
      "*Construct validity:* waiting time includes the first minute of every trip (A8), which "
      "raises every waiting figure by about one minute; comparisons between conditions are "
      "unaffected. *External validity:* the model is not calibrated against real traffic, uses "
      "a uniform grid, fixed-time signals and demand that is all present at minute 0; the "
      "absolute numbers describe the model, not a real city. Timing and latency measurements "
      "depend on one machine, one network location and one day."),

    # ======================================================================== 8
    H(1, "Conclusion and Future Work", "sec:conclusion"),
    H(2, "Conclusion", "sec:concl"),
    P("This project produced a complete, tested traffic simulator for a grid city and a web "
      "system that makes it visible and shared. The engine implements four lights per crossroad "
      "with a 9-minute Green 3 / Yellow 1 / Red 5 phase plan, one-way streets with capacity, "
      "bounded first-in-first-out queues with priority vehicles, roadworks with global "
      "replanning, and Dijkstra routing with a binary heap in O((V + E) log V). All 59 engine "
      "tests pass. The web layer wraps the engine without modifying it — 25 of 25 files are "
      "byte-identical — using runtime binding, per-instance wrapping and one engine lock, and "
      "it is covered by 48 backend and 11 frontend tests. The shared live city is "
      "server-authoritative, versioned and idempotent; in production it passed 16 of 16 checks "
      "and propagated a new vehicle to every other client in a median of 100 ms."),
    P("The experiments show that waiting at signals dominates trip time (54.6 % at light load, "
      "68.2 % at 160 vehicles on a 5×5 city), that priority vehicles reach the model’s "
      "one-minute floor (1.00 versus 4.84 minutes), that closing the centre of the grid costs more "
      "in queueing than in distance, and that the algorithms are far from being a bottleneck. The "
      "limitations — eight audited engine behaviours, a single-process live city and the "
      "untested 150-user limit — are documented rather than hidden."),
    H(2, "Future work", "sec:future"),
    OL("**Waiting-aware routing.** Add the expected delay at lights and queues to the edge "
       "weights (time-dependent Dijkstra), and compare trip times with the current driving-time "
       "routing using E3 as a benchmark.",
       "**Signal control.** Make the green split configurable per crossroad, evaluate Webster-style "
       "settings [@webster] and simple actuated control that extends green while a queue is long.",
       "**Engine fixes for A1–A3**, proposed to the course as a new version: prune or archive "
       "arrived vehicles, keep priority vehicles first-in-first-out among themselves, and let a "
       "vehicle without a route leave the queue.",
       "**Arrivals over time** (for example Poisson demand) instead of all vehicles at minute 0, "
       "with confidence intervals over many more seeds.",
       "**Load testing and scaling** of the live city towards its 150-person limit, delta-encoded "
       "or compressed state messages, and a shared store with a single elected ticker to allow "
       "several replicas.",
       "**End-to-end browser tests** of the user interface and the live city."),
]

APPENDICES = [
    H(1, "Appendix A — Selected Code Listings", "app:a", numbered=False),
    P("All listings are copied from the repository at build time by line range; the numbers in "
      "the left margin are the real line numbers of the files, and `# …` / `// …` marks "
      "omitted lines."),
    CODE("lst:queue", "TrafficSim/traffic_light.py", [(60, 72)],
         "`TrafficLight.add_to_queue`: bounded queue, priority vehicles at the front."),
    CODE("lst:replan", "TrafficSim/city.py", [(169, 192)],
         "`City.replan_all_routes`: every active vehicle is replanned after a road change."),
    CODE("lst:choose", "TrafficSim/crossroad.py", [(93, 111)],
         "`Crossroad._choose_street`: replanning when the planned street is closed."),
    CODE("lst:attach", "web/backend/app/simulation.py", [(91, 102)],
         "Per-instance wrapping of `tick` to record events and metrics."),
    CODE("lst:traced", "web/backend/app/simulation.py", [(245, 276)],
         "Tracing the original Dijkstra by substituting a recorder for `heapq` during one call."),
    CODE("lst:readonly", "web/backend/app/main.py", [(119, 124)],
         "The live city is read-only through the REST API."),
    H(1, "Appendix B — WebSocket Protocol", "app:b", numbered=False),
    P("Endpoint: `GET /api/live/ws?client=<id>&name=<nick>&lang=en|ar[&key=<host key>]` "
      "(`wss://` in production). Messages are JSON text; a client message may be at most 4 096 "
      "bytes. {tab:proto-s2c}, {tab:proto-c2s} and {tab:proto-actions} summarise the protocol as "
      "implemented in `live.py` and `live/client.ts`."),
    TABLE("tab:proto-s2c", "Server → browser messages.",
          ["Type", "When", "Content"],
          [["`welcome`", "Right after connecting", "`you` (id, name, role, client), `room`, full `state`, `version`, `feed`, `people`, `hostConfigured`, `keyRejected`"],
           ["`state`", "After each tick and each accepted action", "`version`, `room`, `state` (snapshot in the person’s language)"],
           ["`presence`", "Someone joins, leaves or renames", "`people`, `room`"],
           ["`feed`", "Something happened (vehicle, road, host action, renewal)", "`item`"],
           ["`ack`", "Answer to one action", "`id`, `ok`, `result` or `error {code, message}`, `version`"],
           ["`pong`", "Answer to `ping`", "`t`, `version`"],
           ["`error`", "Bad or too large message, room full", "`code`, `message`"]],
          widths=[0.14, 0.33, 0.53]),
    TABLE("tab:proto-c2s", "Browser → server messages.",
          ["Type", "Content", "Purpose"],
          [["`hello`", "`lang` and/or `name`", "Change language or nickname"],
           ["`ping`", "`t` (browser time)", "Measure round-trip latency (sent every 5 s)"],
           ["`action`", "`id`, `action`, and the action’s fields", "An intent; answered by `ack`"]],
          widths=[0.14, 0.4, 0.46]),
    TABLE("tab:proto-actions", "Actions and who may perform them (as implemented in `live.py`).",
          ["Action", "Fields", "Allowed for"],
          [["`add_vehicle`", "`start`, `destination`, `priority`, optional `name`", "Everyone (guest limits apply)"],
           ["`roadworks`", "`a`, `b`, `closed`", "Everyone (guest limits apply)"],
           ["`playback`", "`playing`, `speed` ∈ {0.5, 1, 2, 4}", "Host"],
           ["`step`", "`minutes` (1–60)", "Host"],
           ["`reset`", "—", "Host"],
           ["`new_city`", "`width`, `height`", "Host"],
           ["`ambient`", "`on`", "Host"],
           ["`street`", "`a`, `b`, `travelTime`, `capacity`", "Host"],
           ["`light`", "`position`, `side`, `flow`, `queueCapacity`", "Host"],
           ["`reopen_all`", "—", "Host"]],
          widths=[0.18, 0.5, 0.32]),
    P("Error codes in `ack` messages: `bad_message`, `not_host`, `slow_down`, `your_limit`, "
      "`city_full`, `roads_limit`, `invalid_input`, `rejected` (refused by the engine, with the "
      "engine’s own localised message). Connection close codes: 4403 (foreign origin), 4429 "
      "(room full or too many connections from one IP), 4408 (client too slow)."),

    H(1, "Appendix C — How to Run and Reproduce", "app:c", numbered=False),
    P("**Console engine and its tests** (Python 3.10 or newer, standard library only):"),
    {"t": "pre", "text": "cd TrafficSim\npython main.py                    # menus, 3 x 3 city\n"
                         "python main.py 5 4 --lang en     # 5 x 4 city, English\n"
                         "python -m unittest discover -s tests -t .   # 59 tests"},
    P("**Web application (local;** additionally Node.js 20 or newer to build the frontend once**):**"),
    {"t": "pre", "text": "cd web\npython start.py                   # installs, builds once, serves http://127.0.0.1:8000\n"
                         "cd web/backend && python -m pytest -q          # 48 tests\n"
                         "cd web/frontend && npm test && npm run build    # 11 tests + production build"},
    P("**Experiments E1–E5.** From the repository root:"),
    {"t": "pre", "text": "python web/deliverables/assets/data/experiments.py"},
    P("The script imports the original engine from `TrafficSim/`, runs E1–E5 with seeds 1–5, "
      "prints the results, and writes `results.json` and the three charts next to itself (charts "
      "require matplotlib). Simulation results (E1–E3) repeat exactly; timings (E4, E5) depend "
      "on the machine."),
    P("**Production test.** `web/deliverables/assets/verification/prodtest.py` runs the 16 checks "
      "of {tab:prodtest} against a deployment and writes `production-multiclient-test.json`. The "
      "public URL and the source repository are listed in {tab:deploy}."),
]
