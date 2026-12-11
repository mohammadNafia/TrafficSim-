import { create } from "zustand";
import { api, ApiError, type NewCityBody } from "./api/client";
import type {
  Lang,
  MetaJson,
  PathResult,
  Pos,
  RoutePreview,
  SideName,
  StateJson,
} from "./api/types";
import { STRINGS, type StringKey } from "./i18n/strings";
import { live, useLive } from "./live/client";

export type View = "workspace" | "path" | "scenarios" | "analytics" | "console" | "guide";
export type Selection =
  | { type: "crossroad"; pos: Pos }
  | { type: "road"; a: Pos; b: Pos }
  | { type: "vehicle"; name: string }
  | null;
export type PickTarget = "start" | "destination" | "from" | "to" | null;
export type RightTab = "vehicles" | "add" | "city";
/** "live": the shared city every visitor sees (server clock, changes go over the live link).
 *  "user": the visitor's private sandbox (kept across visits).
 *  "demo": an isolated showcase city for Presentation Mode; nothing there touches the others. */
export type World = "live" | "user" | "demo";

export interface Toast {
  id: number;
  tone: "info" | "success" | "error";
  text: string;
  detail?: string[];
}

export interface Confirm {
  title: string;
  body: string;
  confirmLabel: string;
  danger?: boolean;
  onConfirm: () => void | Promise<void>;
}

export const SPEEDS = [0.5, 1, 2, 4, 8] as const;

const LANG_KEY = "trafficsim.lang";
const SID_KEY = "trafficsim.session";

function initialLang(): Lang {
  const saved = localStorage.getItem(LANG_KEY);
  if (saved === "ar" || saved === "en") return saved;
  return navigator.language?.startsWith("ar") ? "ar" : "en";
}

export function translate(lang: Lang, key: StringKey, values?: Record<string, string | number>) {
  let text = STRINGS[lang][key] ?? STRINGS.en[key] ?? key;
  if (values) for (const [k, v] of Object.entries(values)) text = text.replaceAll(`{${k}}`, String(v));
  return text;
}

export const fmtPos = (p: Pos) => `(${p[0]},${p[1]})`;
export const samePos = (a: Pos | null | undefined, b: Pos | null | undefined) =>
  !!a && !!b && a[0] === b[0] && a[1] === b[1];

interface AppState {
  lang: Lang;
  status: "loading" | "ready" | "offline";
  meta: MetaJson | null;
  sid: string | null;
  sim: StateJson | null;
  world: World;
  userSid: string | null;
  demoSid: string | null;
  view: View;
  selection: Selection;
  rightTab: RightTab;
  pick: PickTarget;
  addDraft: { name: string; start: Pos | null; destination: Pos | null; priority: boolean };
  preview: RoutePreview | null;
  pathDraft: { from: Pos | null; to: Pos | null };
  pathResult: PathResult | null;
  playing: boolean;
  speed: number;
  busy: boolean;
  toasts: Toast[];
  confirm: Confirm | null;
  mapCommand: { kind: "fit" | "zoomIn" | "zoomOut"; n: number } | null;

  t: (key: StringKey, values?: Record<string, string | number>) => string;
  boot: (startWorld?: World) => Promise<void>;
  switchWorld: (world: World) => Promise<void>;
  spawnTraffic: (count: number, priorityShare?: number) => Promise<string[]>;
  loadShowcase: () => Promise<boolean>;
  setLang: (lang: Lang) => Promise<void>;
  setView: (view: View) => void;
  select: (selection: Selection) => void;
  setRightTab: (tab: RightTab) => void;
  setPick: (pick: PickTarget) => void;
  pickCrossroad: (pos: Pos) => boolean;
  updateAddDraft: (patch: Partial<AppState["addDraft"]>) => void;
  refreshPreview: () => Promise<void>;
  setPathDraft: (patch: Partial<AppState["pathDraft"]>) => void;
  findPath: () => Promise<void>;
  toast: (tone: Toast["tone"], text: string, detail?: string[]) => void;
  dismissToast: (id: number) => void;
  ask: (confirm: Confirm | null) => void;
  mapDo: (kind: "fit" | "zoomIn" | "zoomOut") => void;
  setPlaying: (playing: boolean) => void;
  setSpeed: (speed: number) => void;

