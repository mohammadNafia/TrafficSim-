"""Integration tests for the web API (run from web/backend:  python -m pytest)."""

from __future__ import annotations

import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import engine  # noqa: E402
from app.main import app  # noqa: E402

ENGINE_DIR = engine.ENGINE_DIR


@pytest.fixture()
def client():
    return TestClient(app)


def new_session(client, **body):
    response = client.post("/api/sessions", json=body or None)
    assert response.status_code == 201, response.text
    return response.json()


def add(client, sid, name, start, dest, priority=False, lang="en"):
    return client.post(f"/api/sessions/{sid}/vehicles?lang={lang}",
                       json={"name": name, "start": start, "destination": dest,
                             "priority": priority})


def vehicle(state, name):
    return next(v for v in state["vehicles"] if v["name"] == name)


# ----- basics ---------------------------------------------------------------------------------

def test_health_and_meta(client):
    assert client.get("/api/health").json()["status"] == "ok"
    meta = client.get("/api/meta").json()
    assert meta["limits"]["grid_max"] == 20
    assert meta["limits"]["minutes_max"] == 1000
    assert meta["limits"]["run_limit_default"] == 100
    assert meta["limits"]["travel_time_max"] == 60
    assert meta["limits"]["flow_max"] == 50
    assert meta["defaults"] == {"travel_time": 1, "street_capacity": 100, "flow": 2,
                                "queue_capacity": 50}
    assert [s["name"] for s in meta["scenarios"]] == ["directions", "ambulance", "rush_hour",
                                                    "road_closure", "emergency", "city_rush"]
    assert "دايكسترا" in client.get("/api/meta?lang=ar").json()["help"]


def test_new_session_shape(client):
    state = new_session(client)
    assert (state["width"], state["height"], state["minute"]) == (3, 3, 0)
    assert len(state["crossroads"]) == 9
    assert len(state["streets"]) == 24  # 12 roads, two one-way streets each
    assert state["phase"]["northSouth"]["state"] == "Green"
    assert state["phase"]["eastWest"]["state"] == "Red"
    for crossroad in state["crossroads"]:
        assert set(crossroad["lights"]) == {"North", "East", "South", "West"}


def test_city_size_limits(client):
    for width, height in [(0, 3), (21, 3), (3, 21)]:
        response = client.post("/api/sessions?lang=en", json={"width": width, "height": height})
        assert response.status_code == 400
        assert "from 1 to 20" in response.json()["detail"]["message"]
    big = new_session(client, width=20, height=20)
    assert len(big["crossroads"]) == 400
    assert len(big["streets"]) == 2 * (19 * 20 * 2)


def test_unknown_session_returns_404(client):
    response = client.get("/api/sessions/does-not-exist?lang=ar")
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "session_missing"


# ----- vehicles --------------------------------------------------------------------------------

def test_add_vehicle_waits_opposite_to_first_move(client):
    sid = new_session(client)["id"]
    state = add(client, sid, "East", [0, 0], [2, 0]).json()
    car = vehicle(state, "East")
    assert car["location"] == {"kind": "light", "at": [0, 0], "side": "West", "index": 0,
                               "queueLength": 1}
    assert car["plannedPath"] == [[1, 0], [2, 0]]


def test_vehicle_errors_are_localised(client):
    sid = new_session(client)["id"]
    assert add(client, sid, "A", [0, 0], [1, 1]).status_code == 201
    duplicate = add(client, sid, "A", [0, 0], [1, 1], lang="ar")
    assert duplicate.status_code == 400
    assert "بالفعل" in duplicate.json()["detail"]["message"]
    outside = add(client, sid, "B", [0, 0], [7, 7])
    assert "outside the city" in outside.json()["detail"]["message"]
    empty = add(client, sid, "   ", [0, 0], [1, 1])
    assert empty.status_code == 400


