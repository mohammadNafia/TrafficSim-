"""FastAPI application: REST API over the original TrafficSim engine.

Run:  python -m uvicorn app.main:app --reload   (from web/backend)
"""

from __future__ import annotations


import os
import threading
from collections import OrderedDict
from pathlib import Path
from typing import Annotated, Literal

from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Query, Request, WebSocket
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import engine, live, models, presets, scenarios, validation
from .engine import ENGINE_LOCK, LIMITS, Side, error_text
from .simulation import SIDE_ORDER, Simulation, snapshot
from .validation import InputError, WEB_TEXTS

MAX_SESSIONS = int(os.environ.get("TRAFFICSIM_MAX_SESSIONS", "200"))
MAX_SCENARIO_RUNS = 6

ROOM: live.LiveRoom | None = None


@asynccontextmanager
async def lifespan(_app):
    """Create the shared live city and start its server clock (one per process)."""
    global ROOM
    ROOM = live.LiveRoom()
    ROOM.start()
    if not live.HOST_KEY:
        live.log.warning("TRAFFICSIM_HOST_KEY is not set: nobody can act as host of the live city")
    yield
    await ROOM.stop()


app = FastAPI(
    title="TrafficSim Web API",
    version="2.0.0",
    description="Structured access to the original Manhattan traffic simulation engine, "
                "plus one shared live city over WebSockets.",
    lifespan=lifespan,
)
app.add_middleware(GZipMiddleware, minimum_size=2000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=sorted(live.DEV_ORIGINS | live.EXTRA_ORIGINS),
    allow_methods=["*"],
    allow_headers=["*"],
)


# ----- sessions --------------------------------------------------------------------------------

class SessionStore:
    """In-memory sessions (least recently used are dropped beyond MAX_SESSIONS)."""

    def __init__(self, limit):
        self.limit = limit
        self.items: OrderedDict[str, Simulation] = OrderedDict()
        self.scenario_runs: dict[str, OrderedDict[str, scenarios.ScenarioRun]] = {}
        self.lock = threading.Lock()

    def create(self, sim: Simulation):
        with self.lock:
            self.items[sim.id] = sim
            self.scenario_runs[sim.id] = OrderedDict()
            while len(self.items) > self.limit:
                old_id, _ = self.items.popitem(last=False)
                self.scenario_runs.pop(old_id, None)
        return sim

    def get(self, sid):
        with self.lock:
            sim = self.items.get(sid)
            if sim is not None:
                self.items.move_to_end(sid)
            return sim


store = SessionStore(MAX_SESSIONS)

Lang = Annotated[str, Query(pattern="^(en|ar)$")]


def get_lang(lang: Lang = "en") -> str:
    return lang


def fail(status, message, code="error"):
    raise HTTPException(status_code=status, detail={"code": code, "message": message})


def session_or_404(sid: str, lang: str) -> Simulation:
    if ROOM is not None and sid == ROOM.id:
        return ROOM.sim  # the live city can be read like any session
    sim = store.get(sid)
    if sim is None:
        fail(404, WEB_TEXTS["session_missing"][lang], "session_missing")
    return sim


LIVE_READONLY = {
    "en": "The live city is shared: change it through the live connection, not this route.",
    "ar": "المدينة الحية مشتركة: غيّرها عبر الاتصال المباشر وليس عبر هذا المسار.",
}


def writable_session(sid: str, lang: str) -> Simulation:
    """A session that this request may change. The shared live city is never one of them:
    its only writer is the live room (server clock + checked WebSocket intents)."""
    if ROOM is not None and sid == ROOM.id:
        fail(403, LIVE_READONLY[lang], "live_readonly")
    return session_or_404(sid, lang)


def engine_call(lang, function, *args, **kwargs):
    """Call the engine and turn its ValueErrors into localised 400 responses."""
    try:
        return function(*args, **kwargs)
    except InputError as error:
        fail(400, str(error), "invalid_input")
    except ValueError as error:
        fail(400, error_text(error, lang), "rejected")


@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    lang = request.query_params.get("lang", "en")
    lang = lang if lang in engine.LANGS else "en"
    detail = "; ".join(f"{'.'.join(str(p) for p in e['loc'][1:])}: {e['msg']}"
                       for e in exc.errors())
    return JSONResponse(status_code=422, content={"detail": {
        "code": "invalid_request",
        "message": WEB_TEXTS["invalid_request"][lang].format(detail=detail)}})


