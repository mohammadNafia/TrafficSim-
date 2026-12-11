// Floating interface around the city: brand + world, layer switcher, tool rail, camera dock,
// timeline with recorded snapshots, layer legends, hover tip and event "stories".
import { useEffect, useRef, useState, type ReactNode } from "react";
import { AnimatePresence, motion } from "motion/react";
import {
  Ambulance,
  CarFront,
  Clapperboard,
  Clock,
  Command,
  Construction,
  Cuboid,
  Ellipsis,
  FastForward,
  Flame,
  Map as MapIcon,
  Maximize,
  Minimize,
  MousePointer2,
  Network,
  Pause,
  Play,
  Presentation,
  Radio,
  RotateCcw,
  Route,
  Scan,
  Search,
  Settings,
  SkipForward,
  Square,
  Waypoints,
  ZoomIn,
  ZoomOut,
  Diamond,
  Gauge,
  SquareTerminal,
  BookOpen,
  Info,
  Check,
  TrafficCone,
} from "lucide-react";
import type { EventJson, Pos, StateJson } from "../api/types";
import { SPEEDS, useApp, fmtPos } from "../store";
import { cx } from "../components/ui";
import { useT, type AnyKey } from "../i18n/exp";
import { useLive } from "../live/client";
import { LivePill } from "./LivePanel";
import { useExp, useStageSim, type CamView, type Layer, type Sheet, type Tool } from "./store";
import { HEAT } from "../three/perf";
import { sfx } from "./sound";

// ----- primitives -------------------------------------------------------------------------------

export function Logo({ className = "size-7" }: { className?: string }) {
  return (
    <svg viewBox="0 0 32 32" className={className} aria-hidden>
      <rect width="32" height="32" rx="9" fill="#0B1020" />
      <path d="M8 11h16M8 21h16M11 8v16M21 8v16" stroke="#5a6275" strokeWidth="2" />
      <circle cx="21" cy="11" r="3" fill="#2442FF" />
      <circle cx="11" cy="21" r="3" fill="#FF6A1A" />
    </svg>
  );
}

export function Tip({ text, side = "bottom", children }: { text: string; side?: "bottom" | "top" | "start" | "end"; children: ReactNode }) {
  const [open, setOpen] = useState(false);
  const timer = useRef<number | undefined>(undefined);
  const show = () => {
    window.clearTimeout(timer.current);
    timer.current = window.setTimeout(() => setOpen(true), 300);
  };
  const hide = () => {
    window.clearTimeout(timer.current);
    setOpen(false);
  };
  const pos = {
    bottom: "top-full mt-2 left-1/2 -translate-x-1/2",
    top: "bottom-full mb-2 left-1/2 -translate-x-1/2",
    start: "end-full me-2 top-1/2 -translate-y-1/2",
    end: "start-full ms-2 top-1/2 -translate-y-1/2",
  }[side];
  return (
    <span className="relative inline-flex" onMouseEnter={show} onMouseLeave={hide} onFocus={show} onBlur={hide}>
      {children}
      {open && (
        <span role="tooltip" className={cx("pointer-events-none absolute z-[70] whitespace-nowrap rounded-md bg-ink px-2 py-1 text-[12px] font-medium text-white shadow-lens", pos)}>
          {text}
        </span>
      )}
    </span>
  );
}

export function HudButton({
  label,
  onClick,
  active,
  children,
  side = "bottom",
  kbd,
  disabled,
  className,
}: {
  label: string;
  onClick: () => void;
  active?: boolean;
  children: ReactNode;
  side?: "bottom" | "top" | "start" | "end";
  kbd?: string;
  disabled?: boolean;
  className?: string;
}) {
  return (
    <Tip text={kbd ? `${label} · ${kbd}` : label} side={side}>
      <button
        type="button"
        aria-label={label}
        aria-pressed={active}
        disabled={disabled}
        onClick={onClick}
        className={cx(
          "inline-flex size-9 items-center justify-center rounded-[11px] transition-[background-color,color,transform] duration-150 active:scale-95 disabled:opacity-35",
          active ? "bg-ink text-white" : "text-ink-2 hover:bg-subtle hover:text-ink",
          className,
        )}
      >
        {children}
      </button>
    </Tip>
  );
}

