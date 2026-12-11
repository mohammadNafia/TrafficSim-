// Contextual cards that float beside the city: the inspector for whatever is selected, and one
// card per tool (add a vehicle, close a road, shortest path) plus the running scenario.
import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import { Ambulance, CarFront, Check, Crosshair, Eye, Pause, Play, RotateCcw, Scan, SkipForward, TrafficCone, X, ArrowRight } from "lucide-react";
import { api } from "../api/client";
import type { Pos, StateJson } from "../api/types";
import { Inspector } from "../components/Panels";
import { cx } from "../components/ui";
import { fmtPos, useApp } from "../store";
import { useT } from "../i18n/exp";
import { useExp } from "./store";
import { panel } from "./Hud";
import { sfx } from "./sound";
import { markRerouted } from "./actions";

const CELL = 10;

function CardShell({ children, wide }: { children: ReactNode; wide?: boolean }) {
  return (
    <motion.aside
      initial={{ opacity: 0, x: 18, scale: 0.98 }}
      animate={{ opacity: 1, x: 0, scale: 1 }}
      exit={{ opacity: 0, x: 18, scale: 0.98 }}
      transition={{ type: "spring", stiffness: 420, damping: 38 }}
      className={cx(
        panel,
        "pointer-events-auto flex max-h-full flex-col overflow-hidden",
        wide ? "w-full md:w-[380px]" : "w-full md:w-[360px]",
      )}
    >
      {children}
    </motion.aside>
  );
}

function CardHead({ eyebrow, title, onClose, right }: { eyebrow: string; title: ReactNode; onClose?: () => void; right?: ReactNode }) {
  const t = useT();
  return (
    <div className="flex items-start justify-between gap-2 px-4 pb-2 pt-4">
      <div className="min-w-0">
        <div className="eyebrow">{eyebrow}</div>
        <div className="mt-1 text-[18px] font-medium leading-tight tracking-[-0.02em]" dir="auto">
          {title}
        </div>
      </div>
      <div className="flex shrink-0 items-center gap-1">
        {right}
        {onClose && (
          <button onClick={onClose} aria-label={t("common.close")} className="flex size-8 items-center justify-center rounded-full text-ink-2 hover:bg-subtle hover:text-ink">
            <X className="size-4" />
          </button>
        )}
      </div>
    </div>
  );
}

export function uniqueName(sim: StateJson, priority: boolean) {
  const taken = new Set(sim.vehicles.map((v) => v.name));
  const prefix = priority ? "Amb" : "Car";
  let n = sim.vehicles.filter((v) => v.priority === priority).length + 1;
  while (taken.has(`${prefix}${n}`)) n++;
  return `${prefix}${n}`;
}

// ----- the panel that decides which card is shown ---------------------------------------------

export function ContextPanel({ stage, readOnly }: { stage: StateJson; readOnly: boolean }) {
  const tool = useExp((s) => s.tool);
  const scenario = useExp((s) => s.scenario);
  const selection = useApp((s) => s.selection);
  let card: ReactNode = null;
  let key = "none";
  if (scenario && !selection) {
    card = <ScenarioCard initial={scenario} />;
    key = "scenario";
  } else if (selection) {
    card = <InspectCard stage={stage} readOnly={readOnly} selection={selection} />;
    key = `sel-${selection.type}`;
  } else if (tool === "add") {
    card = <AddCard sim={stage} />;
    key = "add";
  } else if (tool === "close") {
    card = <CloseCard sim={stage} />;
    key = "close";
  } else if (tool === "path") {
    card = <PathCard />;
    key = "path";
  }
  return (
    <AnimatePresence mode="wait">
      {card && (
        <div key={key} className="contents">
          {card}
        </div>
      )}
    </AnimatePresence>
  );
}

// ----- inspector --------------------------------------------------------------------------------

