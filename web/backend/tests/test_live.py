"""The shared live city: synchronisation, permissions, limits and de-duplication."""

import time

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app import live, main


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setattr(live, "HOST_KEY", "test-host-key")
    monkeypatch.setattr(live, "GUEST_ADD_INTERVAL", 0.0)
    monkeypatch.setattr(live, "GUEST_ROAD_INTERVAL", 0.0)
    with TestClient(main.app) as c:
        main.ROOM.playing = False  # tests drive time themselves
        yield c


def until(ws, kind, predicate=lambda m: True, limit=200):
    for _ in range(limit):
        message = ws.receive_json()
        if message["type"] == kind and predicate(message):
            return message
    raise AssertionError(f"no {kind} message")


def join(client, name="", key="", lang="en", cid=None, origin=None):
    q = f"/api/live/ws?lang={lang}&client={cid or name or 'c'}{time.time_ns()}&name={name}"
    if key:
        q += f"&key={key}"
    headers = {"origin": origin} if origin else {}
    ws = client.websocket_connect(q, headers=headers)
    return ws


def act(ws, action, aid, **body):
    ws.send_json({"type": "action", "id": aid, "action": action, **body})
    return until(ws, "ack", lambda m: m["id"] == aid)


def test_welcome_and_late_join_get_the_same_authoritative_state(client):
    with join(client, "Ali") as a:
        wa = until(a, "welcome")
        assert wa["you"]["role"] == "guest" and wa["you"]["name"] == "Ali"
        assert wa["state"]["id"] == main.ROOM.id
        assert wa["room"]["online"] == 1
        with join(client, "Sara") as b:
            wb = until(b, "welcome")
            assert wb["version"] == wa["version"] == main.ROOM.sim.version
            assert wb["state"]["minute"] == wa["state"]["minute"]
            assert wb["room"]["online"] == 2


def test_vehicle_added_by_one_client_reaches_every_client(client):
    with join(client, "Ali") as a, join(client, "Sara") as b:
        until(a, "welcome")
        until(b, "welcome")
        ack = act(a, "add_vehicle", "x1", start=[0, 0], destination=[6, 4])
        assert ack["ok"], ack
        name = ack["result"]["name"]
        state = feed = None
        for _ in range(200):
            m = b.receive_json()
            if m["type"] == "feed" and m["item"]["vehicle"] == name:
                feed = m
            if m["type"] == "state" and any(v["name"] == name for v in m["state"]["vehicles"]):
                state = m
            if state and feed:
                break
        assert state["version"] >= ack["version"]
        assert feed["item"]["who"]["name"] == "Ali"


def test_repeated_action_id_is_applied_once(client):
    with join(client, cid="same") as a:
        until(a, "welcome")
        before = len(main.ROOM.sim.city.vehicles)
        first = act(a, "add_vehicle", "dup", start=[1, 1], destination=[5, 3])
        second = act(a, "add_vehicle", "dup", start=[1, 1], destination=[5, 3])
        assert first == second
        assert len(main.ROOM.sim.city.vehicles) == before + 1


def test_guests_cannot_use_host_actions(client):
    with join(client) as a:
        until(a, "welcome")
        for action, body in [("reset", {}), ("playback", {"playing": True}), ("step", {"minutes": 1}),
                             ("new_city", {"width": 4, "height": 4}), ("ambient", {"on": False})]:
            ack = act(a, action, f"h-{action}", **body)
            assert not ack["ok"] and ack["error"]["code"] == "not_host"


def test_host_controls_the_clock_and_the_city(client):
    with join(client, key="test-host-key") as h, join(client) as g:
        assert until(h, "welcome")["you"]["role"] == "host"
        until(g, "welcome")
        minute = main.ROOM.sim.city.minute
        assert act(h, "step", "s1", minutes=3)["ok"]
        state = until(g, "state", lambda m: m["state"]["minute"] == minute + 3)
        assert state["state"]["minute"] == minute + 3
        assert act(h, "new_city", "n1", width=4, height=3)["ok"]
        until(g, "state", lambda m: m["state"]["width"] == 4 and m["state"]["height"] == 3)


def test_wrong_host_key_is_a_guest(client):
    with join(client, key="nope") as a:
        welcome = until(a, "welcome")
        assert welcome["you"]["role"] == "guest" and welcome["keyRejected"]


