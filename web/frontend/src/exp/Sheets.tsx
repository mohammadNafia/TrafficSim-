// Modal sheets: scenario browser (with animated previews), settings, about, and the existing
// analytics / command-mode / guide views reused inside a sheet.
import { lazy, Suspense, useEffect, useState, type ReactNode } from "react";
import { AnimatePresence, motion } from "motion/react";
import { ArrowRight, Moon, Sun, Volume2, VolumeX, X } from "lucide-react";
import { api } from "../api/client";
import type { ScenarioName, StateJson } from "../api/types";
import { cx } from "../components/ui";
import { ConsoleView } from "../views/ConsoleView";
import { GuideView } from "../views/GuideView";
import { useApp } from "../store";
import { useT, type AnyKey } from "../i18n/exp";
import { useExp, type Sheet } from "./store";
import { perf } from "../three/perf";
import { sfx } from "./sound";

const AnalyticsView = lazy(() => import("../views/AnalyticsView").then((m) => ({ default: m.AnalyticsView })));

export function Sheets({ sim }: { sim: StateJson }) {
  const sheet = useExp((s) => s.sheet);
  const setSheet = useExp((s) => s.setSheet);
  const t = useT();
  useEffect(() => {
    if (!sheet) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setSheet(null);
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [sheet, setSheet]);
  const wide = sheet === "analytics" || sheet === "console" || sheet === "guide" || sheet === "scenarios";
  const titles: Record<Exclude<Sheet, null>, AnyKey> = {
    analytics: "x.menu.analytics",
    console: "x.menu.console",
    guide: "x.menu.guide",
    scenarios: "x.sc.title",
    settings: "x.set.title",
    about: "x.about.title",
  };
  return (
    <AnimatePresence>
      {sheet && (
        <motion.div className="fixed inset-0 z-[55] flex items-end justify-center p-2 md:items-center md:p-6" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
          <div className="absolute inset-0 bg-ink/25" onClick={() => setSheet(null)} />
          <motion.div
            role="dialog"
            aria-modal="true"
            aria-label={t(titles[sheet])}
            initial={{ y: 30, opacity: 0, scale: 0.985 }}
            animate={{ y: 0, opacity: 1, scale: 1 }}
            exit={{ y: 20, opacity: 0 }}
            transition={{ type: "spring", stiffness: 380, damping: 36 }}
            className={cx(
              "relative flex max-h-[92dvh] w-full flex-col overflow-hidden rounded-[22px] bg-canvas shadow-pop",
              wide ? "max-w-[1120px]" : "max-w-[520px]",
            )}
          >
            <div className="flex items-center justify-between px-5 pb-2 pt-4">
              <h2 className="text-[17px] font-medium tracking-[-0.02em]">{t(titles[sheet])}</h2>
              <button onClick={() => setSheet(null)} aria-label={t("common.close")} className="flex size-9 items-center justify-center rounded-full hover:bg-surface">
                <X className="size-4" />
              </button>
            </div>
            <div className="scroll-thin min-h-0 flex-1 overflow-y-auto px-5 pb-5">
              {sheet === "scenarios" && <ScenarioBrowser />}
              {sheet === "settings" && <SettingsSheet />}
              {sheet === "about" && <About />}
              {sheet === "analytics" && (
                <Suspense fallback={<div className="card h-[340px] animate-pulse" />}>
                  <AnalyticsView sim={sim} />
                </Suspense>
              )}
              {sheet === "console" && (
                <div className="h-[70dvh]">
                  <ConsoleView />
                </div>
              )}
              {sheet === "guide" && <GuideView />}
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}

// ----- scenario browser -------------------------------------------------------------------------

type Entry = { id: ScenarioName | "path" | "sandbox"; title: string; body: string; steps?: number; size?: [number, number] };

export function ScenarioBrowser() {
  const t = useT();
  const meta = useApp((s) => s.meta);
  const lang = useApp((s) => s.lang);
  const toast = useApp((s) => s.toast);
  const setScenario = useExp((s) => s.setScenario);
  const setSheet = useExp((s) => s.setSheet);
  const setTool = useExp((s) => s.setTool);
  const setLayer = useExp((s) => s.setLayer);
  const camera = useExp((s) => s.camera);
  const [busy, setBusy] = useState<string | null>(null);

  const entries: Entry[] = [
    ...(meta?.scenarios ?? [])
      .slice()
      .sort((a, b) => Number(b.web) - Number(a.web))
      .map((s) => ({ id: s.name, title: s.title, body: s.steps[0] ?? "", steps: s.steps.length, size: s.size })),
    { id: "path", title: t("x.sc.path"), body: t("x.sc.pathBody") },
    { id: "sandbox", title: t("x.sc.sandbox"), body: t("x.sc.sandboxBody") },
  ];

  const start = async (e: Entry) => {
    const app = useApp.getState();
    if (e.id === "sandbox" || e.id === "path") {
      setScenario(null);
      await app.switchWorld("user");
      setSheet(null);
      if (e.id === "path") {
        setLayer("dijkstra");
        setTool("path");
      } else setTool("select");
      camera({ kind: "fit" });
      return;
    }
    // Scenarios always run in their own cities, attached to the private session.
    const owner = app.userSid ?? app.sid;
    if (!owner) return;
    setBusy(e.id);
    try {
      const payload = await api.startScenario(lang, owner, e.id);
      app.select(null);
      app.setPlaying(false);
      setTool("select");
      setLayer("city");
      setScenario(payload);
      setSheet(null);
      sfx.step();
      window.setTimeout(() => camera({ kind: "fit" }), 60);
    } catch (err) {
      toast("error", (err as Error).message || t("common.offline"));
    } finally {
      setBusy(null);
    }
  };

  return (
    <div>
      <p className="mb-4 max-w-[640px] text-[13px] leading-relaxed text-ink-2">{t("x.sc.body")}</p>
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {entries.map((e) => (
          <button
            key={e.id}
            onClick={() => void start(e)}
            disabled={!!busy}
            className="group flex flex-col overflow-hidden rounded-[18px] bg-surface text-start ring-1 ring-line transition-[box-shadow,transform] duration-200 hover:-translate-y-0.5 hover:shadow-pop disabled:opacity-60"
          >
            <div className="aspect-[4/3] w-full bg-subtle">
              <Preview id={e.id} />
            </div>
            <div className="flex flex-1 flex-col gap-1.5 p-3.5">
              <div className="flex items-center justify-between gap-2">
                <span className="text-[14px] font-medium tracking-[-0.01em]" dir="auto">
                  {e.title}
                </span>
                {e.size && (
                  <span className="num shrink-0 rounded-full bg-subtle px-2 py-0.5 text-[10.5px] text-ink-2" dir="ltr">
                    {e.size[0]}×{e.size[1]}
                  </span>
                )}
              </div>
              <p className="line-clamp-3 text-[12px] leading-relaxed text-ink-2" dir="auto">
                {e.body}
              </p>
              <span className="mt-auto inline-flex items-center gap-1 pt-1 text-[12.5px] font-medium text-cobalt">
                {busy === e.id ? "…" : t("x.sc.start")}
                {e.steps ? <span className="text-ink-3"> · {t("x.sc.steps", { n: e.steps })}</span> : null}
                <ArrowRight className="size-3.5 transition-transform group-hover:translate-x-0.5 rtl:rotate-180 rtl:group-hover:-translate-x-0.5" />
              </span>
            </div>
          </button>
        ))}
      </div>
    </div>
  );
}

/** Animated SVG illustration of what each scenario sets up (an illustration, not engine output). */
function Preview({ id }: { id: Entry["id"] }) {
  const g = [30, 70, 110, 150];
  const car = (path: string, color: string, dur: number, delay = 0, r = 4) => (
    <circle r={r} fill={color}>
      <animateMotion dur={`${dur}s`} begin={`${delay}s`} repeatCount="indefinite" path={path} rotate="auto" />
    </circle>
  );
  return (
    <svg viewBox="0 0 180 135" className="h-full w-full" aria-hidden>
      <rect width="180" height="135" fill="#F4F5F8" />
      {g.map((v) => (
        <line key={`v${v}`} x1={v} x2={v} y1={10} y2={125} stroke="#DDE1E9" strokeWidth={9} />
      ))}
      {[25, 67.5, 110].map((v) => (
        <line key={`h${v}`} y1={v} y2={v} x1={10} x2={170} stroke="#DDE1E9" strokeWidth={9} />
      ))}
      {g.slice(0, 3).map((x) =>
        [25, 67.5].map((y) => <rect key={`${x}${y}`} x={x + 7} y={y + 7} width={26} height={28.5} rx={3} fill="#FFFFFF" />),
      )}
      {id === "road_closure" && (
        <>
          <rect x={74} y={59} width={32} height={17} rx={2} fill="#FFF0E7" stroke="#FF6A1A" strokeDasharray="3 2" />
          {car("M10 67.5 L70 67.5 L70 25 L110 25 L110 67.5 L170 67.5", "#2442FF", 5)}
          {car("M10 67.5 L70 67.5 L70 110 L110 110 L110 67.5 L170 67.5", "#2442FF", 5, 1.6)}
        </>
      )}
      {(id === "emergency" || id === "ambulance") && (
        <>
          <path d="M30 25 L30 110 L150 110" fill="none" stroke="#FF6A1A" strokeWidth={2} strokeDasharray="4 3" />
          {car("M30 25 L30 110 L150 110", "#FF6A1A", 4, 0, 5)}
          {[0, 0.8, 1.6, 2.4].map((d) => car("M10 67.5 L170 67.5", "#2442FF", 6, d))}
        </>
      )}
      {(id === "city_rush" || id === "rush_hour") &&
        [0, 0.5, 1, 1.5, 2, 2.5].map((d, i) => (
          <g key={i}>
            {car(`M10 ${[25, 67.5, 110][i % 3]} L170 ${[25, 67.5, 110][i % 3]}`, "#2442FF", 5, d)}
            {car(`M${g[i % 4]} 10 L${g[i % 4]} 125`, "#2442FF", 4.5, d + 0.3)}
          </g>
        ))}
      {id === "directions" && (
        <>
          <path d="M30 25 L110 25 L110 110 L150 110" fill="none" stroke="#2442FF" strokeWidth={2.5} />
          {car("M30 25 L110 25 L110 110 L150 110", "#2442FF", 4.5, 0, 5)}
          <circle cx={30} cy={25} r={5} fill="#0B1020" />
          <circle cx={150} cy={110} r={5} fill="#2442FF" />
        </>
      )}
      {id === "path" &&
        g.flatMap((x, i) =>
          [25, 67.5, 110].map((y, j) => (
            <circle key={`${x}${y}`} cx={x} cy={y} r={6} fill="#2442FF" opacity={0}>
              <animate attributeName="opacity" values="0;0.9;0.9;0" keyTimes="0;0.15;0.85;1" dur="4s" begin={`${(i + j) * 0.35}s`} repeatCount="indefinite" />
            </circle>
          )),
        )}
      {id === "sandbox" && (
        <>
          {car("M10 25 L170 25", "#2442FF", 5)}
          {car("M70 125 L70 10", "#2442FF", 4, 1)}
          <circle cx={110} cy={67.5} r={11} fill="none" stroke="#2442FF" strokeWidth={1.5}>
            <animate attributeName="r" values="8;13;8" dur="2s" repeatCount="indefinite" />
          </circle>
        </>
      )}
    </svg>
  );
}

// ----- settings -----------------------------------------------------------------------------------

function Row({ label, hint, children }: { label: string; hint?: string; children: ReactNode }) {
  return (
    <div className="flex flex-col gap-2 border-b border-line py-3.5 last:border-0">
      <div className="flex items-center justify-between gap-3">
        <span className="text-[13.5px] font-medium">{label}</span>
        {children}
      </div>
      {hint && <p className="text-[12px] leading-relaxed text-ink-3">{hint}</p>}
    </div>
  );
}

function Toggle<T extends string | boolean>({ value, options, onChange, disabled }: { value: T; options: { v: T; label: ReactNode }[]; onChange: (v: T) => void; disabled?: boolean }) {
  return (
    <div className={cx("inline-flex rounded-full bg-surface p-0.5 ring-1 ring-inset ring-line", disabled && "opacity-50")} role="radiogroup">
      {options.map((o) => (
        <button
          key={String(o.v)}
          role="radio"
          aria-checked={value === o.v}
          disabled={disabled}
          onClick={() => onChange(o.v)}
          className={cx("inline-flex h-8 items-center gap-1.5 rounded-full px-3 text-[12.5px] font-medium transition-colors", value === o.v ? "bg-ink text-white" : "text-ink-2 hover:text-ink")}
        >
          {o.label}
        </button>
      ))}
    </div>
  );
}

function SettingsSheet() {
  const t = useT();
  const e = useExp();
  const lang = useApp((s) => s.lang);
  const setLang = useApp((s) => s.setLang);
  const world = useApp((s) => s.world);
  const meta = useApp((s) => s.meta);
  const [fps, setFps] = useState(perf.fps);
  const [size, setSize] = useState({ w: 6, h: 6 });
  useEffect(() => {
    const id = window.setInterval(() => setFps(perf.fps), 500);
    return () => window.clearInterval(id);
  }, []);
  const max = meta?.limits.grid_max ?? 20;
  return (
    <div>
      <Row label={t("x.set.theme")} hint={t("x.set.themeHint")}>
        <Toggle
          value={e.theme}
          options={[
            { v: "day" as const, label: <><Sun className="size-3.5" />{t("x.set.day")}</> },
            { v: "night" as const, label: <><Moon className="size-3.5" />{t("x.set.night")}</> },
          ]}
          onChange={(v) => e.setPref("theme", v)}
        />
      </Row>
      <Row label={t("x.set.render")} hint={e.webgl ? t("x.set.renderHint") : t("x.set.noWebgl")}>
        <Toggle value={e.lite || !e.webgl} disabled={!e.webgl} options={[{ v: false, label: t("x.set.3d") }, { v: true, label: t("x.set.2d") }]} onChange={(v) => e.setPref("lite", v)} />
      </Row>
      <Row label={t("x.set.quality")} hint={`${t("x.set.fps")}: ${e.lite || !e.webgl ? "—" : `${fps} fps`}`}>
        <Toggle value={e.quality} options={[{ v: "high" as const, label: t("x.set.high") }, { v: "balanced" as const, label: t("x.set.balanced") }]} onChange={(v) => e.setPref("quality", v)} />
      </Row>
      <Row label={t("x.set.sound")} hint={t("x.set.soundHint")}>
        <Toggle
          value={e.sound}
          options={[
            { v: false, label: <><VolumeX className="size-3.5" />{t("x.set.soundOff")}</> },
            { v: true, label: <><Volume2 className="size-3.5" />{t("x.set.soundOn")}</> },
          ]}
          onChange={(v) => {
            e.setPref("sound", v);
            if (v) window.setTimeout(() => sfx.add(), 30);
          }}
        />
      </Row>
      <Row label={t("x.set.lang")}>
        <Toggle value={lang} options={[{ v: "en" as const, label: "English" }, { v: "ar" as const, label: "العربية" }]} onChange={(v) => void setLang(v)} />
      </Row>
      {world === "user" && (
        <div className="py-3.5">
          <div className="eyebrow mb-2.5">{t("x.set.city")}</div>
          <div className="flex flex-wrap items-center gap-2">
            <label className="flex items-center gap-1.5 rounded-full bg-surface px-3 py-1.5 ring-1 ring-inset ring-line" dir="ltr">
              <input type="number" min={2} max={max} value={size.w} onChange={(ev) => setSize({ ...size, w: Math.max(2, Math.min(max, Number(ev.target.value) || 2)) })} className="num w-9 bg-transparent text-center text-[13px] outline-none" aria-label="width" />
              <span className="text-ink-3">×</span>
              <input type="number" min={2} max={max} value={size.h} onChange={(ev) => setSize({ ...size, h: Math.max(2, Math.min(max, Number(ev.target.value) || 2)) })} className="num w-9 bg-transparent text-center text-[13px] outline-none" aria-label="height" />
            </label>
            <button
              onClick={() => {
                void useApp.getState().newCity({ width: size.w, height: size.h });
                useExp.getState().setSheet(null);
              }}
              className="h-9 rounded-full px-3.5 text-[13px] font-medium ring-1 ring-inset ring-line-strong hover:bg-surface"
            >
              {t("x.set.newCity")}
            </button>
            <button
              onClick={() => {
                void useApp.getState().loadShowcase();
                useExp.getState().setSheet(null);
              }}
              className="h-9 rounded-full px-3.5 text-[13px] font-medium ring-1 ring-inset ring-line-strong hover:bg-surface"
            >
              {t("x.set.showcase")}
            </button>
            <button
              onClick={() => void useApp.getState().spawnTraffic(8)}
              className="h-9 rounded-full bg-ink px-3.5 text-[13px] font-medium text-white hover:bg-navy-3"
            >
              {t("x.set.traffic")}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

function About() {
  const t = useT();
  return (
    <div className="flex flex-col gap-4 text-[13px] leading-relaxed text-ink-2">
      <p>{t("x.about.body")}</p>
      <div>
        <div className="eyebrow mb-2">{t("x.about.keys")}</div>
        <ul className="flex flex-col gap-1.5">
          {(["x.about.k.tools", "x.about.k.layers", "x.about.k.play", "x.about.k.cmd", "x.about.k.present"] as const).map((k) => (
            <li key={k} className="num text-[12.5px] text-ink">
              {t(k)}
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