function InspectCard({ stage, readOnly, selection }: { stage: StateJson; readOnly: boolean; selection: NonNullable<ReturnType<typeof useApp.getState>["selection"]> }) {
  const t = useT();
  const select = useApp((s) => s.select);
  const follow = useExp((s) => s.follow);
  const setFollow = useExp((s) => s.setFollow);
  const camera = useExp((s) => s.camera);
  const vehicle = selection.type === "vehicle" ? stage.vehicles.find((v) => v.name === selection.name) : null;

  const focus = () => {
    if (selection.type === "crossroad") camera({ kind: "focus", pos: [selection.pos[0] * CELL, 0, selection.pos[1] * CELL], distance: 46 });
    else if (selection.type === "road") camera({ kind: "fitPoints", points: [selection.a, selection.b] });
    else if (vehicle) camera({ kind: "fitPoints", points: [vehicle.start, ...vehicle.route, ...vehicle.plannedPath, vehicle.destination] });
  };

  return (
    <CardShell>
      <div className="flex items-center gap-1 border-b border-line px-3 py-2">
        <button onClick={focus} className="inline-flex h-8 items-center gap-1.5 rounded-full px-2.5 text-[12.5px] font-medium text-ink-2 hover:bg-subtle hover:text-ink">
          <Crosshair className="size-3.5" />
          {t("x.cam.focus")}
        </button>
        {vehicle && !vehicle.arrived && (
          <button
            onClick={() => setFollow(follow === vehicle.name ? null : vehicle.name)}
            aria-pressed={follow === vehicle.name}
            className={cx(
              "inline-flex h-8 items-center gap-1.5 rounded-full px-2.5 text-[12.5px] font-medium",
              follow === vehicle.name ? "bg-cobalt text-white" : "text-ink-2 hover:bg-subtle hover:text-ink",
            )}
          >
            <Eye className="size-3.5" />
            {follow === vehicle.name ? t("x.cam.unfollow") : t("x.cam.follow")}
          </button>
        )}
        <button
          onClick={() => {
            select(null);
            setFollow(null);
          }}
          aria-label={t("common.close")}
          className="ms-auto flex size-8 items-center justify-center rounded-full text-ink-2 hover:bg-subtle hover:text-ink"
        >
          <X className="size-4" />
        </button>
      </div>
      {readOnly && <p className="border-b border-line bg-subtle px-4 py-2 text-[12px] text-ink-2">{t("x.sc.readOnly")}</p>}
      <div className="scroll-thin min-h-0 flex-1 overflow-y-auto exp-inspector">
        {readOnly ? (
          <fieldset disabled className="contents">
            <Inspector sim={stage} />
          </fieldset>
        ) : (
          <Inspector sim={stage} />
        )}
      </div>
    </CardShell>
  );
}

// ----- add a vehicle ------------------------------------------------------------------------------