def test_rest_cannot_change_the_live_city_but_can_read_it(client):
    rid = main.ROOM.id
    assert client.get(f"/api/sessions/{rid}").status_code == 200
    assert client.get(f"/api/sessions/{rid}/path?sx=0&sy=0&dx=2&dy=2").status_code == 200
    for path, body in [("reset", None), ("tick", {"minutes": 1}),
                       ("vehicles", {"name": "X", "start": [0, 0], "destination": [1, 1]}),
                       ("roadworks", {"a": [0, 0], "b": [1, 0], "closed": True})]:
        r = client.post(f"/api/sessions/{rid}/{path}", json=body)
        assert r.status_code == 403 and r.json()["detail"]["code"] == "live_readonly"
    info = client.get("/api/live").json()
    assert info["id"] == rid and "online" in info


def test_invalid_input_is_rejected_with_a_reason(client):
    with join(client) as a:
        until(a, "welcome")
        a.send_text("not json")
        assert until(a, "error")["code"] == "bad_message"
        assert act(a, "add_vehicle", "b1", start=[0], destination=[1, 1])["error"]["code"] == "bad_message"
        ack = act(a, "add_vehicle", "b2", start=[0, 0], destination=[99, 99])
        assert not ack["ok"] and ack["error"]["code"] == "rejected"
        assert act(a, "teleport", "b3")["error"]["code"] == "bad_message"


def test_rate_limit_and_personal_limit(client, monkeypatch):
    monkeypatch.setattr(live, "GUEST_ADD_INTERVAL", 30.0)
    with join(client) as a:
        until(a, "welcome")
        assert act(a, "add_vehicle", "r1", start=[0, 0], destination=[6, 4])["ok"]
        assert act(a, "add_vehicle", "r2", start=[0, 0], destination=[6, 4])["error"]["code"] == "slow_down"
    monkeypatch.setattr(live, "GUEST_ADD_INTERVAL", 0.0)
    with join(client) as b:
        until(b, "welcome")
        for i in range(live.GUEST_ACTIVE_LIMIT):
            assert act(b, "add_vehicle", f"p{i}", start=[0, i % 5], destination=[6, 4 - i % 5])["ok"]
        ack = act(b, "add_vehicle", "p-over", start=[0, 0], destination=[6, 4])
        assert ack["error"]["code"] == "your_limit"


def test_city_capacity_limit(client, monkeypatch):
    monkeypatch.setattr(live, "MAX_ACTIVE_VEHICLES", len(main.ROOM.sim.city.active_vehicles()))
    with join(client) as a:
        until(a, "welcome")
        assert act(a, "add_vehicle", "c1", start=[0, 0], destination=[6, 4])["error"]["code"] == "city_full"


def test_guest_road_closures_are_limited_and_reroute(client):
    with join(client) as a, join(client, key="test-host-key") as h:
        until(a, "welcome")
        until(h, "welcome")
        roads = [([0, 0], [1, 0]), ([2, 2], [3, 2]), ([4, 1], [4, 2]), ([5, 3], [6, 3])]
        for i, (x, y) in enumerate(roads[: live.GUEST_MAX_CLOSED]):
            assert act(a, "roadworks", f"w{i}", a=x, b=y, closed=True)["ok"]
        ack = act(a, "roadworks", "w-over", a=roads[3][0], b=roads[3][1], closed=True)
        assert ack["error"]["code"] == "roads_limit"
        assert act(h, "reopen_all", "w-host")["ok"]
        assert not any(s.closed for s in main.ROOM.sim.city.streets.values())


def test_foreign_origin_is_refused(client):
    with pytest.raises(WebSocketDisconnect):
        with join(client, origin="https://evil.example") as a:
            a.receive_json()


def test_concurrent_adds_from_many_clients_are_all_applied(client):
    sockets = [join(client, f"P{i}") for i in range(5)]
    opened = [ws.__enter__() for ws in sockets]
    try:
        for ws in opened:
            until(ws, "welcome")
        before = len(main.ROOM.sim.city.vehicles)
        for i, ws in enumerate(opened):
            ws.send_json({"type": "action", "id": f"cc{i}", "action": "add_vehicle",
                          "start": [i, 0], "destination": [6 - i, 4]})
        names = [until(ws, "ack", lambda m, i=i: m["id"] == f"cc{i}")["result"]["name"]
                 for i, ws in enumerate(opened)]
        assert len(set(names)) == 5
        assert len(main.ROOM.sim.city.vehicles) == before + 5
        final_version = main.ROOM.sim.version
        for ws in opened:
            until(ws, "state", lambda m: m["version"] == final_version)
    finally:
        for ws in sockets:
            ws.__exit__(None, None, None)