export const panel = "rounded-[18px] bg-surface shadow-pop ring-1 ring-ink/[0.06]";

// ----- top bar ----------------------------------------------------------------------------------

const LAYERS: { id: Layer; key: AnyKey; icon: typeof Flame }[] = [
  { id: "city", key: "x.layer.city", icon: Cuboid },
  { id: "heat", key: "x.layer.heat", icon: Flame },
  { id: "routes", key: "x.layer.routes", icon: Route },
  { id: "graph", key: "x.layer.graph", icon: Network },
  { id: "dijkstra", key: "x.layer.dijkstra", icon: Waypoints },
];

export function TopBar() {
  const t = useT();
  const sim = useStageSim();
  const world = useApp((s) => s.world);
  const lang = useApp((s) => s.lang);
  const setLang = useApp((s) => s.setLang);
  const layer = useExp((s) => s.layer);
  const setLayer = useExp((s) => s.setLayer);
  const setSheet = useExp((s) => s.setSheet);
  const setPalette = useExp((s) => s.setPalette);
  const scenario = useExp((s) => s.scenario);
  const replay = useExp((s) => s.replay);
  const [more, setMore] = useState(false);

  const startPresentation = () => window.dispatchEvent(new CustomEvent("exp:present"));

  return (
    <header className="pointer-events-none absolute inset-x-3 top-3 z-30 flex items-start justify-between gap-2 md:inset-x-4 md:top-4">
      {/* brand + world */}
      <div className={cx(panel, "pointer-events-auto flex h-12 items-center gap-2.5 ps-2 pe-3")}>
        <Logo />
        <div className="hidden leading-tight sm:block">
          <div className="text-[14px] font-semibold tracking-[-0.02em]">TrafficSim</div>
          <div className="text-[11px] text-ink-3">
            {scenario
              ? `${t("x.sc.running")} · ${scenario.scenario.title}`
              : world === "demo"
                ? t("x.world.demo")
                : world === "live"
                  ? t("x.world.live")
                  : t("x.world.sandbox")}
          </div>
        </div>
        {sim && (
          <div className="ms-1 flex items-center gap-2 rounded-full bg-subtle px-2.5 py-1 text-[12px]">
            <span className={cx("relative flex size-2", replay ? "" : "")}>
              {!replay && <span className="absolute inline-flex size-2 animate-ping rounded-full bg-go opacity-60" />}
              <span className={cx("relative inline-flex size-2 rounded-full", replay ? "bg-caution" : "bg-go")} />
            </span>
            <span className="text-ink-2">{t("x.minute")}</span>
            <span className="num font-medium" dir="ltr">
              {sim.minute}
            </span>
            <span className="hidden text-ink-3 md:inline">·</span>
            <span className="hidden md:inline">
              <span className="num font-medium">{sim.summary.active}</span> <span className="text-ink-2">{t("x.vehicles")}</span>
            </span>
          </div>
        )}
        {!scenario && <LivePill />}
      </div>

      {/* layers */}
      <nav aria-label={t("x.layers")} className={cx(panel, "pointer-events-auto absolute left-1/2 top-0 hidden h-12 -translate-x-1/2 items-center gap-0.5 p-1.5 lg:flex")}>
        {LAYERS.map((l, i) => (
          <Tip key={l.id} text={`${t(l.key)} · ${i + 1}`}>
            <button
              onClick={() => {
                setLayer(l.id);
                sfx.tap();
              }}
              aria-pressed={layer === l.id}
              className={cx(
                "relative inline-flex h-9 items-center gap-1.5 rounded-[11px] px-3 text-[13px] font-medium transition-colors",
                layer === l.id ? "text-white" : "text-ink-2 hover:bg-subtle hover:text-ink",
              )}
            >
              {layer === l.id && <motion.span layoutId="layer-pill" className="absolute inset-0 -z-0 rounded-[11px] bg-ink" transition={{ type: "spring", stiffness: 520, damping: 42 }} />}
              <l.icon className="relative size-4" />
              <span className="relative">{t(l.key)}</span>
            </button>
          </Tip>
        ))}
      </nav>

      {/* actions */}
      <div className={cx(panel, "pointer-events-auto flex h-12 items-center gap-0.5 p-1.5")}>
        <button
          onClick={() => setPalette(true)}
          className="hidden h-9 items-center gap-2 rounded-[11px] px-3 text-[13px] text-ink-3 ring-1 ring-inset ring-line hover:text-ink md:inline-flex"
        >
          <Search className="size-4" />
          <span className="hidden xl:inline">{t("x.menu.command")}</span>
          <kbd className="num rounded bg-subtle px-1.5 text-[11px] text-ink-2">⌘K</kbd>
        </button>
        <HudButton label={t("x.menu.command")} onClick={() => setPalette(true)} className="md:hidden">
          <Command className="size-4" />
        </HudButton>
        <span className="hidden sm:contents">
          <HudButton label={t("x.menu.scenarios")} onClick={() => setSheet("scenarios")}>
            <Clapperboard className="size-4" />
          </HudButton>
          <HudButton label={t("x.menu.present")} kbd="Shift P" onClick={startPresentation}>
            <Presentation className="size-4" />
          </HudButton>
        </span>
        <Tip text={t("x.set.lang")}>
          <button
            onClick={() => void setLang(lang === "en" ? "ar" : "en")}
            className="inline-flex h-9 min-w-9 items-center justify-center rounded-[11px] px-2 text-[13px] font-medium text-ink-2 hover:bg-subtle hover:text-ink"
            lang={lang === "en" ? "ar" : "en"}
            aria-label={lang === "en" ? "العربية" : "English"}
          >
            {lang === "en" ? "ع" : "EN"}
          </button>
        </Tip>
        <HudButton label={t("x.menu.settings")} onClick={() => setSheet("settings")}>
          <Settings className="size-4" />
        </HudButton>
        <div className="relative">
          <HudButton label={t("x.menu.more")} onClick={() => setMore(!more)} active={more}>
            <Ellipsis className="size-4" />
          </HudButton>
          <AnimatePresence>
            {more && (
              <motion.div
                initial={{ opacity: 0, y: -4, scale: 0.98 }}
                animate={{ opacity: 1, y: 0, scale: 1 }}
                exit={{ opacity: 0, y: -4 }}
                transition={{ duration: 0.14 }}
                className={cx(panel, "absolute end-0 top-full mt-2 w-56 p-1.5")}
                onMouseLeave={() => setMore(false)}
              >
                <div className="sm:hidden">
                  <button
                    onClick={() => {
                      setSheet("scenarios");
                      setMore(false);
                    }}
                    className="flex h-9 w-full items-center gap-2.5 rounded-[10px] px-2.5 text-[13.5px] text-ink-2 hover:bg-subtle hover:text-ink"
                  >
                    <Clapperboard className="size-4 text-ink-3" />
                    {t("x.menu.scenarios")}
                  </button>
                  <button
                    onClick={() => {
                      setMore(false);
                      startPresentation();
                    }}
                    className="flex h-9 w-full items-center gap-2.5 rounded-[10px] px-2.5 text-[13.5px] text-ink-2 hover:bg-subtle hover:text-ink"
                  >
                    <Presentation className="size-4 text-ink-3" />
                    {t("x.menu.present")}
                  </button>
                </div>
                {(
                  [
                    ["analytics", "x.menu.analytics", Gauge],
                    ["console", "x.menu.console", SquareTerminal],
                    ["guide", "x.menu.guide", BookOpen],
                    ["about", "x.menu.about", Info],
                  ] as [Sheet, AnyKey, typeof Gauge][]
                ).map(([sheet, key, Icon]) => (
                  <button
                    key={sheet}
                    onClick={() => {
                      setSheet(sheet);
                      setMore(false);
                    }}
                    className="flex h-9 w-full items-center gap-2.5 rounded-[10px] px-2.5 text-[13.5px] text-ink-2 hover:bg-subtle hover:text-ink"
                  >
                    <Icon className="size-4 text-ink-3" />
                    {t(key)}
                  </button>
                ))}
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </div>
    </header>
  );
}

/** Compact layer switcher for narrow screens (shown above the timeline). */
export function MobileLayers() {
  const t = useT();
  const layer = useExp((s) => s.layer);
  const setLayer = useExp((s) => s.setLayer);
  return (
    <div className={cx(panel, "no-scrollbar pointer-events-auto flex max-w-full gap-0.5 overflow-x-auto p-1 lg:hidden")}>
      {LAYERS.map((l) => (
        <button
          key={l.id}
          onClick={() => setLayer(l.id)}
          aria-pressed={layer === l.id}
          className={cx("inline-flex h-8 shrink-0 items-center gap-1.5 rounded-[10px] px-2.5 text-[12.5px] font-medium", layer === l.id ? "bg-ink text-white" : "text-ink-2")}
        >
          <l.icon className="size-3.5" />
          {t(l.key)}
        </button>
      ))}
    </div>
  );
}

// ----- tools + camera -----------------------------------------------------------------------------

const TOOLS: { id: Tool; key: AnyKey; icon: typeof CarFront; kbd: string }[] = [
  { id: "select", key: "x.tool.select", icon: MousePointer2, kbd: "V" },
  { id: "add", key: "x.tool.add", icon: CarFront, kbd: "A" },
  { id: "close", key: "x.tool.close", icon: Construction, kbd: "R" },
  { id: "path", key: "x.tool.path", icon: Route, kbd: "P" },
];

export function ToolRail({ readOnly }: { readOnly: boolean }) {
  const t = useT();
  const tool = useExp((s) => s.tool);
  const setTool = useExp((s) => s.setTool);
  const camView = useExp((s) => s.camView);
  const camera = useExp((s) => s.camera);
  const lite = useExp((s) => s.lite);
  const webgl = useExp((s) => s.webgl);
  const layer = useExp((s) => s.layer);
  const flat = lite || !webgl || layer === "graph";
  const [full, setFull] = useState(!!document.fullscreenElement);
  useEffect(() => {
    const on = () => setFull(!!document.fullscreenElement);
    document.addEventListener("fullscreenchange", on);
    return () => document.removeEventListener("fullscreenchange", on);
  }, []);
  const views: { id: CamView; key: AnyKey; icon: typeof Cuboid }[] = [
    { id: "perspective", key: "x.cam.perspective", icon: Cuboid },
    { id: "iso", key: "x.cam.iso", icon: Diamond },
    { id: "top", key: "x.cam.top", icon: Square },
  ];
  return (
    <div className="pointer-events-none absolute start-3 top-1/2 z-20 flex -translate-y-1/2 flex-col gap-2 md:start-4">
      <div className={cx(panel, "pointer-events-auto flex flex-col gap-0.5 p-1.5")} role="toolbar" aria-label={t("x.tools")}>
        {TOOLS.map((x) => (
          <HudButton
            key={x.id}
            label={t(x.key)}
            kbd={x.kbd}
            side="end"
            active={tool === x.id}
            disabled={readOnly && x.id !== "select"}
            onClick={() => {
              setTool(x.id);
              sfx.tap();
            }}
          >
            <x.icon className="size-[18px]" />
          </HudButton>
        ))}
      </div>
      {!flat && (
        <div className={cx(panel, "pointer-events-auto hidden flex-col gap-0.5 p-1.5 sm:flex")}>
          {views.map((v) => (
            <HudButton key={v.id} label={t(v.key)} side="end" active={camView === v.id} onClick={() => camera({ kind: "view", view: v.id })}>
              <v.icon className="size-4" />
            </HudButton>
          ))}
          <div className="mx-2 my-1 h-px bg-line" />
          <HudButton label={t("x.cam.fit")} kbd="F" side="end" onClick={() => camera({ kind: "fit" })}>
            <Scan className="size-4" />
          </HudButton>
          <HudButton label={t("x.cam.cinematic")} side="end" onClick={() => camera({ kind: "cinematic" })}>
            <Clapperboard className="size-4" />
          </HudButton>
          <HudButton label={t("x.cam.zoomIn")} kbd="+" side="end" onClick={() => camera({ kind: "zoom", factor: 0.75 })}>
            <ZoomIn className="size-4" />
          </HudButton>
          <HudButton label={t("x.cam.zoomOut")} kbd="−" side="end" onClick={() => camera({ kind: "zoom", factor: 1.33 })}>
            <ZoomOut className="size-4" />
          </HudButton>
          <HudButton
            label={t("x.cam.fullscreen")}
            side="end"
            active={full}
            onClick={() => (document.fullscreenElement ? void document.exitFullscreen() : void document.documentElement.requestFullscreen?.())}
          >
            {full ? <Minimize className="size-4" /> : <Maximize className="size-4" />}
          </HudButton>
        </div>
      )}
    </div>
  );
}

// ----- timeline ---------------------------------------------------------------------------------

const MARK: Partial<Record<EventJson["kind"], string>> = {
  road_closed: "#FF6A1A",
  road_opened: "#12A150",
  priority: "#E5484D",
  vehicle_added: "#2442FF",
};

export function Timeline() {
  const t = useT();
  const sim = useApp((s) => s.sim);
  const world = useApp((s) => s.world);
  const playing = useApp((s) => s.playing);
  const setPlaying = useApp((s) => s.setPlaying);
  const speed = useApp((s) => s.speed);
  const setSpeed = useApp((s) => s.setSpeed);
  const tick = useApp((s) => s.tick);
  const run = useApp((s) => s.run);
  const busy = useApp((s) => s.busy);
  const ask = useApp((s) => s.ask);
  const reset = useApp((s) => s.reset);
  const loadShowcase = useApp((s) => s.loadShowcase);
  const snapshots = useExp((s) => s.snapshots);
  const replay = useExp((s) => s.replay);
  const setReplay = useExp((s) => s.setReplay);
  const role = useLive((s) => s.you?.role);
  if (!sim) return null;
  // In the shared live city only the host moves the clock; guests can still replay recordings.
  const locked = world === "live" && role !== "host";
  const speeds = world === "live" ? SPEEDS.filter((s) => s <= 4) : SPEEDS;
  const lockTip = (text: string) => (locked ? t("x.live.hostTime") : text);

  const first = snapshots[0]?.minute ?? sim.minute;
  const last = snapshots[snapshots.length - 1]?.minute ?? sim.minute;
  const span = Math.max(1, last - first);
  const current = replay ? replay.minute : sim.minute;
  const markers = sim.events.filter((e) => MARK[e.kind] && e.minute >= first && e.minute <= last).slice(-40);

  const scrubTo = (value: number) => {
    // Snap to the closest recorded minute.
    let best = snapshots[snapshots.length - 1];
    for (const s of snapshots) if (Math.abs(s.minute - value) < Math.abs(best.minute - value)) best = s;
    if (!best || best.minute === sim.minute) setReplay(null);
    else {
      if (world !== "live") setPlaying(false);
      setReplay(best);
    }
  };

  const btn = "inline-flex h-9 items-center justify-center gap-1.5 rounded-full px-2.5 text-[13px] font-medium text-white/80 transition-colors hover:bg-white/10 hover:text-white disabled:opacity-35";

  return (
    <div className="pointer-events-auto flex w-full max-w-[760px] flex-col gap-1.5">
      <AnimatePresence>
        {replay && (
          <motion.div
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 6 }}
            className="mx-auto flex items-center gap-3 rounded-full bg-caution-tint px-3 py-1.5 text-[12.5px] text-ink ring-1 ring-caution/30"
            role="status"
          >
            <Clock className="size-3.5 text-caution" />
            <span>{t("x.time.replayNote", { m: replay.minute })}</span>
            <button onClick={() => setReplay(null)} className="rounded-full bg-ink px-2.5 py-0.5 text-[12px] font-medium text-white">
              {t("x.time.back")}
            </button>
          </motion.div>
        )}
      </AnimatePresence>
      <div className="flex items-center gap-1 rounded-[22px] bg-navy p-1.5 text-white shadow-pop ring-1 ring-white/5">
        <Tip text={lockTip(`${playing ? t("play.pause") : t("play.play")} · Space`)} side="top">
          <button
            onClick={() => {
              if (replay) setReplay(null);
              setPlaying(!playing);
            }}
            disabled={busy || locked}
            aria-label={playing ? t("play.pause") : t("play.play")}
            className={cx(
              "inline-flex size-9 items-center justify-center rounded-full transition-colors",
              playing ? "bg-white text-ink hover:bg-white/90" : "bg-cobalt text-white hover:bg-cobalt-600",
            )}
          >
            {playing ? <Pause className="size-4" fill="currentColor" /> : <Play className="size-4 translate-x-px" fill="currentColor" />}
          </button>
        </Tip>
        <Tip text={lockTip(`${t("play.step")} · →`)} side="top">
          <button className={btn} disabled={playing || busy || !!replay || locked} onClick={() => void tick(1)} aria-label={t("play.step")}>
            <SkipForward className="size-4" />
            <span className="num hidden text-[12px] sm:inline">+1</span>
          </button>
        </Tip>

        {/* scrubber over recorded snapshots */}
        <div className="relative mx-1 flex min-w-0 flex-1 items-center gap-2">
          <span className="num shrink-0 text-[12px] text-white/60" dir="ltr">
            {current}
          </span>
          <div className="relative h-9 min-w-[60px] flex-1" dir="ltr">
            <div className="absolute inset-x-0 top-1/2 h-1 -translate-y-1/2 rounded-full bg-white/12" />
            <div
              className={cx("absolute start-0 top-1/2 h-1 -translate-y-1/2 rounded-full", replay ? "bg-caution" : "bg-cobalt-soft")}
              style={{ width: `${((current - first) / span) * 100}%` }}
            />
            {markers.map((e) => (
              <span
                key={e.id}
                className="pointer-events-none absolute top-1/2 size-1.5 -translate-x-1/2 translate-y-[5px] rounded-full"
                style={{ left: `${((e.minute - first) / span) * 100}%`, background: MARK[e.kind] }}
                title={e.text}
              />
            ))}
            <input
              type="range"
              min={first}
              max={last}
              step={1}
              value={current}
              disabled={snapshots.length < 2}
              onChange={(e) => scrubTo(Number(e.target.value))}
              aria-label={t("x.time.scrub")}
              className="timeline-range absolute inset-0 h-full w-full"
            />
          </div>
          <span className={cx("flex shrink-0 items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-medium", replay ? "bg-caution/20 text-caution" : "bg-white/10 text-white/80")}>
            {replay ? <Clock className="size-3" /> : <Radio className="size-3" />}
            <span className="hidden sm:inline">{replay ? t("x.time.replay") : t("x.time.live")}</span>
          </span>
        </div>

        <div className="hidden items-center gap-0.5 rounded-full bg-white/[0.06] p-0.5 md:flex" role="radiogroup" aria-label={t("play.speed")} dir="ltr">
          {speeds.map((s) => (
            <button
              key={s}
              role="radio"
              aria-checked={speed === s}
              disabled={locked}
              title={locked ? t("x.live.hostTime") : undefined}
              onClick={() => setSpeed(s)}
              className={cx("num h-8 rounded-full disabled:cursor-not-allowed px-2 text-[11.5px] transition-colors", speed === s ? "bg-white text-ink" : "text-white/60 hover:text-white")}
            >
              {s}×
            </button>
          ))}
        </div>
        <Tip text={t("x.time.run")} side="top">
          <button className={btn} disabled={playing || busy || !sim.summary.active || !!replay || world === "live"} onClick={() => void run()} aria-label={t("x.time.run")}>
            <FastForward className="size-4" />
          </button>
        </Tip>
        <Tip text={lockTip(t("x.time.restart"))} side="top">
          <button
            className={btn}
            aria-label={t("x.time.restart")}
            disabled={busy || locked}
            onClick={() =>
              world === "demo"
                ? void loadShowcase()
                : ask({
                    title: t("city.confirmResetTitle"),
                    body: t("city.confirmResetBody", { count: sim.summary.total }),
                    confirmLabel: t("play.reset"),
                    danger: true,
                    onConfirm: async () => {
                      setReplay(null);
                      await reset();
                    },
                  })
            }
          >
            <RotateCcw className="size-4" />
          </button>
        </Tip>
      </div>
    </div>
  );
}