def test_arabic_vehicle_name_and_status(client):
    sid = new_session(client)["id"]
    state = add(client, sid, "إسعاف", [0, 0], [0, 2], priority=True, lang="ar").json()
    ambulance = vehicle(state, "إسعاف")
    assert ambulance["priority"] is True
    assert "الشمال" in ambulance["status"]
    english = client.get(f"/api/sessions/{sid}?lang=en").json()
    assert "North" in vehicle(english, "إسعاف")["status"]


def test_start_equals_destination_arrives_immediately(client):
    sid = new_session(client)["id"]
    car = vehicle(add(client, sid, "Here", [1, 1], [1, 1]).json(), "Here")
    assert car["arrived"] and car["location"]["kind"] == "arrived"


def test_route_preview_matches_console_summary(client):
    sid = new_session(client)["id"]
    preview = client.get(f"/api/sessions/{sid}/route-preview?sx=0&sy=0&dx=2&dy=2").json()
    assert preview["minutes"] == 4 and preview["streets"] == 4
    assert preview["entrySide"] == "North"  # first move is South
    assert preview["queue"]["count"] == 0
    # Nothing was added.
    assert client.get(f"/api/sessions/{sid}").json()["vehicles"] == []


# ----- time ---------------------------------------------------------------------------------------

def test_flow_green_three_plus_yellow_one(client):
    sid = new_session(client)["id"]
    for n in range(1, 11):
        add(client, sid, f"F{n}", [0, 0], [0, 1])
    state = client.post(f"/api/sessions/{sid}/tick", json={"minutes": 4}).json()
    north = next(c for c in state["crossroads"] if c["x"] == 0 and c["y"] == 0)["lights"]["North"]
    assert north["queue"] == ["F8", "F9", "F10"]
    assert state["phase"]["northSouth"]["state"] == "Yellow"


def test_priority_passes_red_light(client):
    sid = new_session(client)["id"]
    add(client, sid, "Car", [1, 0], [0, 0])
    add(client, sid, "Ambulance", [1, 0], [0, 0], priority=True)
    state = client.post(f"/api/sessions/{sid}/tick").json()
    kinds = [e["kind"] for e in state["events"]]
    assert "priority" in kinds
    assert vehicle(state, "Ambulance")["location"]["kind"] == "street"
    assert vehicle(state, "Car")["location"]["kind"] == "light"


def test_tick_limits(client):
    sid = new_session(client)["id"]
    for minutes in (0, 1001):
        assert client.post(f"/api/sessions/{sid}/tick", json={"minutes": minutes}).status_code == 400
    assert client.post(f"/api/sessions/{sid}/run", json={"limit": 1001}).status_code == 400


def test_run_respects_limit(client):
    sid = new_session(client)["id"]
    client.post(f"/api/sessions/{sid}/roadworks", json={"a": [0, 0], "b": [1, 0], "closed": True})
    client.post(f"/api/sessions/{sid}/roadworks", json={"a": [0, 0], "b": [0, 1], "closed": True})
    add(client, sid, "Stuck", [0, 0], [2, 2])
    result = client.post(f"/api/sessions/{sid}/run", json={"limit": 7}).json()
    assert result["minute"] == 7
    assert result["run"] == {"allArrived": False, "stillDriving": 1, "limit": 7,
                             "text": result["run"]["text"]}
    assert vehicle(result, "Stuck")["noRoute"] is True


# ----- roads, lights, capacity ----------------------------------------------------------------------

def test_roadworks_reroute_and_reopen(client):
    sid = new_session(client)["id"]
    add(client, sid, "Detour", [0, 0], [2, 0])
    closed = client.post(f"/api/sessions/{sid}/roadworks",
                         json={"a": [1, 0], "b": [2, 0], "closed": True}).json()
    assert closed["summary"]["closedRoads"] == 1
    assert any("new route" in c for c in closed["changes"])
    assert [1, 0] not in vehicle(closed, "Detour")["plannedPath"][-1:]
    reopened = client.post(f"/api/sessions/{sid}/roadworks",
                           json={"a": [1, 0], "b": [2, 0], "closed": False}).json()
    assert reopened["summary"]["closedRoads"] == 0


