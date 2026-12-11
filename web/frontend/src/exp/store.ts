// UI state of the immersive experience (camera, layers, tools, presentation, replay).
// Simulation data itself always comes from the backend through useApp.
import { create } from "zustand";
import type { Pos, ScenarioPayload, StateJson } from "../api/types";
import { useApp } from "../store";

export type Layer = "city" | "heat" | "routes" | "graph" | "dijkstra";
export type Tool = "select" | "add" | "close" | "path";
export type CamView = "perspective" | "iso" | "top";
export type Sheet = "analytics" | "console" | "guide" | "scenarios" | "settings" | "about" | null;

export type CameraCmd =
  | { kind: "view"; view: CamView }
  | { kind: "fit" }
  | { kind: "focus"; pos: [number, number, number]; distance?: number }
  | { kind: "fitPoints"; points: Pos[] }
  | { kind: "zoom"; factor: number }
  | { kind: "cinematic" };

export interface Hover {
  x: number;
  y: number;
  kind: "vehicle" | "crossroad" | "road";
  id: string;
}

const PREFS_KEY = "trafficsim.prefs";
interface Prefs {
  theme: "day" | "night";
  lite: boolean;
  sound: boolean;
  quality: "high" | "balanced";
}
function loadPrefs(): Prefs {
  const base: Prefs = { theme: "day", lite: false, sound: false, quality: "high" };
  try {
    return { ...base, ...JSON.parse(localStorage.getItem(PREFS_KEY) || "{}") };
  } catch {
    return base;
  }
}

export function webglAvailable() {
  try {
    const c = document.createElement("canvas");
    return !!(c.getContext("webgl2") || c.getContext("webgl"));
  } catch {
    return false;
  }
}

interface ExpState extends Prefs {
  intro: boolean;
  layer: Layer;
  tool: Tool;
  camView: CamView;
  camCmd: (CameraCmd & { n: number }) | null;
  follow: string | null;
  sheet: Sheet;
  palette: boolean;
  hover: Hover | null;
  presentation: { active: boolean; step: number };
  scenario: ScenarioPayload | null;
  /** Recorded snapshots of the active world, one per simulated minute (for replay). */
  snapshots: StateJson[];
  replay: StateJson | null;
  dijkstraStep: number;
  dijkstraPlaying: boolean;
  routesChanged: Set<string>;
  webgl: boolean;

  setPref: <K extends keyof Prefs>(key: K, value: Prefs[K]) => void;
  setLayer: (layer: Layer) => void;
  setTool: (tool: Tool) => void;
  camera: (cmd: CameraCmd) => void;
  setFollow: (name: string | null) => void;
  setSheet: (sheet: Sheet) => void;
  setPalette: (open: boolean) => void;
  setHover: (hover: Hover | null) => void;
  setIntro: (intro: boolean) => void;
  setPresentation: (p: Partial<ExpState["presentation"]>) => void;
  setScenario: (s: ScenarioPayload | null) => void;
  setReplay: (s: StateJson | null) => void;
  setDijkstra: (step: number, playing?: boolean) => void;
  setRoutesChanged: (names: Set<string>) => void;
}

let camN = 0;

export const useExp = create<ExpState>((set, get) => ({
  ...loadPrefs(),
  intro: true,
  layer: "city",
  tool: "select",
  camView: "perspective",
  camCmd: null,
  follow: null,
  sheet: null,
  palette: false,
  hover: null,
  presentation: { active: false, step: 0 },
  scenario: null,
  snapshots: [],
  replay: null,
  dijkstraStep: 0,
  dijkstraPlaying: false,
  routesChanged: new Set(),
  webgl: webglAvailable(),

  setPref: (key, value) => {
    set({ [key]: value } as Partial<ExpState>);
    const { theme, lite, sound, quality } = get();
    localStorage.setItem(PREFS_KEY, JSON.stringify({ theme, lite, sound, quality }));
  },
  setLayer: (layer) => {
    set({ layer });
    if (layer === "dijkstra" && get().tool !== "path") set({ tool: "path" });
  },
  setTool: (tool) => {
    set({ tool });
    const app = useApp.getState();
    app.setPick(null);
    if (tool === "add") {
      app.select(null);
      app.setPick(app.addDraft.start ? "destination" : "start");
    }
    if (tool === "path") {
      app.select(null);
      if (get().layer !== "dijkstra" && get().layer !== "graph") set({ layer: "dijkstra" });
      app.setPick(app.pathDraft.from ? "to" : "from");
    }
    if (tool !== "path" && get().layer === "dijkstra") set({ layer: "city" });
  },
  camera: (cmd) => {
    if (cmd.kind === "view") set({ camView: cmd.view });
    set({ camCmd: { ...cmd, n: ++camN } as ExpState["camCmd"], hover: null });
  },
  setFollow: (follow) => set({ follow }),
  setSheet: (sheet) => set({ sheet, palette: false }),
  setPalette: (palette) => set({ palette }),
  setHover: (hover) => set({ hover }),
  setIntro: (intro) => set({ intro }),
  setPresentation: (p) => set({ presentation: { ...get().presentation, ...p } }),
  setScenario: (scenario) => set({ scenario, replay: null, ...(scenario ? {} : { routesChanged: new Set<string>() }) }),
  setReplay: (replay) => set({ replay }),
  setDijkstra: (dijkstraStep, playing) =>
    set({ dijkstraStep, ...(playing === undefined ? {} : { dijkstraPlaying: playing }) }),
  setRoutesChanged: (routesChanged) => set({ routesChanged }),
}));

/** The state shown on stage: a replayed snapshot, a running scenario, or the live world. */
export function useStageSim(): StateJson | null {
  const sim = useApp((s) => s.sim);
  const replay = useExp((s) => s.replay);
  const scenario = useExp((s) => s.scenario);
  return replay ?? scenario?.state ?? sim;
}

// ----- snapshot recording (client-side; the engine itself cannot go back in time) -----------------
const MAX_SNAPSHOTS = 400;
let recordedFor = "";
useApp.subscribe((state, prev) => {
  const sim = state.sim;
  if (!sim || sim === prev.sim) return;
  // Rerouting marks describe one session's vehicles; never carry them into another world.
  if (prev.sim && prev.sim.id !== sim.id && useExp.getState().routesChanged.size) useExp.setState({ routesChanged: new Set() });
  const key = `${sim.id}:${sim.width}x${sim.height}`;
  let list = key === recordedFor ? useExp.getState().snapshots : [];
  recordedFor = key;
  // Time went back (reset, new city of the same size): drop the later recordings.
  if (list.length && sim.minute < list[list.length - 1].minute) list = list.filter((x) => x.minute < sim.minute);
  const last = list[list.length - 1];
  if (last && last.minute === sim.minute) list = [...list.slice(0, -1), sim];
  else list = [...list, sim].slice(-MAX_SNAPSHOTS);
  useExp.setState({ snapshots: list });
});