// ----- legends ------------------------------------------------------------------------------------

export function Legend() {
  const t = useT();
  const layer = useExp((s) => s.layer);
  const changed = useExp((s) => s.routesChanged);
  const body = (title: AnyKey, text: AnyKey, extra: ReactNode) => (
    <motion.div
      key={layer}
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: 8 }}
      className={cx(panel, "pointer-events-auto w-[268px] p-3.5")}
    >
      <div className="eyebrow">{t(title)}</div>
      <p className="mt-1.5 text-[12px] leading-relaxed text-ink-2">{t(text)}</p>
      <div className="mt-2.5">{extra}</div>
    </motion.div>
  );
  return (
    <AnimatePresence mode="wait">
      {layer === "heat" &&
        body(
          "x.heat.title",
          "x.heat.body",
          <div>
            <div className="flex items-center gap-1" dir="ltr">
              {HEAT.map((c, i) => (
                <div key={c} className="flex flex-1 flex-col items-center gap-1">
                  <span className="h-2.5 w-full rounded-sm" style={{ background: c }} />
                  <span className="num text-[10.5px] text-ink-3">{i === 4 ? "4+" : i}</span>
                </div>
              ))}
            </div>
            <div className="mt-2 flex gap-3 text-[11.5px] text-ink-2">
              <span className="flex items-center gap-1.5">
                <span className="h-3 w-1.5 rounded-sm bg-stop" /> {t("x.heat.full")}
              </span>
              <span className="flex items-center gap-1.5">
                <span className="h-1.5 w-3 rounded-sm bg-ink" /> {t("x.heat.closed")}
              </span>
            </div>
          </div>,
        )}
      {layer === "routes" &&
        body(
          "x.routes.title",
          "x.routes.body",
          <div className="flex gap-3 text-[11.5px] text-ink-2">
            <span className="flex items-center gap-1.5">
              <span className="h-0.5 w-4 rounded bg-cobalt" /> {t("legend.planned")}
            </span>
            <span className="flex items-center gap-1.5">
              <span className="h-0.5 w-4 rounded border-t-2 border-dashed border-ink" /> {t("x.routes.changed")}
              {changed.size > 0 && <span className="num">({changed.size})</span>}
            </span>
          </div>,
        )}
      {layer === "graph" &&
        body(
          "x.graph.title",
          "x.graph.body",
          <div className="flex gap-3 text-[11.5px] text-ink-2">
            {(["#12A150", "#F0A500", "#E5484D"] as const).map((c) => (
              <span key={c} className="size-2.5 rounded-full" style={{ background: c }} />
            ))}
            <span className="num">3′ · 1/5 = {t("insp.travelTime")} · {t("insp.load")}/{t("insp.capacity")}</span>
          </div>,
        )}
    </AnimatePresence>
  );
}