function AddCard({ sim }: { sim: StateJson }) {
  const t = useT();
  const draft = useApp((s) => s.addDraft);
  const preview = useApp((s) => s.preview);
  const update = useApp((s) => s.updateAddDraft);
  const addVehicle = useApp((s) => s.addVehicle);
  const setPick = useApp((s) => s.setPick);
  const refreshPreview = useApp((s) => s.refreshPreview);
  const setTool = useExp((s) => s.setTool);
  const camera = useExp((s) => s.camera);
  const busy = useRef(false);
  const step = !draft.start ? 1 : !draft.destination ? 2 : 3;

  // Always offer a free name; the visitor can still type their own.
  useEffect(() => {
    if (!draft.name || sim.vehicles.some((v) => v.name === draft.name)) update({ name: uniqueName(sim, draft.priority) });
  }, [sim.vehicles.length, draft.priority]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (preview && preview.path.length > 1) camera({ kind: "fitPoints", points: preview.path });
  }, [preview?.start?.join(), preview?.destination?.join()]); // eslint-disable-line react-hooks/exhaustive-deps

  const confirm = async () => {
    if (busy.current) return;
    busy.current = true;
    const ok = await addVehicle();
    busy.current = false;
    if (ok) {
      sfx.add();
      const now = useApp.getState().sim ?? sim;
      update({ start: null, destination: null, name: uniqueName(now, draft.priority) });
      setPick("start");
      void refreshPreview(); // drops any preview request still in flight
    }
  };
  const restart = () => {
    update({ start: null, destination: null });
    setPick("start");
    void refreshPreview();
  };

  const steps = [t("x.add.step1"), t("x.add.step2"), t("x.add.step3")];
  return (
    <CardShell>
      <CardHead eyebrow={t("x.tool.add")} title={t("x.add.title")} onClose={() => setTool("select")} />
      <div className="scroll-thin flex flex-col gap-3 overflow-y-auto px-4 pb-4">
        <ol className="flex flex-col gap-1.5">
          {steps.map((s, i) => (
            <li key={i} className={cx("flex items-center gap-2.5 text-[13px]", i + 1 === step ? "text-ink" : i + 1 < step ? "text-ink-3" : "text-ink-3")}>
              <span
                className={cx(
                  "num flex size-5 shrink-0 items-center justify-center rounded-full text-[11px]",
                  i + 1 < step ? "bg-go text-white" : i + 1 === step ? "bg-ink text-white" : "bg-subtle text-ink-3 ring-1 ring-inset ring-line",
                )}
              >
                {i + 1 < step ? <Check className="size-3" /> : i + 1}
              </span>
              <span className={cx(i + 1 === step && "font-medium")}>{s}</span>
              {i === 0 && draft.start && <span className="num ms-auto text-ink-2">{fmtPos(draft.start)}</span>}
              {i === 1 && draft.destination && <span className="num ms-auto text-ink-2">{fmtPos(draft.destination)}</span>}
            </li>
          ))}
        </ol>

        <div className="grid grid-cols-2 gap-1.5 rounded-[14px] bg-subtle p-1" role="radiogroup" aria-label={t("add.type")}>
          {[false, true].map((p) => (
            <button
              key={String(p)}
              role="radio"
              aria-checked={draft.priority === p}
              onClick={() => {
                update({ priority: p, name: uniqueName(sim, p) });
                void refreshPreview();
              }}
              className={cx(
                "flex h-10 items-center justify-center gap-2 rounded-[11px] text-[13px] font-medium transition-colors",
                draft.priority === p ? "bg-surface text-ink shadow-[0_1px_2px_rgb(11_16_32/0.1)]" : "text-ink-2 hover:text-ink",
              )}
            >
              {p ? <Ambulance className="size-4 text-orange" /> : <CarFront className="size-4 text-cobalt" />}
              {p ? t("add.priority") : t("add.regular")}
            </button>
          ))}
        </div>
        {draft.priority && <p className="text-[12px] leading-relaxed text-ink-2">{t("add.priorityHint")}</p>}

        <label className="flex items-center gap-2 rounded-[12px] px-3 py-2 ring-1 ring-inset ring-line focus-within:ring-cobalt">
          <span className="text-[12px] text-ink-3">{t("add.name")}</span>
          <input
            value={draft.name}
            maxLength={useApp.getState().meta?.maxNameLength ?? 30}
            onChange={(e) => update({ name: e.target.value })}
            className="min-w-0 flex-1 bg-transparent text-[13.5px] font-medium outline-none"
            dir="auto"
          />
        </label>

        {preview && step === 3 && (
          <div className="rounded-[14px] bg-subtle p-3 text-[12.5px]">
            <div className="eyebrow mb-1.5">{t("add.preview")}</div>
            {preview.same ? (
              <p className="text-ink-2">{t("add.same")}</p>
            ) : preview.path.length < 2 ? (
              <p className="text-orange">{t("add.noRoute", { pos: fmtPos(preview.start) })}</p>
            ) : (
              <div className="flex flex-wrap gap-x-3 gap-y-1 text-ink-2">
                <span className="font-medium text-ink">{t("x.add.minutes", { n: preview.minutes ?? 0 })}</span>
                <span>{t("x.add.streets", { n: preview.streets })}</span>
                {preview.entrySideText && <span>{t("add.firstLight")} {t("add.firstLightValue", { side: preview.entrySideText, pos: fmtPos(preview.start) })}</span>}
              </div>
            )}
            {preview.queue && (
              <p className={cx("mt-1.5", preview.queue.full ? "text-stop" : "text-ink-3")}>
                {preview.queue.full ? t("add.queueFull", { count: preview.queue.count, cap: preview.queue.capacity }) : t("add.queueInfo", { count: preview.queue.count, cap: preview.queue.capacity })}
              </p>
            )}
          </div>
        )}

        <div className="flex gap-2">
          {step > 1 && (
            <button onClick={restart} className="inline-flex h-10 items-center gap-1.5 rounded-full px-3.5 text-[13px] font-medium text-ink-2 ring-1 ring-inset ring-line-strong hover:bg-subtle">
              <RotateCcw className="size-3.5" />
              {t("x.add.restart")}
            </button>
          )}
          <button
            onClick={() => void confirm()}
            disabled={step < 3 || !draft.name.trim() || !!preview?.queue?.full}
            className={cx(
              "inline-flex h-10 flex-1 items-center justify-center gap-2 rounded-full text-[13.5px] font-medium text-white transition-colors disabled:opacity-40",
              draft.priority ? "bg-orange hover:brightness-95" : "bg-cobalt hover:bg-cobalt-600",
            )}
          >
            {t("x.add.confirm")}
            <ArrowRight className="size-4 rtl:rotate-180" />
          </button>
        </div>
      </div>
    </CardShell>
  );
}

