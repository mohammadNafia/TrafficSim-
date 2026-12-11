"""The shared live city: one server-authoritative simulation for every connected visitor.

Design (see web/docs/REALTIME.md):

* Exactly one ``Simulation`` (the original engine) is the live city. It lives in this
  process; the deployment runs a single process, so there is one source of truth.
* Only the server clock advances time. Browsers never tick the live city; they send
  *intents* over a WebSocket and receive the resulting state.
* Every mutation runs under ``ENGINE_LOCK`` and bumps ``Simulation.version``. The state
  sent afterwards carries that version, so clients can drop anything older.
* Guests may add vehicles and (within limits) close or reopen roads. The host (who knows
  ``TRAFFICSIM_HOST_KEY``) controls the clock, the speed and the city itself.
* Each action carries a client-made id. A repeated id (a retry after a reconnect) gets
  the original answer and is not applied twice.
"""

from __future__ import annotations

import asyncio
import hmac
import json
import logging
import os
import random
import re
import secrets
import time
from collections import OrderedDict, deque
from dataclasses import dataclass, field
from urllib.parse import urlsplit

from fastapi import WebSocket, WebSocketDisconnect

from . import engine, presets, validation
from .engine import ENGINE_LOCK, LIMITS, Side, error_text
from .simulation import Simulation, snapshot

log = logging.getLogger("trafficsim.live")

# ----- configuration (environment variables, all optional) ------------------------------------------

ROOM_NAME = os.environ.get("TRAFFICSIM_ROOM_NAME", "Al-Nahrain Live City")
HOST_KEY = os.environ.get("TRAFFICSIM_HOST_KEY") or ""
MAX_PARTICIPANTS = int(os.environ.get("TRAFFICSIM_MAX_PARTICIPANTS", "150"))
MAX_CONNECTIONS_PER_IP = int(os.environ.get("TRAFFICSIM_MAX_PER_IP", "12"))
MAX_ACTIVE_VEHICLES = int(os.environ.get("TRAFFICSIM_MAX_ACTIVE", "120"))
MAX_REGISTER = int(os.environ.get("TRAFFICSIM_MAX_REGISTER", "2000"))
GUEST_ACTIVE_LIMIT = 6        # vehicles one guest may have on the way at once
GUEST_ADD_INTERVAL = 1.5      # seconds between two vehicles from the same guest
GUEST_ROAD_INTERVAL = 4.0     # seconds between two road changes from the same guest
GUEST_MAX_CLOSED = 3          # roads guests may keep closed at the same time
AMBIENT_FLOOR = 8             # the server adds traffic when fewer are on the way ...
AMBIENT_BATCH = 4             # ... this many at a time (host can turn it off)
ARRIVED_SENT = 30             # arrived vehicles included in each broadcast (newest)
EVENTS_SENT = 80              # newest events included in each broadcast
MAX_MESSAGE_BYTES = 4096
SPEEDS = (0.5, 1, 2, 4)

EXTRA_ORIGINS = {o.strip().rstrip("/") for o in os.environ.get("TRAFFICSIM_ORIGINS", "").split(",")
                 if o.strip()}
DEV_ORIGINS = {"http://localhost:5173", "http://127.0.0.1:5173",
               "http://localhost:8000", "http://127.0.0.1:8000"}

NICK_RE = re.compile(r"[^\w؀-ۿ \-]", re.UNICODE)

TEXT = {
    "not_host": {"en": "Only the host can do that.", "ar": "هذا الإجراء متاح للمضيف فقط."},
    "slow_down": {"en": "Too fast: wait a moment and try again.",
                  "ar": "بسرعة كبيرة: انتظر لحظة ثم حاول مرة أخرى."},
    "your_limit": {"en": "You already have {n} vehicles on the way. Wait for one to arrive.",
                   "ar": "لديك {n} مركبات في الطريق. انتظر حتى تصل إحداها."},
    "city_full": {"en": "The live city is full ({n} vehicles on the way). Try again soon.",
                  "ar": "المدينة الحية ممتلئة ({n} مركبة في الطريق). حاول بعد قليل."},
    "roads_limit": {"en": "Guests can keep at most {n} roads closed. Reopen one first.",
                    "ar": "يمكن للضيوف إبقاء {n} طرق مغلقة كحد أقصى. أعد فتح أحدها أولًا."},
    "bad_message": {"en": "That message was not understood.", "ar": "لم تُفهم هذه الرسالة."},
    "room_full": {"en": "The live city has reached its visitor limit.",
                  "ar": "وصلت المدينة الحية إلى الحد الأقصى من الزوار."},
    "renewed": {"en": "The live city was renewed after {n} vehicles.",
                "ar": "جُدِّدت المدينة الحية بعد {n} مركبة."},
}


