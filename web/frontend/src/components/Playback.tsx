import { useEffect, useState } from "react";
import { FastForward, Pause, Play, RotateCcw, SkipForward } from "lucide-react";
import { SPEEDS, useApp } from "../store";
import { cx, Tooltip } from "./ui";

/** Drives "Play": one engine tick per interval. Speed changes only the interval. */
export function usePlayback() {
  const playing = useApp((s) => s.playing);
  const world = useApp((s) => s.world);
  useEffect(() => {
    // The shared live city is ticked by the server, never by a browser.
    if (!playing || world === "live") return;
    let cancelled = false;
    const sleep = (ms: number) => new Promise((r) => window.setTimeout(r, ms));
    (async () => {
      while (!cancelled && useApp.getState().playing) {
        const started = performance.now();
        const before = useApp.getState().sim;
        const after = await useApp.getState().tick(1);
        if (!after) {
          useApp.getState().setPlaying(false);
          break;
        }
        if (before && before.summary.active > 0 && after.summary.active === 0) {
          useApp.getState().setPlaying(false);
          useApp.getState().toast("success", useApp.getState().t("play.allArrived"));
          break;
        }
        const interval = 1000 / useApp.getState().speed;
        await sleep(Math.max(0, interval - (performance.now() - started)));
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [playing, world]);
}

export function useShortcuts() {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement;
      if (target.closest("input, textarea, select, [contenteditable=true]")) return;
      if (e.metaKey || e.ctrlKey || e.altKey) return;
      const s = useApp.getState();
      if (s.confirm) return;
      if (s.view === "console") return;
      if (e.code === "Space") {
        if (target.closest("button")) return;
        e.preventDefault();
        if (s.view === "workspace" || s.view === "path") s.setPlaying(!s.playing);
      } else if (e.key === "." || e.key === "ArrowRight") {
        if (s.view === "workspace" && !s.playing) {
          e.preventDefault();
          void s.tick(1);
        }
      } else if (e.key === "f" || e.key === "F") {
        s.mapDo("fit");
      } else if (e.key === "+" || e.key === "=") {
        s.mapDo("zoomIn");
      } else if (e.key === "-") {
        s.mapDo("zoomOut");
      } else if (e.key === "Escape") {
        if (s.pick) s.setPick(null);
        else s.select(null);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);
}

export function PlaybackBar() {
  const t = useApp((s) => s.t);
  const playing = useApp((s) => s.playing);
  const setPlaying = useApp((s) => s.setPlaying);
  const speed = useApp((s) => s.speed);
  const setSpeed = useApp((s) => s.setSpeed);
  const tick = useApp((s) => s.tick);
  const run = useApp((s) => s.run);
  const busy = useApp((s) => s.busy);
  const meta = useApp((s) => s.meta);
  const ask = useApp((s) => s.ask);
  const reset = useApp((s) => s.reset);
  const sim = useApp((s) => s.sim);
  const [n, setN] = useState(5);
  const max = meta?.limits.minutes_max ?? 1000;
  const runLimit = meta?.limits.run_limit_default ?? 100;

  const btn = "inline-flex h-9 items-center gap-1.5 rounded-full px-3 text-[13px] font-medium text-white/85 transition-colors hover:bg-white/10 hover:text-white disabled:opacity-40";

  return (
    <div className="pointer-events-auto flex max-w-full flex-wrap items-center gap-1 rounded-[22px] bg-navy p-1.5 text-white shadow-pop ring-1 ring-white/5">
      <Tooltip text={`${playing ? t("play.pause") : t("play.play")} · Space`}>
        <button
          onClick={() => setPlaying(!playing)}
          disabled={busy}
          aria-label={playing ? t("play.pause") : t("play.play")}
          className={cx(
            "inline-flex h-9 items-center gap-2 rounded-full ps-3 pe-4 text-[13.5px] font-medium transition-colors",
            playing ? "bg-white text-ink hover:bg-white/90" : "bg-cobalt text-white hover:bg-cobalt-600",
          )}
        >
          {playing ? <Pause className="size-4" fill="currentColor" /> : <Play className="size-4" fill="currentColor" />}
          {playing ? t("play.pause") : t("play.play")}
        </button>
      </Tooltip>

      <Tooltip text={`${t("play.step")} · →`}>
        <button className={btn} disabled={playing || busy} onClick={() => void tick(1)} aria-label={t("play.step")}>
          <SkipForward className="size-4" />
          <span className="num">+1</span>
        </button>
      </Tooltip>

      <div className="flex items-center rounded-full bg-white/[0.06] ps-1">
        <label className="sr-only" htmlFor="tick-n">
          {t("play.minutes")}
        </label>
        <input
          id="tick-n"
          type="number"
          min={1}
          max={max}
          value={n}
          onChange={(e) => setN(Math.max(1, Math.min(max, Math.floor(Number(e.target.value) || 1))))}
          className="num h-8 w-12 rounded-full bg-transparent text-center text-[13px] text-white outline-none focus:bg-white/10"
          dir="ltr"
        />
        <button
          className={btn}
          disabled={playing || busy}
          onClick={async () => {
            const r = await tick(n);
            if (r) useApp.getState().toast("info", t("play.advanced", { n, m: r.minute }));
          }}
        >
          {t("play.stepN")}
        </button>
      </div>

      <Tooltip text={t("play.runLimit", { n: runLimit })}>
        <button className={btn} disabled={playing || busy || !sim?.summary.active} onClick={() => void run()}>
          <FastForward className="size-4" />
          <span className="hidden md:inline">{t("play.run")}</span>
        </button>
      </Tooltip>

      <div className="mx-1 h-5 w-px bg-white/15" />

      <Tooltip text={t("play.speedHint")}>
        <div className="flex items-center gap-0.5 rounded-full bg-white/[0.06] p-0.5" role="radiogroup" aria-label={t("play.speed")} dir="ltr">
          {SPEEDS.map((s) => (
            <button
              key={s}
              role="radio"
              aria-checked={speed === s}
              onClick={() => setSpeed(s)}
              className={cx(
                "num h-7 rounded-full px-2 text-[11.5px] transition-colors",
                speed === s ? "bg-white text-ink" : "text-white/65 hover:text-white",
              )}
            >
              {s}×
            </button>
          ))}
        </div>
      </Tooltip>

      <Tooltip text={t("play.reset")}>
        <button
          className={cx(btn, "px-2.5")}
          aria-label={t("play.reset")}
          disabled={busy}
          onClick={() =>
            ask({
              title: t("city.confirmResetTitle"),
              body: t("city.confirmResetBody", { count: sim?.summary.total ?? 0 }),
              confirmLabel: t("play.reset"),
              danger: true,
              onConfirm: async () => {
                await reset();
              },
            })
          }
        >
          <RotateCcw className="size-4" />
        </button>
      </Tooltip>
    </div>
  );
}
