import { useEffect, useRef, useState, type ReactNode } from "react";
import { AnimatePresence, motion } from "motion/react";
import { Flame, Hash, Layers, Maximize2, Minimize2, Minus, Plus, Scan, X } from "lucide-react";
import type { StateJson } from "../api/types";
import { useApp } from "../store";
import { IconButton, cx } from "../components/ui";
import { CityMap, type CityMapProps, type Highlight, type MapSelection } from "./CityMap";

export function MapCard({
  sim,
  highlight,
  selection,
  onSelect,
  overlay,
  footer,
  className,
  animSeconds,
  padBottom,
}: {
  sim: StateJson;
  highlight?: Highlight;
  selection: MapSelection;
  onSelect?: (s: MapSelection) => void;
  overlay?: ReactNode;
  footer?: ReactNode;
  className?: string;
  animSeconds?: number;
  padBottom?: number;
}) {
  const lang = useApp((s) => s.lang);
  const t = useApp((s) => s.t);
  const pick = useApp((s) => s.pick);
  const toolActive = useApp((s) => (s.view === "workspace" && s.rightTab === "add" && !s.selection) || s.view === "path");
  const pickCrossroad = useApp((s) => s.pickCrossroad);
  const setPick = useApp((s) => s.setPick);
  const globalCommand = useApp((s) => s.mapCommand);
  const speed = useApp((s) => s.speed);
  const playing = useApp((s) => s.playing);
  const ref = useRef<HTMLDivElement>(null);
  const [full, setFull] = useState(false);
  const [heat, setHeat] = useState(true);
  const [labels, setLabels] = useState(true);
  const [legend, setLegend] = useState(false);
  const [command, setCommand] = useState<CityMapProps["command"]>(null);

  useEffect(() => {
    if (globalCommand) setCommand(globalCommand);
  }, [globalCommand]);

  useEffect(() => {
    const onChange = () => setFull(document.fullscreenElement === ref.current);
    document.addEventListener("fullscreenchange", onChange);
    return () => document.removeEventListener("fullscreenchange", onChange);
  }, []);

  const toggleFull = () => {
    if (document.fullscreenElement) void document.exitFullscreen();
    else void ref.current?.requestFullscreen?.();
  };
  const doMap = (kind: "fit" | "zoomIn" | "zoomOut") => setCommand({ kind, n: (command?.n ?? 0) + 1 + Math.random() });

  // Vehicles glide between two engine states in (a bit less than) one playback interval.
  const seconds = animSeconds ?? (playing ? Math.min(0.85 / speed, 0.75) : 0.55);
  const pickText =
    pick === "start" ? t("map.pickStart") : pick === "destination" ? t("map.pickDestination") : pick === "from" ? t("map.pickFrom") : pick === "to" ? t("map.pickTo") : null;

  return (
    <div ref={ref} className={cx("card relative flex min-h-0 flex-col overflow-hidden", full && "rounded-none", className)}>
      <div className="relative min-h-0 flex-1">
        <CityMap
          sim={sim}
          lang={lang}
          selection={selection}
          onSelect={onSelect}
          onPick={pickCrossroad}
          picking={!!pick || toolActive}
          highlight={highlight}
          heat={heat}
          labels={labels}
          animSeconds={seconds}
          command={command}
          padBottom={padBottom}
        />

        {/* Map controls (always physical left/right: the map itself is not mirrored) */}
        <div className="absolute end-3 top-3 flex flex-col gap-1 rounded-full bg-surface/95 p-1 shadow-lens ring-1 ring-line backdrop-blur">
          <IconButton label={t("map.zoomIn")} onClick={() => doMap("zoomIn")}>
            <Plus className="size-4" />
          </IconButton>
          <IconButton label={t("map.zoomOut")} onClick={() => doMap("zoomOut")}>
            <Minus className="size-4" />
          </IconButton>
          <IconButton label={t("map.fit")} onClick={() => doMap("fit")}>
            <Scan className="size-4" />
          </IconButton>
          <div className="mx-auto my-0.5 h-px w-4 bg-line" />
          <IconButton label={t("map.heat")} active={heat} onClick={() => setHeat(!heat)}>
            <Flame className="size-4" />
          </IconButton>
          <IconButton label={t("map.labels")} active={labels} onClick={() => setLabels(!labels)}>
            <Hash className="size-4" />
          </IconButton>
          <IconButton label={t("legend.title")} active={legend} onClick={() => setLegend(!legend)}>
            <Layers className="size-4" />
          </IconButton>
          <div className="mx-auto my-0.5 h-px w-4 bg-line" />
          <IconButton label={full ? t("map.exitFullscreen") : t("map.fullscreen")} onClick={toggleFull}>
            {full ? <Minimize2 className="size-4" /> : <Maximize2 className="size-4" />}
          </IconButton>
        </div>

        <AnimatePresence>{legend && <Legend onClose={() => setLegend(false)} />}</AnimatePresence>

        <AnimatePresence>
          {pickText && (
            <motion.div
              initial={{ opacity: 0, y: -8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              className="absolute start-1/2 top-3 flex -translate-x-1/2 items-center gap-2 rounded-full bg-ink py-1.5 pe-1.5 ps-3.5 text-[13px] text-white shadow-pop rtl:translate-x-1/2"
              role="status"
            >
              <span className="relative flex size-2">
                <span className="absolute inline-flex size-full animate-ping rounded-full bg-cobalt-soft opacity-75" />
                <span className="relative inline-flex size-2 rounded-full bg-cobalt-soft" />
              </span>
              {pickText}
              <button
                onClick={() => setPick(null)}
                aria-label={t("common.cancel")}
                className="flex size-6 items-center justify-center rounded-full hover:bg-white/15"
              >
                <X className="size-3.5" />
              </button>
            </motion.div>
          )}
        </AnimatePresence>

        {overlay}
      </div>
      {footer}
      <div className="flex items-center justify-between gap-3 border-t border-line px-4 py-2">
        <p className="caption truncate">{t("map.fig", { w: sim.width, h: sim.height })}</p>
        <p className="caption hidden shrink-0 sm:block">{t("map.hint")}</p>
      </div>
    </div>
  );
}

function Legend({ onClose }: { onClose: () => void }) {
  const t = useApp((s) => s.t);
  const Row = ({ icon, label }: { icon: ReactNode; label: string }) => (
    <li className="flex items-center gap-2.5 py-1 text-[12.5px] text-ink-2">
      <span className="flex w-7 shrink-0 justify-center">{icon}</span>
      {label}
    </li>
  );
  return (
    <motion.div
      initial={{ opacity: 0, x: 8 }}
      animate={{ opacity: 1, x: 0 }}
      exit={{ opacity: 0, x: 8 }}
      transition={{ duration: 0.18 }}
      className="absolute end-16 top-3 w-[248px] rounded-[14px] bg-surface p-3.5 shadow-lens ring-1 ring-line"
    >
      <div className="mb-1 flex items-center justify-between">
        <span className="eyebrow">{t("legend.title")}</span>
        <button onClick={onClose} aria-label={t("common.close")} className="flex size-6 items-center justify-center rounded-full text-ink-3 hover:bg-subtle hover:text-ink">
          <X className="size-3.5" />
        </button>
      </div>
      <ul>
        <Row icon={<span className="h-[6px] w-[11px] rounded-[2px] bg-cobalt" />} label={t("legend.regular")} />
        <Row icon={<span className="h-[6px] w-[11px] rounded-[2px] bg-orange" />} label={t("legend.priority")} />
        <Row
          icon={
            <span className="flex gap-[3px]">
              <span className="h-[5px] w-[7px] rounded-[2px] bg-cobalt" />
              <span className="h-[5px] w-[7px] rounded-[2px] bg-cobalt" />
              <span className="rounded-full bg-ink px-[3px] font-mono text-[7px] leading-[7px] text-white">+</span>
            </span>
          }
          label={t("legend.queue")}
        />
        <Row
          icon={
            <span className="flex gap-1">
              <span className="size-2 rounded-full bg-go ring-2 ring-ink" />
              <span className="size-2 rounded-full bg-caution ring-2 ring-ink" />
              <span className="size-2 rounded-full bg-stop ring-2 ring-ink" />
            </span>
          }
          label={t("legend.lights")}
        />
        <Row icon={<span className="h-2.5 w-6 rounded-[2px] bg-[repeating-linear-gradient(45deg,#ff6a1a_0_2px,#fff0e7_2px_5px)]" />} label={t("legend.closed")} />
        <Row icon={<span className="h-0 w-6 border-t-2 border-dashed border-cobalt" />} label={t("legend.planned")} />
        <Row icon={<span className="h-[3px] w-6 rounded bg-ink/55" />} label={t("legend.completed")} />
        <Row icon={<span className="size-3 rounded-full border-2 border-ink" />} label={t("legend.start")} />
        <Row icon={<span className="size-3 rounded-full rounded-br-none bg-cobalt" />} label={t("legend.destination")} />
        <Row icon={<span className="h-2 w-6 rounded bg-gradient-to-r from-cobalt-soft via-cobalt to-orange opacity-60" />} label={t("legend.load")} />
      </ul>
    </motion.div>
  );
}