def text(key, lang, **values):
    return TEXT[key][lang].format(**values)


class ActionError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


# ----- people ----------------------------------------------------------------------------------------

@dataclass
class Participant:
    ws: WebSocket
    id: str
    client: str           # stable id from the browser (localStorage), used for de-duplication
    name: str
    host: bool
    lang: str
    ip: str
    joined: float = field(default_factory=time.time)
    last_add: float = 0.0
    last_road: float = 0.0
    outbox: deque = field(default_factory=deque)
    latest_state: dict | None = None
    wake: asyncio.Event = field(default_factory=asyncio.Event)
    closed: bool = False

    def public(self):
        return {"id": self.id, "name": self.name, "role": "host" if self.host else "guest",
                "joined": int(self.joined)}

    def push(self, message: dict):
        """Queue a message. States are coalesced: a slow client only gets the newest one."""
        if message.get("type") == "state":
            self.latest_state = message
        else:
            if len(self.outbox) > 100:
                self.outbox.popleft()
            self.outbox.append(message)
        self.wake.set()


# ----- the room ----------------------------------------------------------------------------------

class LiveRoom:
    def __init__(self):
        self.sim = Simulation(7, 5)
        self.sim.rng = random.Random(secrets.randbits(32))
        presets.build_showcase(self.sim)
        self.sim.rng = random.Random(secrets.randbits(32))
        self.playing = True
        self.speed = 1
        self.ambient = True
        self.people: dict[str, Participant] = {}
        self.feed: deque = deque(maxlen=40)
        self.owners: dict[str, str] = {}               # vehicle name -> participant client id
        self.answers: OrderedDict[str, dict] = OrderedDict()   # (client, action id) -> ack
        self.started = time.time()
        self.renewals = 0
        self._clock: asyncio.Task | None = None
        self._serial = 0
        self.ticks = 0

    # -- lifecycle ------------------------------------------------------------------------------

    @property
    def id(self):
        return self.sim.id

    def start(self):
        if self._clock is None:
            self._clock = asyncio.create_task(self._run_clock())

    async def stop(self):
        if self._clock:
            self._clock.cancel()
            try:
                await self._clock
            except asyncio.CancelledError:
                pass
            self._clock = None

    async def _run_clock(self):
        """The only thing that advances the live city's time."""
        while True:
            try:
                await asyncio.sleep(1 / self.speed if self.playing else 0.5)
                if not self.playing or not self.people:
                    continue  # nobody watching: the city waits (and costs nothing)
                await asyncio.to_thread(self._tick_once)
                await self.broadcast_state()
            except asyncio.CancelledError:
                raise
            except Exception:  # never let one bad minute stop the clock
                log.exception("live clock error")

    def _tick_once(self):
        with ENGINE_LOCK:
            self.sim.tick(1)
            self.ticks += 1
            if self.ambient and len(self.sim.city.active_vehicles()) < AMBIENT_FLOOR:
                presets.spawn(self.sim, AMBIENT_BATCH, 0.06)
            if len(self.sim.city.vehicles) >= MAX_REGISTER:
                self._renew_locked(reason="renewed")

    def _renew_locked(self, reason=None, build=None):
        total = len(self.sim.city.vehicles)
        (build or presets.build_showcase)(self.sim)
        self.sim.rng = random.Random(secrets.randbits(32))
        self.sim.changed()
        self.owners.clear()
        self.renewals += 1
        if reason:
            self._feed("system", None, "renewed", {"n": total})

    # -- state -----------------------------------------------------------------------------------

    def state_for(self, lang: str) -> dict:
        """A snapshot for broadcasting: every vehicle on the way plus the newest arrivals."""
        state = snapshot(self.sim, lang, events_limit=EVENTS_SENT)
        vehicles = state["vehicles"]
        moving = [v for v in vehicles if not v["arrived"]]
        arrived = [v for v in vehicles if v["arrived"]]
        state["vehicles"] = moving + arrived[-ARRIVED_SENT:]
        state["live"] = {"trimmedArrived": max(0, len(arrived) - ARRIVED_SENT)}
        return state

    def room_json(self):
        return {"id": self.id, "name": ROOM_NAME, "online": len(self.people),
                "hosts": sum(1 for p in self.people.values() if p.host),
                "playing": self.playing, "speed": self.speed, "ambient": self.ambient,
                "minute": self.sim.city.minute, "version": self.sim.version,
                "limits": {"activeMax": MAX_ACTIVE_VEHICLES, "guestActive": GUEST_ACTIVE_LIMIT,
                           "guestClosed": GUEST_MAX_CLOSED, "speeds": list(SPEEDS)},
                "uptime": int(time.time() - self.started)}

    async def broadcast_state(self):
        if not self.people:
            return
        langs = {p.lang for p in self.people.values()}
        states = await asyncio.to_thread(self._states_locked, langs)
        room = self.room_json()
        for p in list(self.people.values()):
            p.push({"type": "state", "version": states[p.lang]["version"], "room": room,
                    "state": states[p.lang]})

    def _states_locked(self, langs):
        with ENGINE_LOCK:
            return {lang: self.state_for(lang) for lang in langs}

    def broadcast(self, message: dict):
        for p in list(self.people.values()):
            p.push(message)

    def _feed(self, kind, who: Participant | None, key, values, vehicle=None):
        item = {"id": f"{int(time.time() * 1000)}-{len(self.feed)}-{secrets.token_hex(2)}",
                "kind": kind, "key": key, "values": values,
                "who": who.public() if who else None, "vehicle": vehicle,
                "at": time.time(), "minute": self.sim.city.minute}
        self.feed.append(item)
        self.broadcast({"type": "feed", "item": self._render_feed(item, None)})
        return item

    @staticmethod
    def _render_feed(item, _lang):
        item = dict(item)
        if item["key"] in TEXT:
            item["text"] = {lang: text(item["key"], lang, **item["values"]) for lang in ("en", "ar")}
        return item

    def presence(self):
        self.broadcast({"type": "presence", "people": [p.public() for p in self.people.values()],
                        "room": self.room_json()})

    # -- connections -------------------------------------------------------------------------------

    def origin_allowed(self, ws: WebSocket) -> bool:
        origin = (ws.headers.get("origin") or "").rstrip("/")
        if not origin:
            return True  # not a browser (tests, CLI tools): nothing to protect against
        if origin in DEV_ORIGINS or origin in EXTRA_ORIGINS:
            return True
        host = ws.headers.get("x-forwarded-host") or ws.headers.get("host") or ""
        return urlsplit(origin).netloc == host

    async def serve(self, ws: WebSocket):
        params = ws.query_params
        lang = params.get("lang") if params.get("lang") in ("en", "ar") else "en"
        if not self.origin_allowed(ws):
            await ws.close(code=4403)
            return
        ip = (ws.headers.get("x-forwarded-for") or (ws.client.host if ws.client else "?")).split(",")[0].strip()
        if len(self.people) >= MAX_PARTICIPANTS or \
                sum(1 for p in self.people.values() if p.ip == ip) >= MAX_CONNECTIONS_PER_IP:
            await ws.accept()
            await ws.send_json({"type": "error", "code": "room_full", "message": text("room_full", lang)})
            await ws.close(code=4429)
            return
        await ws.accept()

        client = re.sub(r"[^a-zA-Z0-9_-]", "", params.get("client", ""))[:40] or secrets.token_hex(8)
        key = params.get("key", "")
        host = bool(HOST_KEY) and bool(key) and hmac.compare_digest(key, HOST_KEY)
        self._serial += 1
        person = Participant(ws=ws, id=secrets.token_hex(4), client=client,
                             name=self._nickname(params.get("name", "")), host=host, lang=lang, ip=ip)
        self.people[person.id] = person

        states = await asyncio.to_thread(self._states_locked, {lang})
        person.push({"type": "welcome", "you": {**person.public(), "client": client},
                     "room": self.room_json(), "version": states[lang]["version"],
                     "state": states[lang],
                     "feed": [self._render_feed(i, lang) for i in self.feed],
                     "people": [p.public() for p in self.people.values()],
                     "hostConfigured": bool(HOST_KEY), "keyRejected": bool(key) and not host})
        self.presence()
        writer = asyncio.create_task(self._writer(person))
        try:
            while True:
                raw = await ws.receive_text()
                if len(raw) > MAX_MESSAGE_BYTES:
                    person.push({"type": "error", "code": "too_large",
                                 "message": text("bad_message", person.lang)})
                    continue
                await self._handle(person, raw)
        except WebSocketDisconnect:
            pass
        except Exception:
            log.exception("live connection error")
        finally:
            person.closed = True
            person.wake.set()
            self.people.pop(person.id, None)
            writer.cancel()
            self.presence()

    async def _writer(self, person: Participant):
        try:
            while not person.closed:
                await person.wake.wait()
                person.wake.clear()
                while person.outbox:
                    await asyncio.wait_for(person.ws.send_text(json.dumps(person.outbox.popleft())), 10)
                if person.latest_state is not None:
                    message, person.latest_state = person.latest_state, None
                    await asyncio.wait_for(person.ws.send_text(json.dumps(message)), 10)
        except (asyncio.CancelledError, WebSocketDisconnect):
            pass
        except Exception:
            # A client that cannot keep up (or vanished) is disconnected; it will reconnect.
            try:
                await person.ws.close(code=4408)
            except Exception:
                pass

    def _nickname(self, raw: str) -> str:
        name = NICK_RE.sub("", (raw or "").strip())[:18].strip()
        return name or f"Guest {secrets.randbelow(900) + 100}"

    # -- intents ----------------------------------------------------------------------------------------

    async def _handle(self, person: Participant, raw: str):
        try:
            message = json.loads(raw)
            if not isinstance(message, dict):
                raise ValueError
        except ValueError:
            person.push({"type": "error", "code": "bad_message", "message": text("bad_message", person.lang)})
            return
        kind = message.get("type")
        if kind == "ping":
            person.push({"type": "pong", "t": message.get("t"), "version": self.sim.version})
            return
        if kind == "hello":
            lang = message.get("lang")
            if lang in ("en", "ar") and lang != person.lang:
                person.lang = lang
                states = await asyncio.to_thread(self._states_locked, {lang})
                person.push({"type": "state", "version": states[lang]["version"],
                             "room": self.room_json(), "state": states[lang]})
            name = message.get("name")
            if isinstance(name, str) and name.strip():
                person.name = self._nickname(name)
                self.presence()
            return
        if kind != "action":
            person.push({"type": "error", "code": "bad_message", "message": text("bad_message", person.lang)})
            return

        action_id = str(message.get("id", ""))[:64]
        dedupe_key = f"{person.client}:{action_id}"
        if action_id and dedupe_key in self.answers:
            person.push(self.answers[dedupe_key])  # a retry: same answer, nothing applied twice
            return
        try:
            result = await self._apply(person, message.get("action"), message)
            ack = {"type": "ack", "id": action_id, "ok": True, "result": result,
                   "version": self.sim.version}
        except ActionError as error:
            ack = {"type": "ack", "id": action_id, "ok": False,
                   "error": {"code": error.code, "message": error.message}}
        if action_id:
            self.answers[dedupe_key] = ack
            while len(self.answers) > 3000:
                self.answers.popitem(last=False)
        person.push(ack)
        if ack["ok"]:
            await self.broadcast_state()

    def _require_host(self, person):
        if not person.host:
            raise ActionError("not_host", text("not_host", person.lang))

    async def _apply(self, person: Participant, action, body: dict):
        lang = person.lang
        handler = {
            "add_vehicle": self._add_vehicle,
            "roadworks": self._roadworks,
            "playback": self._playback,
            "step": self._step,
            "reset": self._reset,
            "new_city": self._new_city,
            "ambient": self._ambient,
            "street": self._street,
            "light": self._light,
            "reopen_all": self._reopen_all,
        }.get(action)
        if handler is None:
            raise ActionError("bad_message", text("bad_message", lang))
        return await handler(person, body)

    @staticmethod
    def _pos(value):
        if (not isinstance(value, (list, tuple)) or len(value) != 2
                or not all(isinstance(v, int) and not isinstance(v, bool) for v in value)):
            raise ValueError("bad position")
        return (value[0], value[1])

    def _engine(self, person, function, *args):
        """Run an engine call under the lock; engine refusals become localized errors."""
        with ENGINE_LOCK:
            try:
                return function(*args)
            except validation.InputError as error:
                raise ActionError("invalid_input", str(error)) from error
            except ValueError as error:
                raise ActionError("rejected", error_text(error, person.lang)) from error

    async def _add_vehicle(self, person: Participant, body):
        lang = person.lang
        try:
            start, dest = self._pos(body.get("start")), self._pos(body.get("destination"))
        except ValueError:
            raise ActionError("bad_message", text("bad_message", lang))
        priority = bool(body.get("priority"))
        now = time.time()
        if not person.host:
            if now - person.last_add < GUEST_ADD_INTERVAL:
                raise ActionError("slow_down", text("slow_down", lang))
            mine = sum(1 for name, owner in self.owners.items() if owner == person.client
                       and name in self.sim.city.vehicles and not self.sim.city.vehicles[name].arrived)
            if mine >= GUEST_ACTIVE_LIMIT:
                raise ActionError("your_limit", text("your_limit", lang, n=GUEST_ACTIVE_LIMIT))
        if len(self.sim.city.active_vehicles()) >= MAX_ACTIVE_VEHICLES:
            raise ActionError("city_full", text("city_full", lang, n=MAX_ACTIVE_VEHICLES))

        def run():
            name = self._unique_name(body.get("name"), person, priority, lang)
            self.sim.add_vehicle(name, start, dest, priority)
            return name

        name = await asyncio.to_thread(self._engine, person, run)
        person.last_add = now
        self.owners[name] = person.client
        self._feed("vehicle", person, "add_vehicle",
                   {"name": name, "start": list(start), "destination": list(dest), "priority": priority},
                   vehicle=name)
        return {"name": name}

    def _unique_name(self, wanted, person, priority, lang):
        base = None
        if isinstance(wanted, str) and wanted.strip():
            base = validation.clean_name(wanted, lang)
        if base:
            name, n = base, 1
            while name in self.sim.city.vehicles:
                n += 1
                name = f"{base}-{n}"
            return name
        # No name given: "<first word of the nickname>-<n>", or "Amb-<n>" for priority vehicles.
        first = (person.name.split() or ["Car"])[0][:12]
        base = "Amb" if priority else first
        n = 1
        while f"{base}-{n}" in self.sim.city.vehicles:
            n += 1
        return f"{base}-{n}"

    async def _roadworks(self, person: Participant, body):
        lang = person.lang
        try:
            a, b = self._pos(body.get("a")), self._pos(body.get("b"))
        except ValueError:
            raise ActionError("bad_message", text("bad_message", lang))
        closed = bool(body.get("closed"))
        now = time.time()
        if not person.host:
            if now - person.last_road < GUEST_ROAD_INTERVAL:
                raise ActionError("slow_down", text("slow_down", lang))
            closed_now = sum(1 for s in self.sim.city.streets.values() if s.closed) // 2
            if closed and closed_now >= GUEST_MAX_CLOSED:
                raise ActionError("roads_limit", text("roads_limit", lang, n=GUEST_MAX_CLOSED))
        messages = await asyncio.to_thread(self._engine, person, self.sim.set_roadworks, a, b, closed)
        person.last_road = now
        changes = [engine.render(m, lang) for m in messages]
        self._feed("road", person, "roadworks",
                   {"a": list(a), "b": list(b), "closed": closed, "rerouted": len(messages)})
        return {"changes": changes}

    async def _playback(self, person, body):
        self._require_host(person)
        if "playing" in body:
            self.playing = bool(body["playing"])
        if "speed" in body:
            speed = body["speed"]
            if speed not in SPEEDS:
                raise ActionError("bad_message", text("bad_message", person.lang))
            self.speed = speed
        self._feed("host", person, "playback", {"playing": self.playing, "speed": self.speed})
        return self.room_json()

    async def _step(self, person, body):
        self._require_host(person)
        minutes = body.get("minutes", 1)
        if not isinstance(minutes, int) or not 1 <= minutes <= 60:
            raise ActionError("bad_message", text("bad_message", person.lang))
        await asyncio.to_thread(self._engine, person, self.sim.tick, minutes)
        return {"minute": self.sim.city.minute}

    async def _reset(self, person, body):
        self._require_host(person)
        await asyncio.to_thread(self._engine, person, self._renew_locked_plain)
        self._feed("host", person, "reset", {})
        return {}

    def _renew_locked_plain(self):
        self._renew_locked()

    async def _new_city(self, person, body):
        self._require_host(person)
        width, height = body.get("width"), body.get("height")
        lang = person.lang
        for value in (width, height):
            if not isinstance(value, int) or not 2 <= value <= LIMITS["grid_max"]:
                raise ActionError("invalid_input", str(validation.InputError(
                    "range", lang, field=validation.FIELD_NAMES["width"][lang],
                    low=2, high=LIMITS["grid_max"])))

        def build(sim):
            sim.new_city(width, height, log=True)
            presets.spawn(sim, max(6, width * height // 2), 0.06)

        await asyncio.to_thread(self._engine, person, self._renew_locked, None, build)
        self._feed("host", person, "new_city", {"width": width, "height": height})
        return {}

    async def _ambient(self, person, body):
        self._require_host(person)
        self.ambient = bool(body.get("on"))
        self._feed("host", person, "ambient", {"on": self.ambient})
        return self.room_json()

    async def _street(self, person, body):
        self._require_host(person)
        lang = person.lang
        try:
            a, b = self._pos(body.get("a")), self._pos(body.get("b"))
            travel, capacity = int(body.get("travelTime")), int(body.get("capacity"))
        except (ValueError, TypeError):
            raise ActionError("bad_message", text("bad_message", lang))

        def run():
            validation.check_range(travel, "travelTime", 1, LIMITS["travel_time_max"], lang)
            validation.check_range(capacity, "capacity", 1, LIMITS["capacity_max"], lang)
            return self.sim.set_street(a, b, travel, capacity)

        await asyncio.to_thread(self._engine, person, run)
        self._feed("host", person, "street", {"a": list(a), "b": list(b), "travelTime": travel})
        return {}

    async def _light(self, person, body):
        self._require_host(person)
        lang = person.lang
        try:
            pos = self._pos(body.get("position"))
            side = Side(body.get("side"))
            flow, cap = int(body.get("flow")), int(body.get("queueCapacity"))
        except (ValueError, TypeError):
            raise ActionError("bad_message", text("bad_message", lang))

        def run():
            validation.check_range(flow, "flow", 1, LIMITS["flow_max"], lang)
            validation.check_range(cap, "queueCapacity", 1, LIMITS["queue_capacity_max"], lang)
            self.sim.set_light(pos, side, flow, cap)

        await asyncio.to_thread(self._engine, person, run)
        self._feed("host", person, "light", {"position": list(pos), "side": side.value})
        return {}

    async def _reopen_all(self, person, body):
        self._require_host(person)

        def run():
            city = self.sim.city
            pairs = {tuple(sorted((s.start, s.end))) for s in city.streets.values() if s.closed}
            for a, b in pairs:
                self.sim.set_roadworks(a, b, False)
            return len(pairs)

        count = await asyncio.to_thread(self._engine, person, run)
        self._feed("host", person, "reopen_all", {"n": count})
        return {"reopened": count}