def state(sim, lang, since=0):
    return snapshot(sim, lang, events_since=since)


# ----- meta ----------------------------------------------------------------------------------------

@app.get("/api/health")
def health():
    return {"status": "ok", "engine": str(engine.ENGINE_DIR.name), "sessions": len(store.items)}


@app.get("/api/meta")
def meta(lang: str = Depends(get_lang)):
    with ENGINE_LOCK:
        t = engine.texts_module.TEXTS
        return {
            "limits": LIMITS,
            "defaults": engine.DEFAULTS,
            "maxNameLength": validation.MAX_NAME_LENGTH,
            "light": {"green": engine.traffic_light_module.GREEN_MINUTES,
                      "yellow": engine.traffic_light_module.YELLOW_MINUTES,
                      "red": engine.traffic_light_module.RED_MINUTES},
            "sides": [s.value for s in SIDE_ORDER],
            "help": t["help.text"][lang],
            "commandHelp": t["cmd.help"][lang],
            "commandIntro": t["cmd.intro"][lang],
            "scenarios": scenarios.catalog(lang),
        }


# ----- session lifecycle --------------------------------------------------------------------------

@app.post("/api/sessions", status_code=201)
def create_session(body: models.NewCity | None = None, lang: str = Depends(get_lang),
                   preset: Literal["empty", "showcase"] = "empty"):
    body = body or models.NewCity()
    with ENGINE_LOCK:
        engine_call(lang, validation.check_city, body, lang)
        sim = engine_call(lang, Simulation, body.width, body.height,
                          travel_time=body.travelTime, street_capacity=body.streetCapacity,
                          flow=body.flow, queue_capacity=body.queueCapacity)
        if preset == "showcase":
            presets.build_showcase(sim)
        store.create(sim)
        return state(sim, lang)


@app.post("/api/sessions/{sid}/showcase")
def load_showcase(sid: str, lang: str = Depends(get_lang)):
    """Replace this session's city with the moving 7 x 5 showcase city."""
    with ENGINE_LOCK:
        sim = writable_session(sid, lang)
        engine_call(lang, presets.build_showcase, sim)
        return state(sim, lang)


@app.post("/api/sessions/{sid}/spawn")
def spawn(sid: str, body: models.Spawn, lang: str = Depends(get_lang)):
    """Ambient traffic: add random vehicles through the normal add-vehicle path."""
    with ENGINE_LOCK:
        sim = writable_session(sid, lang)
        added = engine_call(lang, presets.spawn, sim, body.count, body.priorityShare)
        result = state(sim, lang)
        result["added"] = added
        return result


@app.get("/api/sessions/{sid}")
def get_session(sid: str, lang: str = Depends(get_lang), since: int = 0):
    with ENGINE_LOCK:
        return state(session_or_404(sid, lang), lang, since)


@app.post("/api/sessions/{sid}/city")
def new_city(sid: str, body: models.NewCity, lang: str = Depends(get_lang)):
    with ENGINE_LOCK:
        sim = writable_session(sid, lang)
        engine_call(lang, validation.check_city, body, lang)
        engine_call(lang, sim.new_city, body.width, body.height, travel_time=body.travelTime,
                    street_capacity=body.streetCapacity, flow=body.flow,
                    queue_capacity=body.queueCapacity)
        return state(sim, lang)


@app.post("/api/sessions/{sid}/reset")
def reset(sid: str, lang: str = Depends(get_lang)):
    with ENGINE_LOCK:
        sim = writable_session(sid, lang)
        s = sim.settings
        sim.new_city(sim.city.width, sim.city.height, travel_time=s["travel_time"],
                     street_capacity=s["street_capacity"], flow=s["flow"],
                     queue_capacity=s["queue_capacity"])
        return state(sim, lang)


# ----- vehicles and time ---------------------------------------------------------------------------

@app.post("/api/sessions/{sid}/vehicles", status_code=201)
def add_vehicle(sid: str, body: models.AddVehicle, lang: str = Depends(get_lang)):
    with ENGINE_LOCK:
        sim = writable_session(sid, lang)
        name = engine_call(lang, validation.clean_name, body.name, lang)
        engine_call(lang, sim.add_vehicle, name, tuple(body.start), tuple(body.destination),
                    body.priority)
        return state(sim, lang)