// ----- close a road -------------------------------------------------------------------------------

function CloseCard({ sim }: { sim: StateJson }) {
  const t = useT();
  const setTool = useExp((s) => s.setTool);
  const changed = useExp((s) => s.routesChanged);
  const closed = sim.streets.filter((s) => s.closed && (s.from[0] + s.from[1] * 1000 < s.to[0] + s.to[1] * 1000));
  const setRoadworks = useApp((s) => s.setRoadworks);
  return (
    <CardShell>
      <CardHead eyebrow={t("x.tool.close")} title={t("x.close.title")} onClose={() => setTool("select")} />
      <div className="flex flex-col gap-3 px-4 pb-4">
        <p className="text-[12.5px] leading-relaxed text-ink-2">{t("x.close.hint")}</p>
        <div className="flex items-center gap-2 text-[12.5px]">
          <TrafficCone className="size-4 text-orange" />
          <span className="font-medium">{t("x.close.count", { n: closed.length })}</span>
          {changed.size > 0 && <span className="text-ink-3">· {t("x.routes.changed")}: <span className="num">{changed.size}</span></span>}
        </div>
        {closed.length > 0 && (
          <ul className="flex flex-col gap-1">
            {closed.map((s) => (
              <li key={`${s.from}|${s.to}`} className="flex items-center justify-between rounded-[10px] bg-orange-tint px-3 py-1.5 text-[12.5px]">
                <span className="num">
                  {fmtPos(s.from)} ↔ {fmtPos(s.to)}
                </span>
                <button className="text-[12px] font-medium text-ink-2 hover:text-ink" onClick={() => void setRoadworks(s.from, s.to, false).then((ok) => ok && sfx.open())}>
                  {t("insp.reopenRoad")}
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>
    </CardShell>
  );
}

// ----- shortest path + Dijkstra trace -----------------------------------------------------------

export function useDijkstraPlayer() {
  const result = useApp((s) => s.pathResult);
  const playing = useExp((s) => s.dijkstraPlaying);
  const reduced = useReducedMotion();
  const total = result?.trace?.length ?? 0;
  useEffect(() => {
    if (!playing || !result) return;
    if (reduced) {
      useExp.getState().setDijkstra(total, false);
      return;
    }
    const delay = Math.max(40, Math.min(260, 5200 / Math.max(1, total)));
    const timer = window.setInterval(() => {
      const s = useExp.getState();
      if (s.dijkstraStep >= total) {
        s.setDijkstra(total, false);
        window.clearInterval(timer);
        if (result.found) s.camera({ kind: "fitPoints", points: result.path });
      } else s.setDijkstra(s.dijkstraStep + 1);
    }, delay);
    return () => window.clearInterval(timer);
  }, [playing, result, total, reduced]);
}

function PathCard() {
  const t = useT();
  const draft = useApp((s) => s.pathDraft);
  const result = useApp((s) => s.pathResult);
  const setPathDraft = useApp((s) => s.setPathDraft);
  const setPick = useApp((s) => s.setPick);
  const setTool = useExp((s) => s.setTool);
  const step = useExp((s) => s.dijkstraStep);
  const playing = useExp((s) => s.dijkstraPlaying);
  const setDijkstra = useExp((s) => s.setDijkstra);
  const camera = useExp((s) => s.camera);
  const trace = result?.trace ?? [];
  const stats = useMemo(() => {
    const c = { settled: 0, pushed: 0, skipped: 0 };
    for (const e of trace) c[e.op === "settle" ? "settled" : e.op === "relax" ? "pushed" : "skipped"]++;
    return c;
  }, [trace]);
  const cur = step > 0 ? trace[step - 1] : null;
  const curText = cur ? t(cur.op === "settle" ? "x.path.settle" : cur.op === "relax" ? "x.path.relax" : "x.path.skip", { pos: fmtPos(cur.pos), d: cur.distance }) : "";

  return (
    <CardShell>
      <CardHead eyebrow={t("x.dijkstra.title")} title={t("x.path.title")} onClose={() => setTool("select")} />
      <div className="flex flex-col gap-3 px-4 pb-4">
        <p className="text-[12.5px] leading-relaxed text-ink-2">{t("x.path.hint")}</p>
        <div className="grid grid-cols-2 gap-2">
          {(["from", "to"] as const).map((k) => (
            <div key={k} className="rounded-[12px] px-3 py-2 ring-1 ring-inset ring-line">
              <div className="text-[11px] text-ink-3">{t(k === "from" ? "x.path.from" : "x.path.to")}</div>
              <div className="num text-[14px] font-medium">{draft[k] ? fmtPos(draft[k]!) : "—"}</div>
            </div>
          ))}
        </div>
        {result && (
          <>
            <div className="rounded-[14px] bg-subtle p-3">
              {result.found ? (
                <div className="flex items-baseline justify-between">
                  <span className="text-[22px] font-medium tracking-[-0.02em]">
                    <span className="num">{result.minutes}</span> <span className="text-[13px] text-ink-2">{t("common.min")}</span>
                  </span>
                  <span className="text-[12px] text-ink-2">{t("x.add.streets", { n: Math.max(0, result.path.length - 1) })}</span>
                </div>
              ) : (
                <p className="text-[13px] text-orange">{t("x.path.noRoute")}</p>
              )}
              <p className="mt-1 text-[11.5px] text-ink-3">{t("x.path.stats", stats)}</p>
            </div>
            {trace.length > 0 && (
              <div className="flex flex-col gap-2">
                <div className="flex items-center gap-1.5">
                  <button
                    onClick={() => {
                      if (step >= trace.length) setDijkstra(0, true);
                      else setDijkstra(step, !playing);
                    }}
                    aria-label={playing ? t("play.pause") : t("x.path.play")}
                    className="flex size-8 items-center justify-center rounded-full bg-ink text-white"
                  >
                    {playing ? <Pause className="size-3.5" fill="currentColor" /> : step >= trace.length ? <RotateCcw className="size-3.5" /> : <Play className="size-3.5" fill="currentColor" />}
                  </button>
                  <button
                    onClick={() => setDijkstra(Math.min(trace.length, step + 1), false)}
                    aria-label={t("play.step")}
                    className="flex size-8 items-center justify-center rounded-full text-ink-2 ring-1 ring-inset ring-line hover:text-ink"
                  >
                    <SkipForward className="size-3.5" />
                  </button>
                  <input
                    type="range"
                    min={0}
                    max={trace.length}
                    value={step}
                    onChange={(e) => setDijkstra(Number(e.target.value), false)}
                    className="exp-range mx-1 flex-1"
                    aria-label={t("x.path.stepOf", { i: step, n: trace.length })}
                    dir="ltr"
                  />
                  <span className="num w-[56px] text-end text-[11.5px] text-ink-3">
                    {step}/{trace.length}
                  </span>
                </div>
                <div className="min-h-[20px] text-[12.5px]" aria-live="polite">
                  {step >= trace.length ? <span className="font-medium text-go">{t("x.path.done")}</span> : <span className="text-ink-2">{curText}</span>}
                </div>
              </div>
            )}
            <div className="flex gap-2">
              {result.found && (
                <button onClick={() => camera({ kind: "fitPoints", points: result.path })} className="inline-flex h-9 items-center gap-1.5 rounded-full px-3.5 text-[13px] font-medium ring-1 ring-inset ring-line-strong hover:bg-subtle">
                  <Scan className="size-3.5" />
                  {t("x.path.frame")}
                </button>
              )}
              <button
                onClick={() => {
                  setPathDraft({ from: null, to: null });
                  useApp.setState({ pathResult: null });
                  setDijkstra(0, false);
                  setPick("from");
                }}
                className="inline-flex h-9 items-center gap-1.5 rounded-full px-3.5 text-[13px] font-medium text-ink-2 hover:bg-subtle"
              >
                {t("x.path.clear")}
              </button>
            </div>
          </>
        )}
      </div>
    </CardShell>
  );
}

// ----- running scenario -------------------------------------------------------------------------

export function ScenarioCard({ initial }: { initial: NonNullable<ReturnType<typeof useExp.getState>["scenario"]> }) {
  const t = useT();
  // While the card animates out the scenario may already be gone: keep showing the last one.
  const payload = useExp((s) => s.scenario) ?? initial;
  const setScenario = useExp((s) => s.setScenario);
  const camera = useExp((s) => s.camera);
  const lang = useApp((s) => s.lang);
  const sid = useApp((s) => s.userSid ?? s.sid); // scenario runs belong to the private session
  const toast = useApp((s) => s.toast);
  const [busy, setBusy] = useState(false);
  const sc = payload.scenario;
  const listRef = useRef<HTMLOListElement>(null);

  useEffect(() => {
    if (!sid) return;
    api.scenario(lang, sid, sc.id).then(setScenario).catch(() => undefined);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [lang]);
  useEffect(() => {
    listRef.current?.querySelector("[data-current]")?.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }, [sc.done]);

  const next = async () => {
    if (!sid) return;
    setBusy(true);
    try {
      const p = await api.nextScenarioStep(lang, sid, sc.id);
      if (p.state.summary.closedRoads !== payload.state.summary.closedRoads) markRerouted(payload.state, p.state);
      setScenario(p);
      sfx.step();
    } catch (e) {
      toast("error", (e as Error).message || t("common.offline"));
    } finally {
      setBusy(false);
    }
  };
  const exit = () => {
    setScenario(null);
    useApp.getState().select(null);
    camera({ kind: "fit" });
  };

  return (
    <CardShell wide>
      <CardHead eyebrow={`${t("x.sc.running")} · ${t("x.sc.stepOf", { i: sc.done, n: sc.total })}`} title={sc.title} onClose={exit} />
      <div className="mx-4 mb-3 h-1 overflow-hidden rounded-full bg-subtle">
        <motion.div className="h-full rounded-full bg-cobalt" animate={{ width: `${(sc.done / Math.max(1, sc.total)) * 100}%` }} />
      </div>
      <ol ref={listRef} className="scroll-thin flex min-h-0 flex-1 flex-col gap-2 overflow-y-auto px-4">
        {sc.steps.map((s, i) => {
          const done = i < sc.done;
          const current = i === sc.done - 1;
          return (
            <li key={s.number} data-current={current || undefined} className={cx("rounded-[12px] p-2.5 text-[12.5px] leading-relaxed", current ? "bg-cobalt-tint" : done ? "" : "opacity-45")}>
              <div className="flex gap-2">
                <span className={cx("num flex size-5 shrink-0 items-center justify-center rounded-full text-[11px]", done ? "bg-ink text-white" : "bg-subtle text-ink-3")}>{s.number}</span>
                <span dir="auto">{s.text}</span>
              </div>
              {current && s.output && (
                <pre className="scroll-thin mt-2 max-h-40 overflow-auto whitespace-pre-wrap rounded-[10px] bg-navy p-2.5 font-mono text-[11px] leading-relaxed text-white/85" dir="auto">
                  {s.output}
                </pre>
              )}
            </li>
          );
        })}
      </ol>
      {sc.note && <p className="px-4 pt-2 text-[11.5px] leading-relaxed text-ink-3">{sc.note}</p>}
      <div className="flex gap-2 p-4">
        <button onClick={exit} className="inline-flex h-10 items-center rounded-full px-4 text-[13px] font-medium text-ink-2 ring-1 ring-inset ring-line-strong hover:bg-subtle">
          {t("x.sc.exit")}
        </button>
        <button
          onClick={() => void next()}
          disabled={busy || sc.finished}
          className="inline-flex h-10 flex-1 items-center justify-center gap-2 rounded-full bg-cobalt text-[13.5px] font-medium text-white hover:bg-cobalt-600 disabled:bg-ink-3"
        >
          {sc.finished ? t("x.sc.finish") : t("x.sc.next")}
          {!sc.finished && <ArrowRight className="size-4 rtl:rotate-180" />}
        </button>
      </div>
    </CardShell>
  );
}

export type { Pos };
