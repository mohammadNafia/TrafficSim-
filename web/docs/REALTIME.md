# TrafficSim Live — the shared real-time city

This page explains how the shared city works: who owns the state, how it travels to the browsers, what is
kept, what is lost on restart, and where the limits are. The code is in
[`backend/app/live.py`](../backend/app/live.py) (server) and
[`frontend/src/live/client.ts`](../frontend/src/live/client.ts) (browser). The tests are in
[`backend/tests/test_live.py`](../backend/tests/test_live.py).

## 1. The idea in one paragraph

There is exactly **one** shared city per server process. The server owns it. Only the server's clock moves
it forward. Browsers never compute the simulation: they send *intents* ("add a vehicle from (0,0) to
(3,2)", "close this road") over a WebSocket, the server checks them, applies them to the original
TrafficSim engine, and sends the new state to everyone. Every browser draws what the server sent, so
every screen shows the same city.

## 2. State ownership

| What | Owner | Where it lives |
|---|---|---|
| City, vehicles, lights, streets, clock | Server | One `Simulation` object pinned by `LiveRoom` (not in the private-session store, never evicted) |
| State version (integer, +1 per change) | Server | `Simulation.version`, sent with every state |
| Who is online, names, host flag | Server | `LiveRoom.people` |
| Activity feed (last 40 items) | Server | `LiveRoom.feed` |
| Answers to recent actions (for de-duplication) | Server | `LiveRoom.answers`, LRU of 3000 |
| Camera, selection, panels, language | Browser | React/zustand store; never sent |
| Nickname, client id, host key | Browser | `localStorage` |

The browser keeps the last version it accepted and **drops any state with a lower version**, so a late
message can never move the city backwards on screen.

## 3. Lifecycle

1. **Process start.** FastAPI's `lifespan` creates `LiveRoom()` and starts it. The room builds the 7×5
   showcase city (the same preset as the private sandbox) with its starting traffic.
2. **First person joins.** The clock task starts ticking (one engine minute every `1/speed` seconds;
   speeds 0.5, 1, 2, 4).
3. **While people are connected and the clock is playing**, the server ticks, and after each tick it
   broadcasts the new state. If fewer than 8 vehicles are on the way, it adds 4 ambient vehicles so the
   city never looks empty (the host can turn this off).
4. **Everyone leaves.** The clock stops. The city stays in memory exactly as it was; the next person
   continues from there.
5. **Renewal.** The engine keeps arrived vehicles forever, so the vehicle register grows. When it reaches
   2000, the room replaces the city with a fresh showcase city and posts a notice in the feed.
6. **Process stop or restart** (deploy, crash, Railway restart): the city is lost; see §6.

## 4. Protocol

Endpoint: `GET /api/live/ws?client=<id>&name=<nick>&lang=en|ar[&key=<host key>]` (WebSocket; `wss://`
in production). Plain JSON text messages, at most 4096 bytes each.

**Server → browser**

| type | When | Content |
|---|---|---|
| `welcome` | Right after connecting | `you` (id, name, host), `room`, full `state`, `version`, `feed`, `people`, `hostConfigured`, `keyRejected` |
| `state` | After each tick and after each accepted action | `version`, `room`, `state` (snapshot in the person's language) |
| `presence` | Someone joins, leaves or renames | `people` |
| `feed` | Something happened (vehicle added, road closed, reset…) | `item` |
| `ack` | Answer to one action | `id`, `ok`, `result` or `error {code, message}`, `version` |
| `pong` | Answer to `ping` | `t`, `version` |
| `error` | Bad message, room full | `code`, `message` |

**Browser → server**

| type | Content |
|---|---|
| `hello` | `lang` and/or `name` (change language or nickname) |
| `ping` | `t` (browser time; used to show latency) |
| `action` | `id` (unique per action), `action`, and the action's fields |

Actions: `add_vehicle` and `roadworks` (everyone, within the guest limits) and `playback`, `step`,
`reset`, `new_city`, `ambient`, `street` (travel time, capacity), `light` (flow, queue) and `reopen_all`
(host only).

### Snapshots are trimmed

Each broadcast carries the full city (crossroads, streets, lights, queues), all active vehicles, the **30
newest** arrived vehicles and the **80 newest** events. Without the trim, a broadcast after 300 simulated
minutes was about 220 KB; with it, the size stays flat.

### Slow clients

Each person has an outbox and a writer task. Small messages (acks, feed, presence) queue in order;
**states are coalesced** — if a newer state is ready before the old one was sent, only the newest is
sent. A send that takes more than 10 s closes that connection (code 4408); the browser reconnects.

## 5. Reconnection, retries and duplicates

* The browser reconnects automatically with exponential back-off (0.5 s, 1 s, 2 s … capped at 8 s) and
  shows "Reconnecting…" in the live pill.
* On reconnect, the `welcome` message carries the whole current state, so nothing has to be replayed.
* Actions that were sent but not answered are **re-sent with the same `id`** after reconnecting. The
  server remembers the answer for `client:id`; a repeat gets the original answer and is **not applied
  twice** (tested: `test_duplicate_action_is_applied_once`).
* An action without an answer after 15 s fails in the browser with a toast.

## 6. Persistence and restart behaviour

The shared city is **in memory only**. There is no database and no volume. On a redeploy or restart:

* the city, the feed and the list of people are gone; a fresh city is built;
* every browser sees the socket close, reconnects, receives a `welcome` with the new city, and carries on;
* nicknames survive because they are stored in each browser.

This is a deliberate choice for a classroom demonstration: no personal data is stored on the server,
and a restart always gives a clean, working city.

## 7. Permissions

* **Host**: whoever connects with the key stored in the `TRAFFICSIM_HOST_KEY` environment variable
  (compared in constant time). Open the site once with `?host=<key>`; the key is saved in that browser
  and removed from the address bar. If the variable is not set, nobody is host and the room runs by
  itself.
* **Guests** may add vehicles and close or reopen roads, within limits. Pausing, speed, step, reset, new
  city, ambient traffic, street and light settings and "reopen all" are refused with `not_host`.
* The REST API (`/api/sessions/...`) can **read** the live city but every write to it is refused with
  `403 live_readonly`, so the WebSocket path with its checks is the only way to change it.

## 8. Limits (all enforced on the server)

| Limit | Value | Setting |
|---|---|---|
| People in the room | 150 | `TRAFFICSIM_MAX_PARTICIPANTS` |
| Connections from one IP address | 12 | `TRAFFICSIM_MAX_PER_IP` |
| Active vehicles in the city | 120 | `TRAFFICSIM_MAX_ACTIVE` |
| Vehicle register before renewal | 2000 | `TRAFFICSIM_MAX_REGISTER` |
| Active vehicles per guest | 6 | constant |
| Time between two vehicles from one guest | 1.5 s | constant |
| Time between two road changes from one guest | 4 s | constant |
| Roads closed by guests at once | 3 | constant |
| Message size | 4096 bytes | constant |
| Allowed origins | same host, local dev ports, `TRAFFICSIM_ORIGINS` | env |

Every field is checked by the backend (`web/backend/app/validation.py`: types, ranges, names) and then by
the engine itself, which refuses positions outside the grid, streets between non-neighbours and similar
mistakes. A guest therefore cannot send a position outside the grid, an unknown street or a bad type.

## 9. Scaling limits — honest notes

* **One process, one worker.** The room lives in that process's memory. Running two replicas or
  `--workers 2` would create two different cities, and people would see different traffic depending on
  which replica they reached. The deployment is therefore fixed to **1 replica, 1 worker**.
* The engine is pure Python and runs under one lock. A 7×5 city with 100–120 active vehicles ticked in 0.60 ms
  (median; p95 1.06 ms, max 1.58 ms over 60 minutes, measured on the development laptop), so the
  engine is not the bottleneck for a class-size audience; broadcasting JSON to many sockets is.
  At 1× each state was about 53 KB in the production test, so 150 people would need about 8 MB/s of
  outgoing traffic; this was **not** load-tested at 150 — the production test used 8–12 clients.
* Scaling further would need a shared state store (e.g. Redis) plus a single "ticker" elected among
  replicas, or sticky routing by room. This project does not do that.
* The per-IP limit reads the first `X-Forwarded-For` address set by the platform's proxy. Many phones on
  one campus Wi-Fi may share one public IP; 12 connections per IP is set with that in mind.

## 10. Testing

* `backend/tests/test_live.py` — 13 tests: join and late join, an action from one client reaching
  another, de-duplication, host-only actions, wrong host key, REST read-only, invalid input, rate and
  personal limits, city capacity, guest road limit, foreign origin refused, five concurrent senders.
* Against the production URL: 8 simultaneous clients, a host and extra clients, 16 checks, all passed
  (results in [DEPLOYMENT.md](DEPLOYMENT.md#verification-11-december-2026) and
  `deliverables/assets/verification/`).
