import { AnimatePresence, motion } from "motion/react";
import { Ambulance, Building2, CircleCheck, CircleDot, Construction, Flag, Info, OctagonAlert, Route, Settings2, TrafficCone } from "lucide-react";
import type { EventJson, EventKind } from "../api/types";
import { useApp } from "../store";
import { cx } from "./ui";

const ICONS: Record<EventKind, { icon: typeof Info; tone: string }> = {
  arrived: { icon: Flag, tone: "text-go bg-go-tint" },
  priority: { icon: Ambulance, tone: "text-orange bg-orange-tint" },
  status: { icon: OctagonAlert, tone: "text-stop bg-stop-tint" },
  route: { icon: Route, tone: "text-cobalt bg-cobalt-tint" },
  no_route: { icon: OctagonAlert, tone: "text-stop bg-stop-tint" },
  vehicle_added: { icon: CircleDot, tone: "text-ink bg-subtle" },
  road_closed: { icon: Construction, tone: "text-orange bg-orange-tint" },
  road_opened: { icon: TrafficCone, tone: "text-go bg-go-tint" },
  street_set: { icon: Settings2, tone: "text-ink-2 bg-subtle" },
  light_set: { icon: Settings2, tone: "text-ink-2 bg-subtle" },
  city: { icon: Building2, tone: "text-ink bg-subtle" },
  run_done: { icon: CircleCheck, tone: "text-go bg-go-tint" },
  run_stopped: { icon: Info, tone: "text-caution bg-caution-tint" },
  info: { icon: Info, tone: "text-ink-2 bg-subtle" },
};

export function EventFeed({ events, compact }: { events: EventJson[]; compact?: boolean }) {
  const t = useApp((s) => s.t);
  const select = useApp((s) => s.select);
  const sim = useApp((s) => s.sim);
  const list = [...events].reverse();
  if (!list.length) return <p className="px-4 py-5 text-[12.5px] leading-relaxed text-ink-3">{t("events.empty")}</p>;
  return (
    <ol className={cx("scroll-thin min-h-0 flex-1 overflow-y-auto px-2", compact ? "pb-2" : "pb-3")} aria-live="polite">
      <AnimatePresence initial={false}>
        {list.map((e) => {
          const { icon: Icon, tone } = ICONS[e.kind] ?? ICONS.info;
          const clickable = e.vehicle && sim?.vehicles.some((v) => v.name === e.vehicle);
          return (
            <motion.li
              key={e.id}
              layout="position"
              initial={{ opacity: 0, y: -6 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.22 }}
            >
              <button
                disabled={!clickable}
                onClick={() => clickable && select({ type: "vehicle", name: e.vehicle! })}
                className="flex w-full gap-2.5 rounded-[10px] px-2 py-1.5 text-start transition-colors enabled:hover:bg-subtle disabled:cursor-default"
              >
                <span className={cx("mt-0.5 flex size-5 shrink-0 items-center justify-center rounded-full", tone)}>
                  <Icon className="size-3" />
                </span>
                <span className="min-w-0 flex-1 text-[12.5px] leading-snug text-ink">{e.text}</span>
                <span className="num shrink-0 pt-0.5 text-[10.5px] text-ink-3">{t("events.minute", { m: e.minute })}</span>
              </button>
            </motion.li>
          );
        })}
      </AnimatePresence>
    </ol>
  );
}
