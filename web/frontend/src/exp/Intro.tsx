// First impression: the live demo city (real engine, playing) under a cinematic camera, with a
// minimal title. Skippable with Esc; "Explore" moves the visitor into their own city.
import { useEffect } from "react";
import { motion, useReducedMotion } from "motion/react";
import { ArrowRight, Presentation as PresentIcon } from "lucide-react";
import { useApp } from "../store";
import { useLive } from "../live/client";
import { useT } from "../i18n/exp";
import { useExp } from "./store";
import { Logo } from "./Hud";

export async function enterCity() {
  const e = useExp.getState();
  e.setIntro(false);
  await useApp.getState().switchWorld(useApp.getState().world === "live" ? "live" : "user");
  useExp.getState().camera({ kind: "fit" });
}

export function Intro() {
  const t = useT();
  const intro = useExp((s) => s.intro);
  const sim = useApp((s) => s.sim);
  const status = useApp((s) => s.status);
  const reduced = useReducedMotion();
  const online = useLive((s) => s.room?.online ?? 1);

  useEffect(() => {
    if (!intro) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape" || e.key === "Enter") {
        e.preventDefault();
        void enterCity();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [intro]);

  if (!intro) return null;
  const rise = (d: number) =>
    reduced ? { initial: { opacity: 0 }, animate: { opacity: 1 }, transition: { duration: 0.3 } } : { initial: { opacity: 0, y: 22 }, animate: { opacity: 1, y: 0 }, transition: { duration: 0.9, delay: d, ease: [0.22, 1, 0.36, 1] as const } };

  return (
    <motion.div className="pointer-events-none absolute inset-0 z-40" exit={{ opacity: 0 }}>
      <div className="intro-veil absolute inset-0" />
      <div className="pointer-events-auto absolute start-5 top-5 flex items-center gap-2.5 md:start-8 md:top-7">
        <Logo className="size-8" />
        <span className="text-[16px] font-semibold tracking-[-0.02em]">TrafficSim</span>
      </div>
      <button
        onClick={() => void enterCity()}
        className="pointer-events-auto absolute end-5 top-5 inline-flex h-9 items-center gap-2 rounded-full bg-surface/90 px-3.5 text-[13px] font-medium text-ink-2 ring-1 ring-ink/[0.06] hover:text-ink md:end-8 md:top-7"
      >
        {t("x.intro.skip")}
        <kbd className="num rounded bg-subtle px-1.5 text-[11px]">Esc</kbd>
      </button>

      <div className="absolute inset-x-5 bottom-8 max-w-[720px] md:inset-x-auto md:bottom-14 md:start-12">
        <motion.div {...rise(0.3)} className="eyebrow">
          {t("x.intro.kicker")}
        </motion.div>
        <motion.h1 {...rise(0.45)} className="mt-3 text-[44px] font-medium leading-[0.98] tracking-[-0.045em] text-ink sm:text-[64px] md:text-[84px]">
          {t("x.intro.title")} <span className="accent">{t("x.intro.accent")}</span>.
        </motion.h1>
        <motion.p {...rise(0.6)} className="mt-5 max-w-[520px] text-[15px] leading-relaxed text-ink-2 md:text-[17px]">
          {t("x.intro.body")}
        </motion.p>
        <motion.div {...rise(0.75)} className="pointer-events-auto mt-7 flex flex-wrap items-center gap-2.5">
          <button
            onClick={() => void enterCity()}
            disabled={status !== "ready"}
            className="inline-flex h-12 items-center gap-2 rounded-full bg-ink px-6 text-[15px] font-medium text-white transition-transform hover:bg-navy-3 active:scale-[0.98] disabled:opacity-50"
            autoFocus
          >
            {t("x.intro.explore")}
            <ArrowRight className="size-4 rtl:rotate-180" />
          </button>
          <button
            onClick={() => window.dispatchEvent(new CustomEvent("exp:present"))}
            disabled={status !== "ready"}
            className="inline-flex h-12 items-center gap-2 rounded-full bg-surface px-6 text-[15px] font-medium text-ink ring-1 ring-ink/10 transition-transform hover:bg-subtle active:scale-[0.98] disabled:opacity-50"
          >
            <PresentIcon className="size-4" />
            {t("x.intro.present")}
          </button>
        </motion.div>
        {sim && (
          <motion.div {...rise(0.9)} className="mt-6 flex items-center gap-2 text-[12.5px] text-ink-2">
            <span className="relative flex size-2">
              <span className="absolute inline-flex size-2 animate-ping rounded-full bg-go opacity-60" />
              <span className="relative inline-flex size-2 rounded-full bg-go" />
            </span>
            <span className="num">{t("x.intro.live", { m: sim.minute, n: sim.summary.active, p: online })}</span>
          </motion.div>
        )}
      </div>
    </motion.div>
  );
}
