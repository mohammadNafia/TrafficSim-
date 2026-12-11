// The browser side of the shared live city.
//
// The server owns the simulation and its clock. This client only:
//   * keeps one WebSocket open (and reopens it with back-off after a drop),
//   * applies the newest state it receives (older versions are ignored),
//   * sends intents ("add this vehicle") with an id, retrying the same id after a reconnect
//     so an action is never applied twice.
import { create } from "zustand";
import type { Lang, StateJson } from "../api/types";

export type LiveStatus = "idle" | "connecting" | "online" | "reconnecting" | "offline";

export interface Person {
  id: string;
  name: string;
  role: "host" | "guest";
  joined: number;
}

export interface Room {
  id: string;
  name: string;
  online: number;
  hosts: number;
  playing: boolean;
  speed: number;
  ambient: boolean;
  minute: number;
  version: number;
  limits: { activeMax: number; guestActive: number; guestClosed: number; speeds: number[] };
  uptime: number;
}

export interface FeedItem {
  id: string;
  kind: "vehicle" | "road" | "host" | "system";
  key: string;
  values: Record<string, unknown>;
  who: Person | null;
  vehicle: string | null;
  at: number;
  minute: number;
  text?: Record<Lang, string>;
}

export interface Fresh {
  name: string;
  who: string;
  mine: boolean;
  until: number;
}

interface LiveState {
  status: LiveStatus;
  you: (Person & { client: string }) | null;
  room: Room | null;
  people: Person[];
  feed: FeedItem[];
  state: StateJson | null;
  version: number;
  latency: number | null;
  attempts: number;
  hostConfigured: boolean;
  keyRejected: boolean;
  fresh: Fresh[];
}

export const useLive = create<LiveState>(() => ({
  status: "idle",
  you: null,
  room: null,
  people: [],
  feed: [],
  state: null,
  version: 0,
  latency: null,
  attempts: 0,
  hostConfigured: false,
  keyRejected: false,
  fresh: [],
}));

const CLIENT_KEY = "trafficsim.live.client";
const NAME_KEY = "trafficsim.live.name";
const HOST_KEY = "trafficsim.live.hostKey";

export function clientId(): string {
  let id = localStorage.getItem(CLIENT_KEY);
  if (!id) {
    id = (crypto.randomUUID?.() ?? `${Date.now()}-${Math.random()}`).replace(/[^a-zA-Z0-9-]/g, "").slice(0, 36);
    localStorage.setItem(CLIENT_KEY, id);
  }
  return id;
}

export const savedNickname = () => localStorage.getItem(NAME_KEY) ?? "";
export const hostKey = () => localStorage.getItem(HOST_KEY) ?? "";

/** `?host=KEY` once in the address bar makes this browser the host (the key is kept locally). */
export function captureHostKey() {
  const url = new URL(location.href);
  const key = url.searchParams.get("host");
  if (key === null) return;
  if (key) localStorage.setItem(HOST_KEY, key);
  else localStorage.removeItem(HOST_KEY);
  url.searchParams.delete("host");
  history.replaceState(null, "", url.toString());
}

export interface AckError {
  code: string;
  message: string;
}
type Ack = { ok: true; result: Record<string, unknown>; version: number } | { ok: false; error: AckError };

interface Pending {
  message: Record<string, unknown>;
  resolve: (ack: Ack) => void;
  timer: number;
}

type Listener = (state: StateJson) => void;

class LiveClient {
  private ws: WebSocket | null = null;
  private lang: Lang = "en";
  private wanted = false;
  private retryTimer = 0;
  private pingTimer = 0;
  private pending = new Map<string, Pending>();
  private listeners = new Set<Listener>();
  private firstState: Array<(ok: boolean) => void> = [];
  private seq = 0;

  onState(fn: Listener) {
    this.listeners.add(fn);
    return () => this.listeners.delete(fn);
  }

  /** Open the connection; resolves when the first state arrived (or false after a timeout). */
  connect(lang: Lang, timeoutMs = 8000): Promise<boolean> {
    this.lang = lang;
    this.wanted = true;
    const waiting = new Promise<boolean>((resolve) => {
      if (useLive.getState().status === "online" && useLive.getState().state) return resolve(true);
      const timer = window.setTimeout(() => resolve(false), timeoutMs);
      this.firstState.push((ok) => {
        window.clearTimeout(timer);
        resolve(ok);
      });
    });
    if (!this.ws || this.ws.readyState > WebSocket.OPEN) this.open();
    return waiting;
  }

  disconnect() {
    this.wanted = false;
    window.clearTimeout(this.retryTimer);
    window.clearInterval(this.pingTimer);
    this.ws?.close(1000);
    this.ws = null;
    useLive.setState({ status: "idle", attempts: 0 });
  }

  setLang(lang: Lang) {
    this.lang = lang;
    this.send({ type: "hello", lang });
  }

  setName(name: string) {
    localStorage.setItem(NAME_KEY, name);
    this.send({ type: "hello", name });
  }