def test_roadworks_between_non_neighbours_is_rejected(client):
    sid = new_session(client)["id"]
    response = client.post(f"/api/sessions/{sid}/roadworks?lang=ar",
                           json={"a": [0, 0], "b": [2, 2], "closed": True})
    assert response.status_code == 400
    assert "غير متجاورين" in response.json()["detail"]["message"]


def test_street_settings_change_shortest_path(client):
    sid = new_session(client)["id"]
    client.post(f"/api/sessions/{sid}/streets",
                json={"a": [0, 0], "b": [1, 0], "travelTime": 10})
    path = client.get(f"/api/sessions/{sid}/path?sx=0&sy=0&dx=1&dy=0").json()
    assert path["path"] == [[0, 0], [0, 1], [1, 1], [1, 0]] and path["minutes"] == 3
    assert client.post(f"/api/sessions/{sid}/streets",
                       json={"a": [0, 0], "b": [1, 0], "travelTime": 61}).status_code == 400


def test_full_light_queue(client):
    sid = new_session(client)["id"]
    ok = client.post(f"/api/sessions/{sid}/lights",
                     json={"position": [2, 2], "side": "South", "flow": 2, "queueCapacity": 1})
    assert ok.status_code == 200
    assert add(client, sid, "Q1", [2, 2], [2, 0]).status_code == 201
    full = add(client, sid, "Q2", [2, 2], [2, 0])
    assert full.status_code == 400 and "full" in full.json()["detail"]["message"]
    assert add(client, sid, "Q3", [2, 2], [0, 2]).status_code == 201


def test_full_street_blocks_vehicles(client):
    sid = new_session(client)["id"]
    client.post(f"/api/sessions/{sid}/streets",
                json={"a": [0, 0], "b": [0, 1], "travelTime": 1, "capacity": 1})
    add(client, sid, "S1", [0, 0], [0, 1])
    add(client, sid, "S2", [0, 0], [0, 1])
    state = client.post(f"/api/sessions/{sid}/tick").json()
    assert vehicle(state, "S1")["location"]["kind"] == "street"
    assert vehicle(state, "S2")["statusKey"] == "st.street_full"


def test_unavailable_path(client):
    sid = new_session(client)["id"]
    for b in ([1, 0], [0, 1]):
        client.post(f"/api/sessions/{sid}/roadworks", json={"a": [0, 0], "b": b, "closed": True})
    path = client.get(f"/api/sessions/{sid}/path?sx=0&sy=0&dx=2&dy=2").json()
    assert path["found"] is False and path["path"] == []


# ----- scenarios ---------------------------------------------------------------------------------------

@pytest.mark.parametrize("name", ["directions", "ambulance", "rush_hour"])
def test_scenarios_are_isolated_and_bilingual(client, name):
    sid = new_session(client)["id"]
    add(client, sid, "Mine", [0, 0], [1, 1])
    started = client.post(f"/api/sessions/{sid}/scenarios", json={"name": name}).json()
    rid = started["scenario"]["id"]
    payload = started
    while not payload["scenario"]["finished"]:
        payload = client.post(f"/api/sessions/{sid}/scenarios/{rid}/next").json()
    arabic = client.get(f"/api/sessions/{sid}/scenarios/{rid}?lang=ar").json()
    assert all(step["output"] for step in arabic["scenario"]["steps"])
    # Both language copies ran the same simulation.
    from app.main import store
    run = store.scenario_runs[sid][rid]
    en, ar = run.sims["en"].city, run.sims["ar"].city
    assert en.minute == ar.minute
    assert [(v.name, v.travel_time, v.route) for v in en.vehicles.values()] == \
           [(v.name, v.travel_time, v.route) for v in ar.vehicles.values()]
    # The user's own simulation did not change.
    mine = client.get(f"/api/sessions/{sid}").json()
    assert [v["name"] for v in mine["vehicles"]] == ["Mine"] and mine["minute"] == 0


