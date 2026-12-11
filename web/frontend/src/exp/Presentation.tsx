// Presentation Mode: a guided ~2½-minute sequence on the isolated demo city. Every step performs
// real engine operations (spawn, add a priority vehicle, roadworks, Dijkstra) through the
// backend; captions only describe what the engine returned. The presenter can pause, step back
// and forth, or interact with the city at any time.
import { useCallback, useEffect, useRef, useState } from "react";
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import { ArrowLeft, ArrowRight, Pause, Play, X } from "lucide-react";
import { api } from "../api/client";
import type { Pos, StateJson } from "../api/types";
import { cx } from "../components/ui";
import { fmtPos, useApp } from "../store";
import { useT, type AnyKey } from "../i18n/exp";
import { markRerouted } from "./actions";
import { useExp } from "./store";
import { sfx } from "./sound";

const STEPS = 8;
const STEP_SECONDS = 18;
const CELL = 10;

type Facts = Record<string, string | number>;

function busiestOpenRoad(sim: StateJson): [Pos, Pos] | null {
  let best: { a: Pos; b: Pos; load: number } | null = null;
  for (const s of sim.streets) {
    if (s.closed) continue;
    const inner = s.from[0] > 0 && s.from[1] > 0 && s.to[0] > 0 && s.to[1] > 0 && s.from[0] < sim.width - 1 && s.to[0] < sim.width - 1;
    const score = s.load + (inner ? 0.5 : 0);
    if (!best || score > best.load) best = { a: s.from, b: s.to, load: score };
  }
  return best ? [best.a, best.b] : null;
}

export function usePresentationLauncher() {
  const start = useCallback(async () => {
    const e = useExp.getState();
    const app = useApp.getState();
    e.setScenario(null);
    e.setReplay(null);
    e.setSheet(null);
    e.setPalette(false);
    e.setIntro(false);
    app.select(null);
    await app.switchWorld("demo");
    // A fresh showcase city every time, built by the engine.
    await useApp.getState().loadShowcase();
    useExp.setState({ tool: "select", layer: "city", follow: null, routesChanged: new Set() });
    useApp.getState().setSpeed(2);
    useApp.getState().setPlaying(true);
    e.setPresentation({ active: true, step: 0 });
  }, []);
  useEffect(() => {
    const on = () => void start();
    window.addEventListener("exp:present", on);
    return () => window.removeEventListener("exp:present", on);
  }, [start]);
  return start;
}