@app.get("/api/sessions/{sid}/route-preview")
def route_preview(sid: str, sx: int, sy: int, dx: int, dy: int,
                  lang: str = Depends(get_lang)):
    """What the console's add-vehicle summary shows, before anything is added."""
    with ENGINE_LOCK:
        sim = session_or_404(sid, lang)
        start, goal = (sx, sy), (dx, dy)
        path, minutes = engine_call(lang, sim.shortest_path, start, goal)
        entry_side = None
        queue = None
        if start != goal:
            first_target = path[1] if path else goal
            side = sim.city.entry_side(start, first_target)
            light = sim.city.get_crossroad(start).light(side)
            entry_side = side.value
            queue = {"count": len(light.queue), "capacity": light.queue_capacity,
                     "full": light.is_queue_full(), "state": light.state.value}
        return {
            "start": list(start), "destination": list(goal),
            "same": start == goal,
            "path": [list(p) for p in path],
            "minutes": minutes,
            "streets": max(len(path) - 1, 0),
            "entrySide": entry_side,
            "entrySideText": (engine.render_key("enum." + entry_side, {}, lang)
                              if entry_side else None),
            "queue": queue,
        }


@app.post("/api/sessions/{sid}/tick")
def tick(sid: str, body: models.Tick | None = None, lang: str = Depends(get_lang),
         since: int = 0):
    body = body or models.Tick()
    with ENGINE_LOCK:
        sim = writable_session(sid, lang)
        engine_call(lang, validation.check_range, body.minutes, "minutes", 1,
                    LIMITS["minutes_max"], lang)
        sim.tick(body.minutes)
        return state(sim, lang, since)


@app.post("/api/sessions/{sid}/run")
def run(sid: str, body: models.Run | None = None, lang: str = Depends(get_lang)):
    body = body or models.Run()
    limit = body.limit if body.limit is not None else LIMITS["run_limit_default"]
    with ENGINE_LOCK:
        sim = writable_session(sid, lang)
        engine_call(lang, validation.check_range, limit, "limit", 1, LIMITS["run_limit_max"],
                    lang)
        all_arrived, still = sim.run_until_arrived(limit)
        result = state(sim, lang)
        result["run"] = {"allArrived": all_arrived, "stillDriving": still, "limit": limit,
                         "text": result["events"][-1]["text"] if result["events"] else ""}
        return result


# ----- roads and lights -----------------------------------------------------------------------------

@app.post("/api/sessions/{sid}/roadworks")
def roadworks(sid: str, body: models.Roadworks, lang: str = Depends(get_lang)):
    with ENGINE_LOCK:
        sim = writable_session(sid, lang)
        messages = engine_call(lang, sim.set_roadworks, tuple(body.a), tuple(body.b),
                               body.closed)
        result = state(sim, lang)
        result["changes"] = [engine.render(m, lang) for m in messages]
        return result


@app.post("/api/sessions/{sid}/streets")
def set_street(sid: str, body: models.StreetSettings, lang: str = Depends(get_lang)):
    with ENGINE_LOCK:
        sim = writable_session(sid, lang)
        engine_call(lang, validation.check_range, body.travelTime, "travelTime", 1,
                    LIMITS["travel_time_max"], lang)
        engine_call(lang, validation.check_range, body.capacity, "capacity", 1,
                    LIMITS["capacity_max"], lang)
        messages = engine_call(lang, sim.set_street, tuple(body.a), tuple(body.b),
                               body.travelTime, body.capacity)
        result = state(sim, lang)
        result["changes"] = [engine.render(m, lang) for m in messages]
        return result


@app.post("/api/sessions/{sid}/lights")
def set_light(sid: str, body: models.LightSettings, lang: str = Depends(get_lang)):
    with ENGINE_LOCK:
        sim = writable_session(sid, lang)
        engine_call(lang, validation.check_range, body.flow, "flow", 1, LIMITS["flow_max"], lang)
        engine_call(lang, validation.check_range, body.queueCapacity, "queueCapacity", 1,
                    LIMITS["queue_capacity_max"], lang)
        engine_call(lang, sim.set_light, tuple(body.position), Side(body.side), body.flow,
                    body.queueCapacity)
        return state(sim, lang)


# ----- shortest path, history, console -----------------------------------------------------------------