// ----- hover tip -------------------------------------------------------------------------------

export function HoverTip({ sim }: { sim: StateJson }) {
  const t = useT();
  const hover = useExp((s) => s.hover);
  if (!hover) return null;
  let text = "";
  let tone: "go" | "stop" | "caution" | "cobalt" | "orange" = "cobalt";
  if (hover.kind === "vehicle") {
    const v = sim.vehicles.find((x) => x.name === hover.id);
    if (!v) return null;
    text = t("x.hover.vehicle", { name: v.name, status: v.status });
    tone = v.priority ? "orange" : "cobalt";
  } else if (hover.kind === "crossroad") {
    const [x, y] = hover.id.split(",").map(Number);
    const c = sim.crossroads.find((k) => k.x === x && k.y === y);
    if (!c) return null;
    text = t("x.hover.crossroad", { x, y, n: c.waiting });
    tone = c.waiting ? "caution" : "go";
  } else {
    const [a, b] = hover.id.split("|").map((p) => p.split(",").map(Number) as Pos);
    const s = sim.streets.find((k) => k.from[0] === a[0] && k.from[1] === a[1] && k.to[0] === b[0] && k.to[1] === b[1]);
    if (!s) return null;
    text = s.closed ? t("x.hover.roadClosed", { a: fmtPos(a), b: fmtPos(b) }) : t("x.hover.road", { a: fmtPos(a), b: fmtPos(b), t: s.travelTime, load: s.load, cap: s.capacity });
    tone = s.closed ? "orange" : "cobalt";
  }
  const dot = { go: "bg-go", stop: "bg-stop", caution: "bg-caution", cobalt: "bg-cobalt", orange: "bg-orange" }[tone];
  return (
    <div
      className="pointer-events-none fixed z-[60] flex max-w-[320px] items-center gap-2 rounded-full bg-ink px-3 py-1.5 text-[12px] font-medium text-white shadow-lens"
      style={{ left: hover.x + 14, top: hover.y + 14 }}
      dir="auto"
    >
      <span className={cx("size-1.5 shrink-0 rounded-full", dot)} />
      <span className="truncate">{text}</span>
    </div>
  );
}