export function Presentation() {
  const t = useT();
  const pres = useExp((s) => s.presentation);
  const setPresentation = useExp((s) => s.setPresentation);
  const sim = useApp((s) => s.sim);
  const meta = useApp((s) => s.meta);
  const reduced = useReducedMotion();
  const [paused, setPaused] = useState(false);
  const [facts, setFacts] = useState<Record<number, Facts>>({});
  const done = useRef(new Set<number>());
  const [elapsed, setElapsed] = useState(0);
  const step = pres.step;

  const exit = useCallback(async () => {
    setPresentation({ active: false, step: 0 });
    done.current.clear();
    setFacts({});
    useApp.getState().setPlaying(false);
    useExp.setState({ follow: null, layer: "city", tool: "select" });
    useApp.getState().select(null);
    await useApp.getState().switchWorld("live");
    if (useApp.getState().world !== "live") await useApp.getState().switchWorld("user");
    useExp.getState().camera({ kind: "fit" });
  }, [setPresentation]);

  const go = useCallback(
    (n: number) => {
      const next = Math.max(0, Math.min(STEPS - 1, n));
      setElapsed(0);
      setPresentation({ step: next });
      sfx.step();
    },
    [setPresentation],
  );

  // Perform the step's engine operations once, then (every time) set up its view.
  useEffect(() => {
    if (!pres.active) return;
    let cancelled = false;
    const app = useApp.getState;
    const e = useExp.getState;
    const run = async () => {
      const s = app().sim;
      if (!s) return;
      const w = s.width;
      const h = s.height;
      const first = !done.current.has(step);
      done.current.add(step);
      const record = (f: Facts) => setFacts((prev) => ({ ...prev, [step]: f }));
      app().select(null);
      e().setFollow(null);
      useExp.setState({ tool: "select" });
      // Slow the engine while the ambulance story plays so it is still driving
      // when its road closes; every other step runs at the showcase pace.
      app().setSpeed(step === 3 || step === 4 ? 0.5 : 2);
      switch (step) {
        case 0:
          useExp.setState({ layer: "city" });
          if (!paused) app().setPlaying(true);
          e().camera({ kind: "cinematic" });
          break;
        case 1: {
          useExp.setState({ layer: "city" });
          const c: Pos = [Math.floor(w / 2), Math.floor(h / 2)];
          app().select({ type: "crossroad", pos: c });
          e().camera({ kind: "focus", pos: [c[0] * CELL, 0, c[1] * CELL], distance: 48 });
          break;
        }
        case 2: {
          if (first) {
            const added = await app().spawnTraffic(8, 0);
            record({ n: added.length });
          }
          useExp.setState({ layer: "routes" });
          e().camera({ kind: "view", view: "perspective" });
          break;
        }
        case 3: {
          if (first) {
            const cur = app().sim!;
            const taken = new Set(cur.vehicles.map((v) => v.name));
            let n = 1;
            while (taken.has(`Amb${n}`)) n++;
            const name = `Amb${n}`;
            const body = { name, start: [0, h - 1] as Pos, destination: [w - 1, 0] as Pos, priority: true };
            const result = await app().call((lang, sid) => api.addVehicle(lang, sid, body));
            if (result) useApp.setState({ sim: result });
            record({ name });
            sfx.siren();
          }
          const name = String((facts[3] ?? {}).name ?? [...(app().sim?.vehicles ?? [])].reverse().find((v) => v.priority && !v.arrived)?.name ?? "");
          useExp.setState({ layer: "city" });
          if (name) {
            app().select({ type: "vehicle", name });
            e().setFollow(name);
          }
          break;
        }
        case 4: {
          if (first) {
            const cur = app().sim!;
            const amb = [...cur.vehicles].reverse().find((v) => v.priority && !v.arrived && v.plannedPath.length >= 2);
            let road: [Pos, Pos] | null = null;
            if (amb) road = [amb.plannedPath[0], amb.plannedPath[1]];
            road ??= busiestOpenRoad(cur);
            if (road) {
              const before = app().sim;
              const ok = await app().setRoadworks(road[0], road[1], true);
              if (ok) {
                markRerouted(before);
                sfx.close();
              }
              record({ road: `${fmtPos(road[0])} ↔ ${fmtPos(road[1])}`, ax: road[0][0], ay: road[0][1], bx: road[1][0], by: road[1][1] });
            }
          }
          const f = facts[4];
          useExp.setState({ layer: "city" });
          const road = f
            ? ([[Number(f.ax), Number(f.ay)], [Number(f.bx), Number(f.by)]] as [Pos, Pos])
            : app().sim?.streets.find((x) => x.closed)
              ? ([app().sim!.streets.find((x) => x.closed)!.from, app().sim!.streets.find((x) => x.closed)!.to] as [Pos, Pos])
              : null;
          if (road) {
            app().select({ type: "road", a: road[0], b: road[1] });
            e().camera({ kind: "focus", pos: [((road[0][0] + road[1][0]) / 2) * CELL, 0, ((road[0][1] + road[1][1]) / 2) * CELL], distance: 30 });
          }
          break;
        }
        case 5:
          useExp.setState({ layer: "routes" });
          e().camera({ kind: "fit" });
          break;
        case 6: {
          app().setPlaying(false);
          const from: Pos = [0, 0];
          const to: Pos = [w - 1, h - 1];
          if (first || !app().pathResult) {
            app().setPathDraft({ from, to });
            await app().findPath();
          }
          useExp.setState({ layer: "dijkstra", tool: "path" });
          useApp.getState().setPick(null);
          e().setDijkstra(0, true);
          e().camera({ kind: "view", view: "top" });
          const r = app().pathResult;
          if (r) record({ settled: (r.trace ?? []).filter((x) => x.op === "settle").length, m: r.minutes ?? "—" });
          break;
        }
        case 7:
          useExp.setState({ layer: "city" });
          app().setPlaying(false);
          e().camera({ kind: "cinematic" });
          break;
      }
      if (cancelled) return;
    };
    void run();
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pres.active, step]);

  // Auto-advance unless paused (the presenter stays in control).
  useEffect(() => {
    if (!pres.active || paused) return;
    const id = window.setInterval(() => setElapsed((x) => x + 0.25), 250);
    return () => window.clearInterval(id);
  }, [pres.active, paused, step]);
  useEffect(() => {
    if (elapsed >= STEP_SECONDS && step < STEPS - 1) go(step + 1);
  }, [elapsed, step, go]);

  const togglePause = useCallback(() => {
    setPaused((p) => {
      const next = !p;
      if (step !== 6 && step !== 7) useApp.getState().setPlaying(!next);
      return next;
    });
  }, [step]);

  useEffect(() => {
    if (!pres.active) return;
    const onKey = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement).closest("input, textarea")) return;
      if (e.key === "ArrowRight") {
        e.preventDefault();
        go(document.dir === "rtl" ? step - 1 : step + 1);
      } else if (e.key === "ArrowLeft") {
        e.preventDefault();
        go(document.dir === "rtl" ? step + 1 : step - 1);
      } else if (e.code === "Space") {
        e.preventDefault();
        e.stopImmediatePropagation();
        togglePause();
      } else if (e.key === "Escape") {
        void exit();
      }
    };
    window.addEventListener("keydown", onKey, true);
    return () => window.removeEventListener("keydown", onKey, true);
  }, [pres.active, step, go, togglePause, exit]);

  if (!pres.active || !sim) return null;

  const light = meta?.light ?? { green: 3, yellow: 1, red: 5 };
  const f = facts[step] ?? {};
  const stateName = (s: string) => t(`light.${s}` as AnyKey);
  const changed = useExp.getState().routesChanged.size;
  const caption: { title: string; body: string } = (() => {
    switch (step) {
      case 0:
        return { title: t("x.p.1.t"), body: t("x.p.1.b", { n: sim.summary.active, w: sim.width, h: sim.height }) };
      case 1:
        return { title: t("x.p.2.t"), body: t("x.p.2.b", { ns: stateName(sim.phase.northSouth.state), ew: stateName(sim.phase.eastWest.state), g: light.green, y: light.yellow, r: light.red }) };
      case 2:
        return { title: t("x.p.3.t"), body: t("x.p.3.b", { n: f.n ?? "…" }) };
      case 3:
        return { title: t("x.p.4.t"), body: t("x.p.4.b", { name: f.name ?? "…" }) };
      case 4:
        return { title: t("x.p.5.t"), body: t("x.p.5.b", { road: f.road ?? "…" }) };
      case 5:
        return { title: t("x.p.6.t"), body: changed ? t("x.p.6.b", { n: changed }) : t("x.p.6.none") };
      case 6:
        return { title: t("x.p.7.t"), body: t("x.p.7.b", { settled: f.settled ?? "…", m: f.m ?? "…" }) };
      default:
        return {
          title: t("x.p.8.t"),
          body: t("x.p.8.b", {
            m: sim.minute,
            arrived: sim.summary.arrived,
            total: sim.summary.total,
            avg: sim.summary.averageTravelTime ?? "—",
            closed: sim.summary.closedRoads,
          }),
        };
    }
  })();

  return (
    <div className="pointer-events-none absolute inset-0 z-40">
      <div className="absolute inset-x-4 bottom-4 flex flex-col items-start gap-3 md:inset-x-8 md:bottom-8">
        <AnimatePresence mode="wait">
          <motion.div
            key={step}
            initial={reduced ? { opacity: 0 } : { opacity: 0, y: 18 }}
            animate={{ opacity: 1, y: 0 }}
            exit={reduced ? { opacity: 0 } : { opacity: 0, y: -10 }}
            transition={{ duration: 0.45, ease: [0.22, 1, 0.36, 1] }}
            className="pointer-events-auto w-full max-w-[640px] rounded-[24px] bg-surface p-6 shadow-pop ring-1 ring-ink/[0.06] md:p-7"
            role="region"
            aria-live="polite"
            aria-label={t("x.p.title")}
          >
            <div className="num text-[12px] tracking-wide text-cobalt">
              {String(step + 1).padStart(2, "0")} / {String(STEPS).padStart(2, "0")}
            </div>
            <h2 className="mt-2 text-[30px] font-medium leading-[1.08] tracking-[-0.03em] md:text-[40px]">{caption.title}</h2>
            <p className="mt-3 text-[16px] leading-relaxed text-ink-2 md:text-[18px]" dir="auto">
              {caption.body}
            </p>
            {step === STEPS - 1 && (
              <div className="mt-5 flex flex-wrap gap-2">
                <button
                  onClick={() => void useApp.getState().run()}
                  disabled={!sim.summary.active}
                  className="inline-flex h-11 items-center gap-2 rounded-full bg-cobalt px-5 text-[14px] font-medium text-white hover:bg-cobalt-600 disabled:opacity-40"
                >
                  {t("x.p.8.run")}
                </button>
                <button onClick={() => void exit()} className="inline-flex h-11 items-center gap-2 rounded-full px-5 text-[14px] font-medium ring-1 ring-inset ring-line-strong hover:bg-subtle">
                  {t("x.p.8.explore")}
                  <ArrowRight className="size-4 rtl:rotate-180" />
                </button>
              </div>
            )}
          </motion.div>
        </AnimatePresence>

        <div className="pointer-events-auto flex w-full max-w-[640px] items-center gap-2 rounded-full bg-navy p-1.5 text-white shadow-pop">
          <button onClick={() => go(step - 1)} disabled={step === 0} aria-label={t("x.p.prev")} className="flex size-9 items-center justify-center rounded-full hover:bg-white/10 disabled:opacity-30">
            <ArrowLeft className="size-4 rtl:rotate-180" />
          </button>
          <button onClick={togglePause} aria-label={paused ? t("play.play") : t("play.pause")} className="flex size-9 items-center justify-center rounded-full bg-white text-ink">
            {paused ? <Play className="size-4" fill="currentColor" /> : <Pause className="size-4" fill="currentColor" />}
          </button>
          <button onClick={() => go(step + 1)} disabled={step === STEPS - 1} aria-label={t("x.p.next")} className="flex size-9 items-center justify-center rounded-full hover:bg-white/10 disabled:opacity-30">
            <ArrowRight className="size-4 rtl:rotate-180" />
          </button>
          <div className="mx-2 flex flex-1 gap-1" dir="ltr">
            {Array.from({ length: STEPS }, (_, i) => (
              <button key={i} onClick={() => go(i)} aria-label={`${i + 1}`} className="group flex h-6 flex-1 items-center">
                <span className="relative h-1 w-full overflow-hidden rounded-full bg-white/15">
                  <span
                    className={cx("absolute inset-y-0 start-0 rounded-full", i < step ? "w-full bg-white" : i === step ? "bg-cobalt-soft" : "w-0")}
                    style={i === step ? { width: `${step === STEPS - 1 ? 100 : Math.min(100, (elapsed / STEP_SECONDS) * 100)}%` } : undefined}
                  />
                </span>
              </button>
            ))}
          </div>
          <span className="hidden pe-1 text-[11.5px] text-white/55 md:inline">{t("x.p.keys")}</span>
          <button onClick={() => void exit()} aria-label={t("x.p.exit")} className="flex h-9 items-center gap-1.5 rounded-full px-3 text-[13px] font-medium hover:bg-white/10">
            <X className="size-4" />
            <span className="hidden sm:inline">{t("x.p.exit")}</span>
          </button>
        </div>
      </div>
    </div>
  );
}
