// The immersive shell: the city fills the screen and the interface floats around it.
import { Component, lazy, Suspense, useEffect, useMemo, useRef, type ReactNode } from "react";
import { AnimatePresence, motion } from "motion/react";
import { WifiOff } from "lucide-react";
import type { StateJson } from "../api/types";
import { usePlayback } from "../components/Playback";
import { ConfirmDialog, Toasts, cx } from "../components/ui";
import { CityMap, type MapSelection } from "../map/CityMap";
import { vehicleHighlight } from "../views/WorkspaceView";
import { useApp } from "../store";
import { useT } from "../i18n/exp";
import { clickCrossroad, clickRoad, clickVehicle, stageReadOnly } from "./actions";
import { ContextPanel, useDijkstraPlayer } from "./Cards";
import { GraphView } from "./GraphView";
import { HoverTip, Legend, MobileLayers, Stories, Timeline, ToolRail, TopBar } from "./Hud";
import { InviteSheet, LiveDrawer, LiveNotices, useLiveUi } from "./LivePanel";
import { captureHostKey } from "../live/client";
import { Intro } from "./Intro";
import { Palette } from "./Palette";
import { Presentation, usePresentationLauncher } from "./Presentation";
import { Sheets } from "./Sheets";
import { useExp, useStageSim, type Layer, type Tool } from "./store";

const CityScene = lazy(() => import("../three/CityScene").then((m) => ({ default: m.CityScene })));

class SceneBoundary extends Component<{ children: ReactNode; onError: () => void }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  componentDidCatch() {
    this.props.onError();
  }
  render() {
    return this.state.failed ? null : this.props.children;
  }
}

function useDocumentLang() {
  const lang = useApp((s) => s.lang);
  useEffect(() => {
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
    document.title = lang === "ar" ? "TrafficSim — مدينة حية" : "TrafficSim — a living traffic city";
  }, [lang]);
}

/** Keep the demo city lively: when it empties, ask the engine for more vehicles. */
function useAmbientDemo() {
  const sim = useApp((s) => s.sim);
  const world = useApp((s) => s.world);
  const playing = useApp((s) => s.playing);
  const presenting = useExp((s) => s.presentation.active);
  const step = useExp((s) => s.presentation.step);
  const busy = useRef(false);
  useEffect(() => {
    if (world !== "demo" || !playing || !sim || busy.current) return;
    if (presenting && step >= 6) return; // keep the final results honest
    if (sim.summary.active >= 12) return;
    busy.current = true;
    void useApp
      .getState()
      .spawnTraffic(8)
      .finally(() => (busy.current = false));
  }, [sim, world, playing, presenting, step]);
}

function useKeys() {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const exp = useExp.getState();
      const app = useApp.getState();
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        exp.setPalette(!exp.palette);
        return;
      }
      const target = e.target as HTMLElement;
      if (target.closest("input, textarea, select, [contenteditable=true]")) return;
      if (e.metaKey || e.ctrlKey || e.altKey) return;
      if (exp.intro || exp.palette || exp.sheet || exp.presentation.active || app.confirm) return;
      if (e.shiftKey && e.key.toLowerCase() === "p") {
        window.dispatchEvent(new CustomEvent("exp:present"));
        return;
      }
      const readOnly = stageReadOnly();
      const tools: Record<string, Tool> = { v: "select", a: "add", r: "close", p: "path" };
      const layers: Record<string, Layer> = { "1": "city", "2": "heat", "3": "routes", "4": "graph", "5": "dijkstra" };
      const k = e.key.toLowerCase();
      if (e.code === "Space") {
        if (target.closest("button")) return;
        e.preventDefault();
        if (exp.scenario) return;
        if (exp.replay) exp.setReplay(null);
        app.setPlaying(!app.playing);
      } else if (e.key === "ArrowRight" || e.key === ".") {
        if (!app.playing && !exp.scenario && !exp.replay) {
          e.preventDefault();
          void app.tick(1);
        }
      } else if (tools[k] && !e.shiftKey) {
        if (readOnly && tools[k] !== "select") return;
        exp.setTool(tools[k]);
      } else if (layers[k]) {
        exp.setLayer(layers[k]);
      } else if (k === "f") {
        exp.camera({ kind: "fit" });
      } else if (e.key === "+" || e.key === "=") {
        exp.camera({ kind: "zoom", factor: 0.75 });
      } else if (e.key === "-") {
        exp.camera({ kind: "zoom", factor: 1.33 });
      } else if (e.key === "Escape") {
        if (exp.follow) exp.setFollow(null);
        else if (app.selection) app.select(null);
        else if (exp.tool !== "select") exp.setTool("select");
        else if (exp.replay) exp.setReplay(null);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);
}