  // Engine actions (each returns true on success)
  call: <T>(fn: (lang: Lang, sid: string) => Promise<T>, apply?: (result: T) => void) => Promise<T | null>;
  tick: (minutes?: number) => Promise<StateJson | null>;
  run: (limit?: number) => Promise<void>;
  addVehicle: () => Promise<boolean>;
  setRoadworks: (a: Pos, b: Pos, closed: boolean) => Promise<boolean>;
  setStreet: (a: Pos, b: Pos, travelTime: number, capacity: number) => Promise<boolean>;
  setLight: (pos: Pos, side: SideName, flow: number, queueCapacity: number) => Promise<boolean>;
  newCity: (body: NewCityBody) => Promise<boolean>;
  reset: () => Promise<boolean>;
}

let toastId = 1;
let previewToken = 0;

export const useApp = create<AppState>((set, get) => ({
  lang: initialLang(),
  status: "loading",
  meta: null,
  sid: null,
  sim: null,
  world: "user",
  userSid: null,
  demoSid: null,
  view: "workspace",
  selection: null,
  rightTab: "vehicles",
  pick: null,
  addDraft: { name: "", start: null, destination: null, priority: false },
  preview: null,
  pathDraft: { from: null, to: null },
  pathResult: null,
  playing: false,
  speed: 2,
  busy: false,
  toasts: [],
  confirm: null,
  mapCommand: null,

  t: (key, values) => translate(get().lang, key, values),

  boot: async (startWorld = "user") => {
    const { lang } = get();
    set({ status: "loading" });
    try {
      const meta = await api.meta(lang);
      let sim: StateJson | null = null;
      const saved = localStorage.getItem(SID_KEY);
      if (saved) {
        try {
          sim = await api.state(lang, saved);
        } catch (e) {
          if (!(e instanceof ApiError) || e.status !== 404) throw e;
        }
      }
      // A first visit starts in a city that is already moving (built through the engine).
      if (!sim) sim = await api.createSession(lang, undefined, "showcase");
      localStorage.setItem(SID_KEY, sim.id);
      set({ meta, userSid: sim.id });
      if (startWorld === "live") {
        if (await live.connect(lang)) {
          const shared = useLive.getState();
          set({ world: "live", sim: shared.state, sid: shared.state!.id, status: "ready", ...liveClock() });
          return;
        }
        get().toast("info", get().t("live.unavailable" as StringKey));
      }
      if (startWorld === "demo") {
        const demo = await api.createSession(lang, undefined, "showcase");
        set({ demoSid: demo.id, world: "demo", sim: demo, sid: demo.id, status: "ready" });
      } else {
        set({ world: "user", sim, sid: sim.id, status: "ready" });
      }
    } catch {
      set({ status: "offline" });
    }
  },

  switchWorld: async (world) => {
    const st = get();
    if (st.world === world && st.sim) return;
    const reset = {
      selection: null,
      preview: null,
      pathResult: null,
      pick: null,
      pathDraft: { from: null, to: null },
      addDraft: { ...st.addDraft, start: null, destination: null },
    } as const;
    if (world === "live") {
      if (!(await live.connect(st.lang))) {
        get().toast("error", get().t("live.unavailable" as StringKey));
        return;
      }
      const shared = useLive.getState().state!;
      set({ world, sid: shared.id, sim: shared, ...liveClock(), ...reset });
      return;
    }
    if (st.world === "live") live.disconnect();
    let sid = world === "user" ? st.userSid : st.demoSid;
    let sim: StateJson | null = null;
    try {
      if (sid) sim = await api.state(st.lang, sid).catch(() => null);
      if (!sim) {
        sim = await api.createSession(st.lang, undefined, "showcase");
        sid = sim.id;
        if (world === "user") localStorage.setItem(SID_KEY, sid);
      }
    } catch {
      get().toast("error", get().t("common.offline"));
      return;
    }
    set({
      world,
      sid,
      sim,
      ...(world === "user" ? { userSid: sid } : { demoSid: sid }),
      selection: null,
      playing: false,
      preview: null,
      pathResult: null,
      pick: null,
      pathDraft: { from: null, to: null },
      addDraft: { ...st.addDraft, start: null, destination: null },
    });
  },

  spawnTraffic: async (count, priorityShare) => {
    if (get().world === "live") return [];
    const result = await get().call((lang, sid) => api.spawn(lang, sid, count, priorityShare));
    if (!result) return [];
    set({ sim: result });
    return result.added;
  },

  loadShowcase: async () => {
    if (get().world === "live") return (await liveAct("reset")) !== null;
    const result = await get().call((lang, sid) => api.showcase(lang, sid));
    if (!result) return false;
    set({ sim: result, selection: null, playing: false, preview: null, pathResult: null });
    return true;
  },

  setLang: async (lang) => {
    localStorage.setItem(LANG_KEY, lang);
    set({ lang });
    live.setLang(lang);
    const { sid, pathDraft, world } = get();
    // Re-render the same simulation in the new language (nothing is reset).
    try {
      const meta = await api.meta(lang);
      set({ meta });
      if (sid && world !== "live") {
        const sim = await api.state(lang, sid);
        set({ sim });
      }
      if (pathDraft.from && pathDraft.to) await get().findPath();
      await get().refreshPreview();
    } catch {
      /* the next action will report the problem */
    }
  },

  setView: (view) => set({ view, pick: null }),
  select: (selection) => set({ selection }),
  setRightTab: (rightTab) => set({ rightTab, pick: null }),
  setPick: (pick) => set({ pick }),

  pickCrossroad: (pos) => {
    let { pick } = get();
    const st = get();
    // In the add-vehicle and shortest-path tools a click always fills the next field.
    if (!pick && st.view === "workspace" && st.rightTab === "add" && !st.selection)
      pick = !st.addDraft.start ? "start" : "destination";
    if (!pick && st.view === "path") pick = !st.pathDraft.from ? "from" : "to";
    if (pick === "start" || pick === "destination") {
      get().updateAddDraft({ [pick]: pos });
      const next = pick === "start" && !get().addDraft.destination ? "destination" : null;
      set({ pick: next });
      void get().refreshPreview();
      return true;
    }
    if (pick === "from" || pick === "to") {
      get().setPathDraft({ [pick]: pos });
      const next = pick === "from" && !get().pathDraft.to ? "to" : null;
      set({ pick: next });
      if (get().pathDraft.from && get().pathDraft.to) void get().findPath();
      return true;
    }
    return false;
  },

  updateAddDraft: (patch) => set({ addDraft: { ...get().addDraft, ...patch } }),

  refreshPreview: async () => {
    const { addDraft, sid, lang } = get();
    if (!sid || !addDraft.start || !addDraft.destination) {
      set({ preview: null });
      return;
    }
    const token = ++previewToken;
    try {
      const preview = await api.routePreview(lang, sid, addDraft.start, addDraft.destination);
      if (token === previewToken) set({ preview });
    } catch {
      if (token === previewToken) set({ preview: null });
    }
  },

  setPathDraft: (patch) => set({ pathDraft: { ...get().pathDraft, ...patch } }),

  findPath: async () => {
    const { pathDraft } = get();
    if (!pathDraft.from || !pathDraft.to) return;
    const from = pathDraft.from;
    const to = pathDraft.to;
    await get().call((lang, sid) => api.path(lang, sid, from, to), (pathResult) => set({ pathResult }));
  },

  toast: (tone, text, detail) => {
    const id = toastId++;
    set({ toasts: [...get().toasts.slice(-3), { id, tone, text, detail }] });
    window.setTimeout(() => get().dismissToast(id), tone === "error" ? 6500 : 4200);
  },
  dismissToast: (id) => set({ toasts: get().toasts.filter((t) => t.id !== id) }),
  ask: (confirm) => set({ confirm }),
  mapDo: (kind) => set({ mapCommand: { kind, n: (get().mapCommand?.n ?? 0) + 1 } }),
  setPlaying: (playing) => {
    if (get().world !== "live") return set({ playing });
    // Only the host moves the shared clock; for guests the controls are disabled.
    if (useLive.getState().you?.role !== "host" || playing === get().playing) return;
    void liveAct("playback", { playing });
  },
  setSpeed: (speed) => {
    if (get().world !== "live") return set({ speed });
    if (useLive.getState().you?.role !== "host") return;
    const allowed = useLive.getState().room?.limits.speeds ?? [];
    void liveAct("playback", { speed: allowed.includes(speed) ? speed : allowed[allowed.length - 1] ?? 1 });
  },

  call: async (fn, apply) => {
    const { sid, lang } = get();
    if (!sid) return null;
    try {
      const result = await fn(lang, sid);
      apply?.(result);
      return result;
    } catch (e) {
      if (e instanceof ApiError && e.code === "session_missing") {
        const sim = await api.createSession(lang, undefined, "showcase");
        if (get().world === "user") {
          localStorage.setItem(SID_KEY, sim.id);
          set({ userSid: sim.id });
        } else set({ demoSid: sim.id });
        set({ sim, sid: sim.id, selection: null, playing: false });
        get().toast("info", get().t("common.sessionLost"));
      } else if (e instanceof ApiError && e.status === 0) {
        set({ playing: false });
        get().toast("error", get().t("common.offline"));
      } else if (e instanceof ApiError) {
        get().toast("error", e.message);
      }
      return null;
    }
  },

  tick: async (minutes = 1) => {
    if (get().world === "live") {
      await liveAct("step", { minutes });
      return useLive.getState().state;
    }
    const result = await get().call((lang, sid) => api.tick(lang, sid, minutes));
    if (result) set({ sim: result });
    return result;
  },

  run: async (limit) => {
    if (get().world === "live") {
      get().toast("info", get().t("live.noRun" as StringKey));
      return;
    }
    const sim = get().sim;
    if (sim && sim.summary.active === 0) {
      get().toast("info", get().t("play.noVehiclesRun"));
      return;
    }
    set({ busy: true, playing: false });
    const result = await get().call((lang, sid) => api.run(lang, sid, limit));
    set({ busy: false });
    if (result) {
      set({ sim: result });
      if (result.run) get().toast(result.run.allArrived ? "success" : "info", result.run.text);
    }
  },

  addVehicle: async () => {
    const { addDraft, t } = get();
    const name = addDraft.name.trim();
    if (!name) {
      get().toast("error", t("add.nameRequired"));
      return false;
    }
    if (!addDraft.start || !addDraft.destination) {
      get().toast("error", t("add.chooseBoth"));
      return false;
    }
    const body = { name, start: addDraft.start, destination: addDraft.destination, priority: addDraft.priority };
    if (get().world === "live") {
      const result = await liveAct("add_vehicle", body);
      if (!result) return false;
      const added = String(result.name ?? name);
      get().toast("success", t("add.added", { name: added }));
      set({ addDraft: { ...get().addDraft, name: "" } });
      void get().refreshPreview();
      return true;
    }
    const result = await get().call((lang, sid) => api.addVehicle(lang, sid, body));
    if (!result) return false;
    set({ sim: result });
    get().toast("success", t("add.added", { name }));
    set({ addDraft: { ...addDraft, name: "" } });
    void get().refreshPreview();
    return true;
  },

  setRoadworks: async (a, b, closed) => {
    if (get().world === "live") {
      const result = await liveAct("roadworks", { a, b, closed });
      if (!result) return false;
      const changes = (result.changes as string[] | undefined) ?? [];
      get().toast("success", get().t((closed ? "live.closed" : "live.opened") as StringKey, { a: fmtPos(a), b: fmtPos(b) }), changes.length ? changes : undefined);
      void get().refreshPreview();
      if (get().pathResult) void get().findPath();
      return true;
    }
    const result = await get().call((lang, sid) => api.roadworks(lang, sid, a, b, closed));
    if (!result) return false;
    set({ sim: result });
    const last = [...result.events].reverse().find((e) => e.kind === "road_closed" || e.kind === "road_opened");
    get().toast("success", last?.text ?? "", result.changes?.length ? result.changes : undefined);
    void get().refreshPreview();
    if (get().pathResult) void get().findPath();
    return true;
  },

  setStreet: async (a, b, travelTime, capacity) => {
    if (get().world === "live") {
      const ok = (await liveAct("street", { a, b, travelTime, capacity })) !== null;
      if (ok) get().toast("success", get().t("insp.streetSaved"));
      return ok;
    }
    const result = await get().call((lang, sid) => api.street(lang, sid, a, b, travelTime, capacity));
    if (!result) return false;
    set({ sim: result });
    get().toast("success", get().t("insp.streetSaved"), result.changes?.length ? result.changes : undefined);
    void get().refreshPreview();
    if (get().pathResult) void get().findPath();
    return true;
  },

  setLight: async (pos, side, flow, queueCapacity) => {
    if (get().world === "live") {
      const ok = (await liveAct("light", { position: pos, side, flow, queueCapacity })) !== null;
      if (ok) get().toast("success", get().t("insp.saved"));
      return ok;
    }
    const result = await get().call((lang, sid) => api.light(lang, sid, pos, side, flow, queueCapacity));
    if (!result) return false;
    set({ sim: result });
    get().toast("success", get().t("insp.saved"));
    return true;
  },

  newCity: async (body) => {
    if (get().world === "live") {
      const ok = (await liveAct("new_city", { width: body.width, height: body.height })) !== null;
      if (ok) {
        set({ selection: null, preview: null, pathResult: null, pathDraft: { from: null, to: null } });
        get().mapDo("fit");
      }
      return ok;
    }
    const result = await get().call((lang, sid) => api.newCity(lang, sid, body));
    if (!result) return false;
    set({
      sim: result,
      selection: null,
      playing: false,
      preview: null,
      pathResult: null,
      pathDraft: { from: null, to: null },
      addDraft: { ...get().addDraft, start: null, destination: null },
    });
    get().toast("success", get().t("city.created", { w: body.width, h: body.height }));
    get().mapDo("fit");
    return true;
  },

  reset: async () => {
    if (get().world === "live") {
      const ok = (await liveAct("reset")) !== null;
      if (ok) set({ selection: null, preview: null, pathResult: null });
      return ok;
    }
    const result = await get().call((lang, sid) => api.reset(lang, sid));
    if (!result) return false;
    set({ sim: result, selection: null, playing: false, preview: null, pathResult: null });
    get().toast("success", get().t("city.resetDone"));
    return true;
  },
}));

/** The live city's clock is the server's: mirror it for the timeline (read-only for guests). */
function liveClock() {
  const room = useLive.getState().room;
  return { playing: room?.playing ?? true, speed: room?.speed ?? 1 };
}

/** Send an intent to the live city; on refusal show the server's reason and return null. */
export async function liveAct(action: string, body: Record<string, unknown> = {}) {
  const ack = await live.act(action, body);
  if (ack.ok) return ack.result;
  const app = useApp.getState();
  const message = ack.error.code === "timeout" ? app.t("live.timeout" as StringKey) : ack.error.message;
  app.toast("error", message);
  return null;
}

// Every state the server broadcasts becomes the stage while the live city is shown.
live.onState((state) => {
  const app = useApp.getState();
  if (app.world !== "live") return;
  useApp.setState({ sim: state, sid: state.id, ...liveClock() });
});
useLive.subscribe((st, prev) => {
  if (st.room !== prev.room && useApp.getState().world === "live") useApp.setState(liveClock());
});
