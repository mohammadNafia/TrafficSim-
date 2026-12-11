"""Multi-client test of the live city at a real URL. Usage: python prodtest.py https://host keyfile out.json"""
import asyncio, json, sys, time, statistics, urllib.request
import websockets

BASE = sys.argv[1].rstrip("/")
WS = BASE.replace("https://", "wss://").replace("http://", "ws://") + "/api/live/ws"
KEY = open(sys.argv[2]).read().strip()
OUT = sys.argv[3]
N = 8
RUN = str(int(time.time()))[-5:]
results = {"url": BASE, "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "checks": []}


def check(label, ok, **info):
    results["checks"].append({"name": label, "ok": bool(ok), **info})
    print(("PASS " if ok else "FAIL ") + label, json.dumps(info, ensure_ascii=False)[:300])


class Client:
    def __init__(self, cid, name, key=None, lang="en", origin=None):
        self.cid, self.name, self.key, self.lang, self.origin = cid, name, key, lang, origin
        self.inbox = []
        self.seen_vehicles = {}
        self.version = 0

    async def open(self):
        url = f"{WS}?lang={self.lang}&client={self.cid}&name={self.name}" + (f"&key={self.key}" if self.key else "")
        headers = {"Origin": self.origin} if self.origin else None
        t0 = time.perf_counter()
        self.ws = await websockets.connect(url, additional_headers=headers, max_size=2**22)
        while True:
            m = json.loads(await self.ws.recv())
            if m["type"] == "welcome":
                self.welcome = m
                self.version = m["version"]
                self.join_ms = (time.perf_counter() - t0) * 1000
                self.welcome_bytes = len(json.dumps(m))
                break
        self.reader = asyncio.create_task(self._read())
        return self

    async def _read(self):
        try:
            async for raw in self.ws:
                m = json.loads(raw)
                m["_t"] = time.perf_counter()
                self.inbox.append(m)
                if m["type"] == "state":
                    self.version = max(self.version, m["version"])
                    for v in m["state"]["vehicles"]:
                        self.seen_vehicles.setdefault(v["name"], m["_t"])
        except websockets.ConnectionClosed:
            pass

    async def act(self, action_id, action, **body):
        start = time.perf_counter()
        await self.ws.send(json.dumps({"type": "action", "id": action_id, "action": action, **body}))
        for _ in range(300):
            for m in self.inbox:
                if m["type"] == "ack" and m["id"] == action_id and m["_t"] >= start:
                    return m, (m["_t"] - start) * 1000
            await asyncio.sleep(0.02)
        raise TimeoutError(action)

    async def close(self):
        await self.ws.close()
        self.reader.cancel()


async def main():
    # 1. many people join at once
    clients = await asyncio.gather(*[Client(f"prodtest-{i}", f"Tester{i}").open() for i in range(N)])
    joins = [c.join_ms for c in clients]
    await asyncio.sleep(1.5)
    online = max(m["room"]["online"] for c in clients for m in c.inbox if m["type"] == "presence") if clients[0].inbox else 0
    check("concurrent_join", len(clients) == N and online >= N, clients=N, online_seen=online,
          join_ms_median=round(statistics.median(joins)), join_ms_max=round(max(joins)),
          welcome_kb=round(clients[0].welcome_bytes / 1024, 1))

    # 2. one adds a vehicle; all others see it
    a = clients[0]
    ack, ms = await a.act(RUN + "-pt-add-1", "add_vehicle", start=[0, 0], destination=[6, 4])
    name = ack.get("result", {}).get("name")
    t_sent = ack["_t"] - ms / 1000
    await asyncio.sleep(2)
    lat = [(c.seen_vehicles[name] - t_sent) * 1000 for c in clients[1:] if name in c.seen_vehicles]
    check("add_vehicle_ack", ack["ok"], name=name, ack_ms=round(ms))
    check("all_clients_see_vehicle", len(lat) == N - 1, seen_by=len(lat), of=N - 1,
          latency_ms_median=round(statistics.median(lat)) if lat else None,
          latency_ms_max=round(max(lat)) if lat else None)
    feed_seen = sum(1 for c in clients[1:] if any(m["type"] == "feed" and name in json.dumps(m, ensure_ascii=False) for m in c.inbox))
    check("feed_item_broadcast", feed_seen == N - 1, seen_by=feed_seen)

    # 3. duplicate action id: same answer, not applied twice
    ack2, _ = await a.act(RUN + "-pt-add-1", "add_vehicle", start=[0, 0], destination=[6, 4])
    check("duplicate_ignored", ack2.get("result") == ack.get("result"), first=ack.get("result"), retry=ack2.get("result"))

    # 4. guest host-only action refused; invalid input refused; rate limit
    r, _ = await clients[1].act(RUN + "-pt-reset", "reset")
    check("guest_reset_refused", not r["ok"] and r["error"]["code"] == "not_host", error=r.get("error", {}).get("code"))
    r, _ = await clients[2].act(RUN + "-pt-bad", "add_vehicle", start=[99, 99], destination=[0, 0])
    check("invalid_position_refused", not r["ok"], error=r.get("error", {}).get("code"))
    r1, _ = await clients[3].act(RUN + "-pt-r1", "add_vehicle", start=[1, 1], destination=[5, 3])
    r2, _ = await clients[3].act(RUN + "-pt-r2", "add_vehicle", start=[1, 1], destination=[5, 3])
    check("guest_rate_limit", r1["ok"] and not r2["ok"] and r2["error"]["code"] == "slow_down",
          second=r2.get("error", {}).get("code"))

    # 5. host key
    host = await Client("prodtest-host", "Host", key=KEY).open()
    check("host_key_accepted", host.welcome["you"].get("role") == "host", role=host.welcome["you"].get("role"))
    v0 = host.version
    r, ms = await host.act(RUN + "-pt-step", "step")
    await asyncio.sleep(1)
    check("host_step", r["ok"] and clients[4].version > v0, ack_ms=round(ms), version_before=v0, version_after=clients[4].version)
    bad = await Client("prodtest-badkey", "Wrong", key="not-the-key").open()
    check("wrong_key_rejected", bad.welcome["you"].get("role") != "host" and bad.welcome.get("keyRejected") is True)
    await bad.close()

    # 6. same-site browser origin accepted, foreign origin refused
    good = await Client("prodtest-origin", "Origin", origin=BASE).open()
    check("same_origin_accepted", True)
    await good.close()
    try:
        await Client("prodtest-evil", "Evil", origin="https://evil.example").open()
        check("foreign_origin_refused", False)
    except Exception as e:
        check("foreign_origin_refused", True, detail=type(e).__name__ + ": " + str(e)[:80])

    # 7. reconnect after a drop: fresh welcome with current (newer) state
    before = clients[5].version
    await clients[5].close()
    await asyncio.sleep(2)
    again = await Client("prodtest-5", "Tester5").open()
    check("reconnect_gets_current_state", again.version >= before, version_before_drop=before,
          version_on_rejoin=again.version, join_ms=round(again.join_ms))
    await again.close()

    # 8. Arabic client gets Arabic text
    ar = await Client("prodtest-ar", "Arabic", lang="ar").open()
    r, _ = await ar.act(RUN + "-pt-ar", "reset")
    check("arabic_messages", any("؀" <= ch <= "ۿ" for ch in r["error"]["message"]), message=r["error"]["message"])
    await ar.close()

    # 9. clock keeps ticking: count states over 5 s
    c = clients[6]
    n0 = sum(1 for m in c.inbox if m["type"] == "state")
    await asyncio.sleep(5)
    n1 = sum(1 for m in c.inbox if m["type"] == "state")
    sizes = [len(json.dumps(m)) for m in c.inbox if m["type"] == "state"][-5:]
    check("server_clock_broadcasts", n1 - n0 >= 3, states_in_5s=n1 - n0,
          state_kb_avg=round(sum(sizes) / len(sizes) / 1024, 1) if sizes else None)

    room = json.loads(urllib.request.urlopen(BASE + "/api/live").read())
    results["room_after"] = {k: room[k] for k in ("online", "minute", "version", "uptime")}
    for x in clients[:5] + clients[6:] + [host]:
        await x.close()
    results["passed"] = sum(c["ok"] for c in results["checks"])
    results["total"] = len(results["checks"])
    print(f"{results['passed']}/{results['total']} passed")
    json.dump(results, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

asyncio.run(main())