function LiteMap({ sim }: { sim: StateJson }) {
  const lang = useApp((s) => s.lang);
  const selection = useApp((s) => s.selection);
  const tool = useExp((s) => s.tool);
  const layer = useExp((s) => s.layer);
  const draft = useApp((s) => s.addDraft);
  const preview = useApp((s) => s.preview);
  const pathResult = useApp((s) => s.pathResult);
  const pathDraft = useApp((s) => s.pathDraft);
  const playing = useApp((s) => s.playing);
  const speed = useApp((s) => s.speed);
  const highlight = useMemo(() => {
    if (tool === "add") return { start: draft.start, destination: draft.destination, preview: preview?.path };
    if (tool === "path") return { start: pathDraft.from, destination: pathDraft.to, path: pathResult?.found ? pathResult.path : undefined };
    if (selection?.type === "vehicle") {
      const v = sim.vehicles.find((x) => x.name === selection.name);
      return v ? vehicleHighlight(v) : undefined;
    }
    return undefined;
  }, [tool, draft, preview, pathDraft, pathResult, selection, sim.vehicles]);
  const onSelect = (s: MapSelection) => {
    if (!s) useApp.getState().select(null);
    else if (s.type === "crossroad") clickCrossroad(s.pos);
    else if (s.type === "road") void clickRoad(s.a, s.b);
    else clickVehicle(s.name);
  };
  return (
    <div className="absolute inset-0 bg-canvas pb-24 pe-0 ps-16 pt-20 md:ps-20">
      <CityMap
        sim={sim}
        lang={lang}
        selection={selection}
        onSelect={onSelect}
        highlight={highlight}
        heat={layer === "heat"}
        labels
        animSeconds={playing ? Math.min(0.85 / speed, 0.75) : 0.55}
        interactiveRoads={tool === "select" || tool === "close"}
      />
    </div>
  );
}