def test_rush_hour_matches_documented_result(client):
    sid = new_session(client)["id"]
    rid = client.post(f"/api/sessions/{sid}/scenarios",
                      json={"name": "rush_hour"}).json()["scenario"]["id"]
    for _ in range(2):
        payload = client.post(f"/api/sessions/{sid}/scenarios/{rid}/next").json()
    north = payload["state"]["crossroads"][0]["lights"]["North"]
    assert north["queue"] == ["F8", "F9", "F10"]


# ----- sessions and concurrency --------------------------------------------------------------------------

def test_sessions_are_independent_under_concurrency(client):
    ids = [new_session(client)["id"] for _ in range(4)]

    def work(sid):
        add(client, sid, "Car", [0, 0], [2, 2])
        for _ in range(10):
            client.post(f"/api/sessions/{sid}/tick?lang=ar")
        return client.get(f"/api/sessions/{sid}").json()

    with ThreadPoolExecutor(max_workers=4) as pool:
        states = list(pool.map(work, ids))
    for state in states:
        assert state["minute"] == 10
        assert vehicle(state, "Car")["arrived"]
        assert vehicle(state, "Car")["travelTime"] == 6
    # The global language of the engine is left unchanged.
    assert engine.texts_module.get_language() == "en"


def test_history_records_every_minute(client):
    sid = new_session(client)["id"]
    add(client, sid, "Car", [0, 0], [2, 2])
    client.post(f"/api/sessions/{sid}/tick", json={"minutes": 5})
    history = client.get(f"/api/sessions/{sid}/history").json()["history"]
    assert [p["minute"] for p in history] == [0, 1, 2, 3, 4, 5]
    assert history[-1]["total"] == 1


# ----- console parity ---------------------------------------------------------------------------------------

def console_reference(script: Path, lang: str):
    """Run the ORIGINAL console program with a command script; return output per input line."""
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    result = subprocess.run(
        [sys.executable, "main.py", "--lang", lang, "--plain-arabic", "--commands"],
        cwd=ENGINE_DIR, input=script.read_text(encoding="utf-8"), capture_output=True,
        text=True, encoding="utf-8", env=env, timeout=60)
    chunks, current = [], None
    for line in result.stdout.splitlines():
        if line.startswith("> "):
            if current is not None:
                chunks.append(current)
            current = {"line": line[2:], "output": []}
        elif current is not None:
            current["output"].append(line)
    if current is not None:
        chunks.append(current)
    return chunks


@pytest.mark.parametrize("lang", ["en", "ar"])
@pytest.mark.parametrize("script", ["test-cases.txt", "demo-directions.txt"])
def test_web_console_matches_original_console(client, script, lang):
    reference = console_reference(ENGINE_DIR / "data" / script, lang)
    assert len(reference) > 10
    sid = new_session(client)["id"]
    for chunk in reference:
        if chunk["line"].strip().lower() in ("exit", "quit"):
            break
        expected = "\n".join(chunk["output"]).rstrip()
        got = client.post(f"/api/sessions/{sid}/console?lang={lang}",
                          json={"line": chunk["line"]}).json()["output"].rstrip()
        assert got == expected.removesuffix(engine.texts_module.TEXTS["goodbye"][lang]).rstrip(), \
            chunk["line"]