// ----- stories: short notices for the events that change the city ------------------------------

export function Stories() {
  const t = useT();
  const sim = useApp((s) => s.sim);
  const [items, setItems] = useState<(EventJson & { at: number })[]>([]);
  const seen = useRef<{ id: string; last: number }>({ id: "", last: 0 });

  useEffect(() => {
    if (!sim) return;
    if (seen.current.id !== sim.id) {
      seen.current = { id: sim.id, last: sim.lastEventId };
      setItems([]);
      return;
    }
    const fresh = sim.events.filter((e) => e.id > seen.current.last && (e.kind === "road_closed" || e.kind === "road_opened" || e.kind === "priority"));
    seen.current.last = sim.lastEventId;
    const arrived = sim.events.filter((e) => e.id > seen.current.last - 50 && e.kind === "arrived" && e.minute === sim.minute);
    if (arrived.length) sfx.arrive();
    if (fresh.some((e) => e.kind === "priority")) sfx.siren();
    if (!fresh.length) return;
    const now = Date.now();
    // Keep it calm: one card per kind (the newest), at most two on screen.
    setItems((prev) => {
      const next = [...prev];
      for (const e of fresh) {
        const i = next.findIndex((x) => x.kind === e.kind);
        if (i >= 0) next.splice(i, 1);
        next.push({ ...e, at: now });
      }
      return next.slice(-2);
    });
  }, [sim]);

  useEffect(() => {
    if (!items.length) return;
    const timer = window.setTimeout(() => setItems((prev) => prev.filter((x) => Date.now() - x.at < 5200)), 5400);
    return () => window.clearTimeout(timer);
  }, [items]);

  const meta: Record<string, { key: AnyKey; icon: typeof TrafficCone; color: string }> = {
    road_closed: { key: "x.story.closed", icon: TrafficCone, color: "text-orange" },
    road_opened: { key: "x.story.opened", icon: Check, color: "text-go" },
    priority: { key: "x.story.priority", icon: Ambulance, color: "text-stop" },
  };
  return (
    <div className="pointer-events-none flex flex-col items-end gap-2" aria-live="polite">
      <AnimatePresence initial={false}>
        {items.map((e) => {
          const m = meta[e.kind];
          return (
            <motion.div
              key={e.id}
              layout
              initial={{ opacity: 0, x: 16 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, scale: 0.96 }}
              className={cx(panel, "flex w-[300px] items-start gap-2.5 p-3")}
            >
              <m.icon className={cx("mt-0.5 size-4 shrink-0", m.color)} />
              <div className="min-w-0">
                <div className="text-[11px] font-medium text-ink-3">
                  {t(m.key)} · {t("x.minute")} <span className="num">{e.minute}</span>
                </div>
                <div className="mt-0.5 text-[12.5px] leading-snug text-ink" dir="auto">
                  {e.text}
                </div>
              </div>
            </motion.div>
          );
        })}
      </AnimatePresence>
    </div>
  );
}

export { MapIcon };