export default function ExperienceApp() {
  const t = useT();
  const status = useApp((s) => s.status);
  const boot = useApp((s) => s.boot);
  const sim = useStageSim();
  const playing = useApp((s) => s.playing);
  const speed = useApp((s) => s.speed);
  const pathResult = useApp((s) => s.pathResult);
  const intro = useExp((s) => s.intro);
  const presenting = useExp((s) => s.presentation.active);
  const layer = useExp((s) => s.layer);
  const lite = useExp((s) => s.lite);
  const webgl = useExp((s) => s.webgl);
  const theme = useExp((s) => s.theme);
  const scenario = useExp((s) => s.scenario);
  const replay = useExp((s) => s.replay);
  const readOnly = !!scenario || !!replay;

  useDocumentLang();
  usePlayback();
  useAmbientDemo();
  useKeys();
  useDijkstraPlayer();
  usePresentationLauncher();

  useEffect(() => {
    // Default: the shared live city (behind the intro, then to explore).
    // ?join (the QR code) goes straight in; ?skip too; ?sandbox opens the private city.
    captureHostKey();
    const q = new URLSearchParams(location.search);
    const join = q.has("join");
    const sandbox = q.has("sandbox");
    if (join || q.has("skip") || sandbox) useExp.getState().setIntro(false);
    void boot(sandbox ? "user" : "live").then(() => {
      if (join && useApp.getState().world === "live") useLiveUi.setState({ open: true });
    });
  }, [boot]);

  // While a scenario or replay is on stage, only inspection is possible.
  useEffect(() => {
    if (readOnly && useExp.getState().tool !== "select") useExp.getState().setTool("select");
  }, [readOnly]);

  const flat = lite || !webgl;
  const duration = playing ? Math.min(0.9, 0.92 / speed) : 0.6;
  const chrome = !intro && !presenting;

  return (
    <div className={cx("fixed inset-0 overflow-hidden", theme === "night" ? "bg-[#0B1020]" : "bg-canvas")} data-theme={theme}>
      {/* the city */}
      <main className="absolute inset-0" aria-label={t("x.layer.city")}>
        {status === "ready" && sim && (
          <>
            {!flat && (
              <SceneBoundary
                onError={() => {
                  useExp.setState({ webgl: false });
                  useApp.getState().toast("info", t("x.webgl.lost"));
                }}
              >
                <Suspense fallback={<Loader />}>
                  <CityScene sim={sim} duration={duration} pathResult={pathResult} />
                </Suspense>
              </SceneBoundary>
            )}
            {flat && layer !== "graph" && <LiteMap sim={sim} />}
            <AnimatePresence>
              {layer === "graph" && (
                <motion.div className="absolute inset-0" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.3 }}>
                  <GraphView sim={sim} pathResult={pathResult} />
                </motion.div>
              )}
            </AnimatePresence>
          </>
        )}
        {status === "loading" && <Loader />}
        {status === "offline" && (
          <div className="flex h-full items-center justify-center p-6">
            <div className="card max-w-[440px] p-8 text-center">
              <div className="mx-auto mb-4 flex size-12 items-center justify-center rounded-full bg-stop-tint text-stop">
                <WifiOff className="size-5" />
              </div>
              <p className="text-[14px] leading-relaxed text-ink-2">{t("common.offline")}</p>
              <button className="mt-5 h-10 rounded-full bg-ink px-5 text-[14px] font-medium text-white" onClick={() => void boot("live")}>
                {t("common.retry")}
              </button>
            </div>
          </div>
        )}
      </main>

      <AnimatePresence>{status === "ready" && <Intro key="intro" />}</AnimatePresence>

      {status === "ready" && sim && (
        <>
          <AnimatePresence>
            {chrome && (
              <motion.div key="chrome" className="pointer-events-none absolute inset-0" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.35 }}>
                <TopBar />
                <ToolRail readOnly={readOnly} />
                <div className="pointer-events-none absolute inset-x-0 top-[76px] z-30 flex justify-center px-3 md:top-[84px]">
                  <div className="flex flex-col items-center gap-2">
                    <LiveNotices />
                    <Stories />
                  </div>
                </div>
                <LiveDrawer />
                <div className="pointer-events-none absolute bottom-4 start-4 z-20 hidden xl:block">
                  <Legend />
                </div>
                <div className="pointer-events-none absolute inset-x-3 bottom-3 z-30 flex flex-col items-center gap-2 md:bottom-4">
                  <MobileLayers />
                  {!scenario && <Timeline />}
                </div>
              </motion.div>
            )}
          </AnimatePresence>
          {!intro && (
            <div
              className={cx(
                "pointer-events-none absolute z-30 flex items-start justify-end",
                "inset-x-3 bottom-[120px] top-auto max-h-[46dvh] md:inset-x-auto md:bottom-[92px] md:end-4 md:top-[84px] md:max-h-none",
                scenario && "md:bottom-4",
                presenting && "md:top-4",
              )}
            >
              <ContextPanel stage={sim} readOnly={readOnly} />
            </div>
          )}
          <HoverTip sim={sim} />
          <Presentation />
          <Palette sim={sim} />
          <Sheets sim={sim} />
          <InviteSheet />
        </>
      )}
      <Toasts />
      <ConfirmDialog />
    </div>
  );
}

function Loader() {
  const t = useT();
  return (
    <div className="absolute inset-0 flex flex-col items-center justify-center gap-4" aria-busy="true">
      <svg viewBox="0 0 64 64" className="size-14" aria-hidden>
        {[0, 1, 2].map((i) => (
          <rect key={i} x={10 + i * 16} y={20} width={12} height={24} rx={2} fill="#0B1020" opacity={0.15}>
            <animate attributeName="opacity" values="0.15;0.9;0.15" dur="1.2s" begin={`${i * 0.2}s`} repeatCount="indefinite" />
          </rect>
        ))}
      </svg>
      <p className="text-[13px] text-ink-2">{t("x.loading")}</p>
    </div>
  );
}
