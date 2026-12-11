import { motion } from "motion/react";
import type { PhaseJson, StateJson } from "../api/types";
import { useApp } from "../store";
import { cx } from "./ui";

const DOT = { Green: "bg-go", Yellow: "bg-caution", Red: "bg-stop" } as const;

export function PhaseChip({ label, phase }: { label: string; phase: PhaseJson }) {
  const t = useApp((s) => s.t);
  return (
    <div className="flex items-center gap-2.5" title={phase.text}>
      <div className="flex flex-col gap-[3px] rounded-[6px] bg-ink p-[3px]">
        {(["Red", "Yellow", "Green"] as const).map((c) => (
          <span
            key={c}
            className={cx(
              "size-[7px] rounded-full transition-[background-color,box-shadow] duration-300",
              phase.state === c ? DOT[c] : "bg-white/12",
            )}
          />
        ))}
      </div>
      <div className="leading-tight">
        <div className="text-[11.5px] text-ink-2">{label}</div>
        <div className="text-[13px] font-medium text-ink">
          {t(`light.${phase.state}` as const)}{" "}
          <span className="num text-[11.5px] font-normal text-ink-3" dir="ltr">
            {phase.minute}/{phase.duration}
          </span>
        </div>
      </div>
    </div>
  );
}

function Stat({ label, value, sub, tone }: { label: string; value: React.ReactNode; sub?: React.ReactNode; tone?: "cobalt" | "orange" }) {
  return (
    <div className="min-w-0 px-4 py-3 first:ps-5">
      <div className="truncate text-[11.5px] text-ink-2">{label}</div>
      <div className="mt-0.5 flex items-baseline gap-1.5">
        <span className={cx("num text-[22px] leading-none tracking-[-0.02em]", tone === "orange" ? "text-orange" : tone === "cobalt" ? "text-cobalt" : "text-ink")}>
          {value}
        </span>
        {sub && <span className="truncate text-[11px] text-ink-3">{sub}</span>}
      </div>
    </div>
  );
}

export function waitingNow(sim: StateJson) {
  let waiting = 0;
  let moving = 0;
  for (const v of sim.vehicles) {
    if (v.arrived) continue;
    if (v.location.kind === "street" && v.location.minutesLeft > 0) moving++;
    else waiting++;
  }
  return { waiting, moving };
}

export function KpiStrip({ sim }: { sim: StateJson }) {
  const t = useApp((s) => s.t);
  const { waiting, moving } = waitingNow(sim);
  const progress = sim.summary.total ? sim.summary.arrived / sim.summary.total : 0;
  return (
    <div className="card flex flex-wrap items-stretch divide-line overflow-hidden lg:flex-nowrap lg:divide-x rtl:lg:divide-x-reverse">
      <div className="flex items-center gap-4 px-5 py-3">
        <div>
          <div className="text-[11.5px] text-ink-2">{t("kpi.minute")}</div>
          <motion.div key={sim.minute} initial={{ opacity: 0.4, y: -3 }} animate={{ opacity: 1, y: 0 }} className="num text-[30px] leading-none tracking-[-0.03em]">
            {sim.minute}
          </motion.div>
        </div>
        <div className="flex gap-4 border-s border-line ps-4">
          <PhaseChip label={t("phase.ns")} phase={sim.phase.northSouth} />
          <PhaseChip label={t("phase.ew")} phase={sim.phase.eastWest} />
        </div>
      </div>
      <div className="grid w-full grid-cols-3 border-t border-line sm:grid-cols-6 lg:w-auto lg:flex-1 lg:border-t-0">
        <Stat label={t("kpi.vehicles")} value={sim.summary.total} sub={sim.summary.priority ? `${sim.summary.priority} ${t("kpi.priority").toLowerCase()}` : undefined} />
        <Stat label={t("kpi.onTheWay")} value={sim.summary.active} tone="cobalt" />
        <Stat label={t("kpi.waiting")} value={waiting} sub={`${moving} ${t("kpi.moving").toLowerCase()}`} />
        <Stat label={t("kpi.arrived")} value={sim.summary.arrived} />
        <Stat label={t("kpi.closed")} value={sim.summary.closedRoads} tone={sim.summary.closedRoads ? "orange" : undefined} />
        <Stat
          label={t("kpi.avgTrip")}
          value={sim.summary.averageTravelTime ?? "—"}
          sub={sim.summary.averageTravelTime !== null ? t("kpi.min") : undefined}
        />
      </div>
      <div className="flex w-full flex-col justify-center gap-1.5 border-t border-line px-5 py-3 lg:w-auto lg:min-w-[160px] lg:border-t-0">
        <div className="flex items-baseline justify-between">
          <span className="text-[11.5px] text-ink-2">{t("kpi.progress")}</span>
          <span className="num text-[11.5px] text-ink" dir="ltr">
            {sim.summary.arrived}/{sim.summary.total}
          </span>
        </div>
        <div className="h-1.5 overflow-hidden rounded-full bg-subtle">
          <motion.div className="h-full rounded-full bg-cobalt" animate={{ width: `${progress * 100}%` }} transition={{ duration: 0.4 }} />
        </div>
      </div>
    </div>
  );
}