  /** Send an intent. Resolves with the server's answer (never rejects). */
  act(action: string, body: Record<string, unknown> = {}): Promise<Ack> {
    const id = `${clientId().slice(0, 8)}-${Date.now().toString(36)}-${(this.seq++).toString(36)}`;
    const message = { type: "action", id, action, ...body };
    return new Promise<Ack>((resolve) => {
      const timer = window.setTimeout(() => {
        this.pending.delete(id);
        resolve({ ok: false, error: { code: "timeout", message: "" } });
      }, 15000);
      this.pending.set(id, { message, resolve, timer });
      this.send(message);
    });
  }

  private send(message: Record<string, unknown>) {
    if (this.ws?.readyState === WebSocket.OPEN) this.ws.send(JSON.stringify(message));
  }

  private url() {
    const proto = location.protocol === "https:" ? "wss:" : "ws:";
    const q = new URLSearchParams({ lang: this.lang, client: clientId(), name: savedNickname() });
    const key = hostKey();
    if (key) q.set("key", key);
    return `${proto}//${location.host}/api/live/ws?${q}`;
  }

  private open() {
    const st = useLive.getState();
    useLive.setState({ status: st.attempts > 0 ? "reconnecting" : "connecting" });
    let ws: WebSocket;
    try {
      ws = new WebSocket(this.url());
    } catch {
      this.scheduleRetry();
      return;
    }
    this.ws = ws;
    ws.onmessage = (e) => this.receive(e.data);
    ws.onclose = (e) => {
      if (this.ws !== ws) return;
      this.ws = null;
      window.clearInterval(this.pingTimer);
      if (e.code === 4403 || e.code === 4429) {
        useLive.setState({ status: "offline" });
        this.firstState.splice(0).forEach((f) => f(false));
        return;
      }
      if (this.wanted) this.scheduleRetry();
    };
    ws.onopen = () => {
      // Resend actions that may not have reached the server: same ids, so never applied twice.
      for (const p of this.pending.values()) ws.send(JSON.stringify(p.message));
      this.pingTimer = window.setInterval(() => this.send({ type: "ping", t: performance.now() }), 5000);
    };
  }

  private scheduleRetry() {
    const attempts = useLive.getState().attempts + 1;
    const delay = Math.min(8000, 500 * 2 ** Math.min(attempts - 1, 4)) * (0.8 + Math.random() * 0.4);
    useLive.setState({ status: attempts > 6 && !navigator.onLine ? "offline" : "reconnecting", attempts });
    window.clearTimeout(this.retryTimer);
    this.retryTimer = window.setTimeout(() => this.wanted && this.open(), delay);
  }

  private applyState(state: StateJson, version: number, room?: Room) {
    const current = useLive.getState();
    // Ignore anything older than what we already show (messages can cross on reconnect).
    if (current.state && current.state.id === state.id && version < current.version && state.lang === current.state.lang) return;
    useLive.setState({ state, version, ...(room ? { room } : {}) });
    for (const fn of this.listeners) fn(state);
  }

  private receive(raw: string) {
    let m: Record<string, unknown>;
    try {
      m = JSON.parse(raw);
    } catch {
      return;
    }
    switch (m.type) {
      case "welcome": {
        useLive.setState({
          status: "online",
          attempts: 0,
          you: m.you as LiveState["you"],
          people: m.people as Person[],
          feed: (m.feed as FeedItem[]).slice(-30),
          hostConfigured: !!m.hostConfigured,
          keyRejected: !!m.keyRejected,
          version: 0,
        });
        if (m.keyRejected) localStorage.removeItem(HOST_KEY);
        this.applyState(m.state as StateJson, m.version as number, m.room as Room);
        this.firstState.splice(0).forEach((f) => f(true));
        break;
      }
      case "state":
        this.applyState(m.state as StateJson, m.version as number, m.room as Room);
        break;
      case "presence":
        useLive.setState({ people: m.people as Person[], room: m.room as Room });
        break;
      case "feed": {
        const item = m.item as FeedItem;
        const st = useLive.getState();
        const fresh = item.kind === "vehicle" && item.vehicle
          ? [...st.fresh.filter((f) => f.until > Date.now()), {
              name: item.vehicle,
              who: item.who?.name ?? "",
              mine: item.who?.id === st.you?.id,
              until: Date.now() + 6000,
            }]
          : st.fresh;
        useLive.setState({ feed: [...st.feed, item].slice(-30), fresh });
        window.dispatchEvent(new CustomEvent("live:feed", { detail: item }));
        break;
      }
      case "ack": {
        const p = this.pending.get(m.id as string);
        if (!p) break;
        window.clearTimeout(p.timer);
        this.pending.delete(m.id as string);
        p.resolve(m.ok ? { ok: true, result: (m.result as Record<string, unknown>) ?? {}, version: m.version as number } : { ok: false, error: m.error as AckError });
        break;
      }
      case "pong":
        if (typeof m.t === "number") useLive.setState({ latency: Math.round(performance.now() - m.t) });
        break;
      case "error":
        if (m.code === "room_full") {
          useLive.setState({ status: "offline" });
          this.wanted = false;
          this.firstState.splice(0).forEach((f) => f(false));
        }
        window.dispatchEvent(new CustomEvent("live:error", { detail: m }));
        break;
    }
  }
}

export const live = new LiveClient();
