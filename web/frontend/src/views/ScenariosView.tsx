import { useEffect, useMemo, useRef, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import { Ambulance, ArrowLeft, ArrowRight, Check, Compass, Play, RotateCcw, Terminal, Users } from "lucide-react";
import { api } from "../api/client";
import type { ScenarioName, ScenarioPayload } from "../api/types";
import { useApp } from "../store";
import { MapCard } from "../map/MapCard";
import type { MapSelection } from "../map/CityMap";
import { EventFeed } from "../components/EventFeed";
import { Button, PageTitle, Pill, cx } from "../components/ui";
import { vehicleHighlight } from "./WorkspaceView";

const ICONS: Record<ScenarioName, typeof Compass> = { directions: Compass, ambulance: Ambulance, rush_hour: Users, road_closure: Compass, emergency: Ambulance, city_rush: Users };

/** Tiny illustration per scenario, drawn from what the demo sets up (3 × 3 grid). */
function Thumb({ name }: { name: ScenarioName }) {
  const g = [20, 60, 100];
  return (
    <svg viewBox="0 0 120 120" className="h-full w-full">
      {g.map((v) => (
        <g key={v}>
          <line x1={8} x2={112} y1={v} y2={v} stroke="#dde1e9" strokeWidth={9} />
          <line y1={8} y2={112} x1={v} x2={v} stroke="#dde1e9" strokeWidth={9} />
        </g>
      ))}
      {name === "directions" &&
        [
          [60, 34, 0],
          [60, 86, 0],
          [86, 60, 1],
          [34, 60, 1],
        ].map(([x, y, h], i) => <rect key={i} x={x - (h ? 6 : 3)} y={y - (h ? 3 : 6)} width={h ? 12 : 6} height={h ? 6 : 12} rx={2} fill="#2442ff" />)}
      {name === "ambulance" && (
        <>
          <path d="M20 20 L20 60 L60 60 L60 100 L100 100" fill="none" stroke="#2442ff" strokeWidth={2.5} strokeDasharray="5 4" />
          <path d="M100 20 L60 20 L60 60 L20 60 L20 100" fill="none" stroke="#ff6a1a" strokeWidth={2.5} />
          <rect x={13} y={72} width={14} height={14} fill="url(#th-hatch)" />
          <defs>
            <pattern id="th-hatch" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
              <rect width="5" height="5" fill="#fff0e7" />
              <line x1="0" y1="0" x2="0" y2="5" stroke="#ff6a1a" strokeWidth="2" />
            </pattern>
          </defs>
        </>
      )}
      {name === "rush_hour" && (
        <>
          {[0, 1, 2, 3, 4, 5, 6].map((i) => (
            <rect key={`a${i}`} x={14} y={27 + i * 4.4} width={5} height={3.4} rx={1} fill="#2442ff" opacity={1 - i * 0.07} />
          ))}
          {[0, 1, 2].map((i) => (
            <rect key={`w${i}`} x={14} y={3 + i * 4.4} width={5} height={3.4} rx={1} fill="#9aa2b5" />
          ))}
          <circle cx={28} cy={13} r={3} fill="#e5484d" stroke="#0b1020" strokeWidth={1.5} />
        </>
      )}
    </svg>
  );
}

export function ScenariosView() {
  const t = useApp((s) => s.t);
  const lang = useApp((s) => s.lang);
  const meta = useApp((s) => s.meta);
  const sid = useApp((s) => s.sid);
  const toast = useApp((s) => s.toast);
  const [payload, setPayload] = useState<ScenarioPayload | null>(null);
  const [busy, setBusy] = useState(false);
  const [selection, setSelection] = useState<MapSelection>(null);
  const outputRef = useRef<HTMLDivElement>(null);

  // Re-render the same demo run in the new language.
  useEffect(() => {
    if (!payload || !sid) return;
    api.scenario(lang, sid, payload.scenario.id).then(setPayload).catch(() => setPayload(null));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [lang]);

  useEffect(() => {
    outputRef.current?.querySelector("[data-current]")?.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }, [payload?.scenario.done]);

  const start = async (name: ScenarioName) => {
    if (!sid) return;
    setBusy(true);
    try {
      setSelection(null);
      setPayload(await api.startScenario(lang, sid, name));
    } catch (e) {
      toast("error", (e as Error).message || t("common.offline"));
    } finally {
      setBusy(false);
    }
  };
  const next = async () => {
    if (!sid || !payload) return;
    setBusy(true);
    try {
      setPayload(await api.nextScenarioStep(lang, sid, payload.scenario.id));
    } catch (e) {
      toast("error", (e as Error).message || t("common.offline"));
    } finally {
      setBusy(false);
    }
  };

  const highlight = useMemo(() => {
    if (selection?.type !== "vehicle" || !payload) return undefined;
    const v = payload.state.vehicles.find((x) => x.name === selection.name);
    return v ? vehicleHighlight(v) : undefined;
  }, [selection, payload]);

  if (!payload)
    return (
      <div className="flex flex-col gap-6">
        <PageTitle eyebrow={t("page.scenarios.eyebrow")} before={t("page.scenarios.title")} accent={t("page.scenarios.accent")} />
        <p className="max-w-[640px] text-[14px] leading-relaxed text-ink-2">{t("sc.isolated")}</p>
        <div className="grid gap-4 md:grid-cols-3">
          {meta?.scenarios.map((s, i) => {
            const Icon = ICONS[s.name];
            return (
              <motion.article
                key={s.name}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: i * 0.06, duration: 0.35, ease: [0.22, 1, 0.36, 1] }}
                className="card group flex flex-col p-2"
              >
                <div className="dot-grid relative aspect-[16/10] overflow-hidden rounded-[14px]">
                  <div className="absolute inset-0 flex items-center justify-center p-4 transition-transform duration-500 group-hover:scale-[1.04]">
                    <Thumb name={s.name} />
                  </div>
                </div>
                <div className="flex flex-1 flex-col px-3 pb-3 pt-4">
                  <div className="flex items-center gap-2">
                    <span className="eyebrow">0{i + 1}</span>
                    <Pill>{t("sc.steps", { n: s.steps.length })}</Pill>
                  </div>
                  <h3 className="mt-2 flex items-center gap-2 text-[18px] font-medium leading-tight tracking-[-0.02em]">
                    <Icon className="size-4 shrink-0 text-ink-2" />
                    {s.title}
                  </h3>
                  <p className="mt-2 line-clamp-3 text-[13px] leading-relaxed text-ink-2">{s.steps[0]}</p>
                  <div className="mt-auto pt-4">
                    <Button variant="primary" disabled={busy} icon={<Play className="size-3.5" fill="currentColor" />} onClick={() => void start(s.name)}>
                      {t("sc.start")}
                    </Button>
                  </div>
                </div>
              </motion.article>
            );
          })}
        </div>
      </div>
    );

  const sc = payload.scenario;
  return (
    <div className="flex h-full min-h-0 flex-col gap-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <button onClick={() => setPayload(null)} className="mb-2 inline-flex items-center gap-1.5 text-[13px] text-ink-2 hover:text-ink">
            <ArrowLeft className="size-3.5 rtl:rotate-180" />
            {t("sc.back")}
          </button>
          <div className="eyebrow">{t("page.scenarios.eyebrow")}</div>
          <h1 className="mt-1 text-[28px] font-medium leading-tight tracking-[-0.03em]">{sc.title}</h1>
        </div>
        <div className="flex items-center gap-2">
          <Pill tone="cobalt">{t("sc.step", { n: Math.min(sc.done + (sc.finished ? 0 : 1), sc.total), t: sc.total })}</Pill>
          <Button variant="secondary" icon={<RotateCcw className="size-3.5" />} disabled={busy} onClick={() => void start(sc.name)}>
            {t("sc.restart")}
          </Button>
          <Button variant="primary" disabled={busy || sc.finished} icon={sc.finished ? <Check className="size-4" /> : <ArrowRight className="size-4 rtl:rotate-180" />} onClick={() => void next()}>
            {sc.finished ? t("sc.finish") : t("sc.next")}
          </Button>
        </div>
      </div>
      <p className="text-[12.5px] text-ink-3">{sc.note}</p>
      <div className="flex min-h-0 flex-1 flex-col gap-4 xl:flex-row">
        <MapCard
          sim={payload.state}
          selection={selection}
          onSelect={(s) => setSelection(s?.type === "vehicle" ? s : null)}
          highlight={highlight}
          className="min-h-[420px] flex-1"
          animSeconds={0.7}
        />
        <aside className="flex min-h-0 w-full shrink-0 flex-col gap-4 xl:w-[400px]">
          <div ref={outputRef} className="card scroll-thin min-h-0 flex-1 overflow-y-auto p-2">
            <ol>
              {sc.steps.map((step, i) => {
                const done = i < sc.done;
                const current = i === sc.done;
                return (
                  <li key={step.number} data-current={i === sc.done - 1 ? "" : undefined} className={cx("rounded-[14px] p-3 transition-colors", current && "bg-cobalt-tint/60")}>
                    <div className="flex gap-3">
                      <span
                        className={cx(
                          "num mt-0.5 flex size-6 shrink-0 items-center justify-center rounded-full text-[11px]",
                          done ? "bg-ink text-white" : current ? "bg-cobalt text-white" : "bg-subtle text-ink-3",
                        )}
                      >
                        {done ? <Check className="size-3.5" /> : step.number}
                      </span>
                      <p className={cx("text-[13.5px] leading-relaxed", done || current ? "text-ink" : "text-ink-3")}>{step.text}</p>
                    </div>
                    <AnimatePresence initial={false}>
                      {step.output && (
                        <motion.div initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: "auto" }} className="overflow-hidden">
                          <div className="mt-3 rounded-[12px] bg-navy p-3">
                            <div className="mb-1.5 flex items-center gap-1.5 font-mono text-[10.5px] uppercase tracking-[0.04em] text-white/45">
                              <Terminal className="size-3" />
                              {t("sc.output")}
                            </div>
                            <pre className="scroll-thin max-h-[220px] overflow-auto whitespace-pre-wrap font-mono text-[11.5px] leading-relaxed text-white/85" dir="auto">
                              {step.output}
                            </pre>
                          </div>
                        </motion.div>
                      )}
                    </AnimatePresence>
                  </li>
                );
              })}
            </ol>
          </div>
          <div className="card flex h-[200px] flex-col overflow-hidden">
            <div className="px-4 pb-1 pt-3 text-[13px] font-medium">{t("events.title")}</div>
            <EventFeed events={payload.state.events} compact />
          </div>
        </aside>
      </div>
    </div>
  );
}