@app.get("/api/sessions/{sid}/path")
def shortest_path(sid: str, sx: int, sy: int, dx: int, dy: int,
                  lang: str = Depends(get_lang)):
    with ENGINE_LOCK:
        sim = session_or_404(sid, lang)
        start, goal = (sx, sy), (dx, dy)
        path, minutes, raw_trace = engine_call(lang, sim.shortest_path_traced, start, goal)
        # The heap starts as [(0, start)] (a list literal, not a push) and is then popped.
        settled = set()
        trace = []
        for op, distance, position in raw_trace:
            if op == "pop":
                kind = "skip" if position in settled else "settle"
                settled.add(position)
            else:
                kind = "relax"
            trace.append({"op": kind, "distance": distance, "pos": list(position)})
        steps = []
        for a, b in zip(path, path[1:]):
            street = sim.city.get_street(a, b)
            steps.append({"from": list(a), "to": list(b), "travelTime": street.travel_time,
                          "direction": engine.direction_towards(a, b).value})
        fp = engine.format_position
        if not path:
            text = engine.render_key("rep.no_path", {"start": fp(start), "goal": fp(goal)}, lang)
        elif start == goal:
            text = engine.render_key("rep.already_at", {"pos": fp(start)}, lang)
        else:
            text = engine.render_key("rep.path_total", {
                "minutes": minutes, "streets": len(path) - 1,
                "plural": "s" if len(path) > 2 else ""}, lang)
        return {"start": list(start), "destination": list(goal), "found": bool(path),
                "path": [list(p) for p in path], "minutes": minutes, "steps": steps,
                "route": engine.format_route(path) if path else None, "text": text,
                "trace": trace}


@app.get("/api/sessions/{sid}/history")
def history(sid: str, lang: str = Depends(get_lang)):
    with ENGINE_LOCK:
        return {"history": session_or_404(sid, lang).history}


@app.post("/api/sessions/{sid}/console")
def console(sid: str, body: models.ConsoleLine, lang: str = Depends(get_lang)):
    with ENGINE_LOCK:
        sim = writable_session(sid, lang)
        word = body.line.strip().lower()
        if word in ("menu", "exit", "quit"):
            output = {"en": "(In the web app the menus are the rest of the interface; "
                            "this console stays open.)",
                      "ar": "(في تطبيق الويب، القوائم هي بقية الواجهة؛ تبقى وحدة الأوامر مفتوحة.)"
                      }[lang]
        else:
            output = sim.run_console(body.line, lang)
        result = state(sim, lang)
        result["output"] = output
        return result


# ----- ready-made scenarios ----------------------------------------------------------------------------

def scenario_payload(run, lang):
    return {"scenario": run.json(lang), "state": snapshot(run.sim, lang)}


@app.post("/api/sessions/{sid}/scenarios", status_code=201)
def start_scenario(sid: str, body: models.StartScenario, lang: str = Depends(get_lang)):
    with ENGINE_LOCK:
        writable_session(sid, lang)
        runs = store.scenario_runs[sid]
        run = scenarios.ScenarioRun(body.name)
        runs[run.id] = run
        while len(runs) > MAX_SCENARIO_RUNS:
            runs.popitem(last=False)
        return scenario_payload(run, lang)


def scenario_or_404(sid, rid, lang):
    writable_session(sid, lang)
    run = store.scenario_runs.get(sid, {}).get(rid)
    if run is None:
        fail(404, WEB_TEXTS["scenario_missing"][lang], "scenario_missing")
    return run


@app.get("/api/sessions/{sid}/scenarios/{rid}")
def get_scenario(sid: str, rid: str, lang: str = Depends(get_lang)):
    with ENGINE_LOCK:
        return scenario_payload(scenario_or_404(sid, rid, lang), lang)


@app.post("/api/sessions/{sid}/scenarios/{rid}/next")
def next_scenario_step(sid: str, rid: str, lang: str = Depends(get_lang)):
    with ENGINE_LOCK:
        run = scenario_or_404(sid, rid, lang)
        engine_call(lang, run.next_step)
        return scenario_payload(run, lang)


# ----- shared live city -------------------------------------------------------------------------------

@app.get("/api/live")
def live_info():
    """Public room summary (used by the presentation's live counter)."""
    room = ROOM.room_json()
    return JSONResponse(room, headers={"Access-Control-Allow-Origin": "*",
                                       "Cache-Control": "no-store"})


@app.websocket("/api/live/ws")
async def live_socket(ws: WebSocket):
    await ROOM.serve(ws)


# ----- built frontend (optional: python -m app serves everything on one port) -------------------------

DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if DIST.exists():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        if path.startswith("api/"):
            raise HTTPException(status_code=404)
        candidate = (DIST / path).resolve()
        if path and candidate.is_file() and DIST in candidate.parents:
            return FileResponse(candidate)
        return FileResponse(DIST / "index.html")