def test_rest_actions_match_console_commands(client):
    """The same scenario through REST endpoints and through console commands ends equal."""
    script = ["add-vehicle Car 0 0 2 2", "add-vehicle Amb 2 0 0 2 priority", "tick",
              "roadworks 0 1 0 2 on", "set-street 1 1 2 1 4 10", "run"]
    console_sid = new_session(client)["id"]
    for line in script:
        client.post(f"/api/sessions/{console_sid}/console", json={"line": line})

    rest_sid = new_session(client)["id"]
    add(client, rest_sid, "Car", [0, 0], [2, 2])
    add(client, rest_sid, "Amb", [2, 0], [0, 2], priority=True)
    client.post(f"/api/sessions/{rest_sid}/tick")
    client.post(f"/api/sessions/{rest_sid}/roadworks", json={"a": [0, 1], "b": [0, 2], "closed": True})
    client.post(f"/api/sessions/{rest_sid}/streets",
                json={"a": [1, 1], "b": [2, 1], "travelTime": 4, "capacity": 10})
    client.post(f"/api/sessions/{rest_sid}/run")

    a = client.get(f"/api/sessions/{console_sid}").json()
    b = client.get(f"/api/sessions/{rest_sid}").json()
    keys = ("name", "route", "travelTime", "drivingTime", "waitingTime", "arrived")
    assert a["minute"] == b["minute"]
    assert [{k: v[k] for k in keys} for v in a["vehicles"]] == \
           [{k: v[k] for k in keys} for v in b["vehicles"]]


# ----- immersive-experience additions ----------------------------------------------------------------

def test_dijkstra_trace_is_the_original_execution(client):
    """The trace comes from the original function's heap; replaying it must give its result."""
    sid = new_session(client, width=5, height=4)["id"]
    client.post(f"/api/sessions/{sid}/roadworks", json={"a": [1, 1], "b": [2, 1], "closed": True})
    result = client.get(f"/api/sessions/{sid}/path?sx=0&sy=1&dx=4&dy=1").json()
    trace = result["trace"]
    assert trace[0] == {"op": "settle", "distance": 0, "pos": [0, 1]}
    settled = [t for t in trace if t["op"] == "settle"]
    # Dijkstra settles nodes in non-decreasing distance and stops when the goal is settled.
    assert [t["distance"] for t in settled] == sorted(t["distance"] for t in settled)
    assert settled[-1]["pos"] == [4, 1] and settled[-1]["distance"] == result["minutes"]
    assert sum(1 for t in settled if t["pos"] == [4, 1]) == 1
    # The original module is restored afterwards.
    import heapq
    from app import engine as eng
    assert eng.shortest_path_module.heapq is heapq


def test_showcase_and_spawn_use_the_engine(client):
    response = client.post("/api/sessions?preset=showcase")
    state = response.json()
    assert (state["width"], state["height"]) == (7, 5) and state["minute"] == 2
    assert state["summary"]["priority"] == 1
    sid = state["id"]
    spawned = client.post(f"/api/sessions/{sid}/spawn", json={"count": 6}).json()
    assert len(spawned["added"]) == 6
    names = {v["name"] for v in spawned["vehicles"]}
    assert set(spawned["added"]) <= names
    # Spawned vehicles follow the same rules: they wait at the light opposite their first move.
    for v in spawned["vehicles"]:
        if v["name"] in spawned["added"] and v["location"]["kind"] == "light" and v["route"]:
            assert v["location"]["at"] == v["start"]


@pytest.mark.parametrize("name", ["road_closure", "emergency", "city_rush"])
def test_web_scenarios_run_to_completion_in_both_languages(client, name):
    sid = new_session(client)["id"]
    run = client.post(f"/api/sessions/{sid}/scenarios", json={"name": name}).json()
    rid = run["scenario"]["id"]
    while not run["scenario"]["finished"]:
        run = client.post(f"/api/sessions/{sid}/scenarios/{rid}/next?lang=ar").json()
    assert run["state"]["summary"]["active"] == 0
    assert run["state"]["summary"]["total"] > 0
    en = client.get(f"/api/sessions/{sid}/scenarios/{rid}?lang=en").json()
    assert en["state"]["minute"] == run["state"]["minute"]
    # The user's own city was not touched.
    assert client.get(f"/api/sessions/{sid}").json()["summary"]["total"] == 0
