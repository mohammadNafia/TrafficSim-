import { useMemo, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import { ChevronDown } from "lucide-react";
import type { Pos, StateJson, VehicleJson } from "../api/types";
import { useApp } from "../store";
import { KpiStrip } from "../components/Kpis";
import { PlaybackBar } from "../components/Playback";
import { AddVehiclePanel, CityPanel, Inspector, PanelTabs, VehicleList } from "../components/Panels";
import { EventFeed } from "../components/EventFeed";
import { MapCard } from "../map/MapCard";
import type { Highlight } from "../map/CityMap";
import { PageTitle, cx } from "../components/ui";

export function plannedFromHere(v: VehicleJson): Pos[] {
  if (v.arrived) return [];
  const here = v.route[v.route.length - 1];
  const loc = v.location;
  if (loc.kind === "street") return [here, loc.to, ...v.plannedPath];
  return [here, ...v.plannedPath];
}

export function vehicleHighlight(v: VehicleJson): Highlight {
  return { completed: v.route, planned: plannedFromHere(v), start: v.start, destination: v.destination };
}

export function WorkspaceView({ sim }: { sim: StateJson }) {
  const t = useApp((s) => s.t);
  const selection = useApp((s) => s.selection);
  const select = useApp((s) => s.select);
  const tab = useApp((s) => s.rightTab);
  const draft = useApp((s) => s.addDraft);
  const preview = useApp((s) => s.preview);
  const [feedOpen, setFeedOpen] = useState(true);

  const highlight = useMemo<Highlight | undefined>(() => {
    if (selection?.type === "vehicle") {
      const v = sim.vehicles.find((x) => x.name === selection.name);
      if (v) return vehicleHighlight(v);
    }
    if (tab === "add" && !selection) {
      return {
        start: draft.start,
        destination: draft.destination,
        preview: preview && !preview.same ? preview.path : undefined,
        entry: preview?.entrySide && draft.start ? { at: draft.start, side: preview.entrySide } : null,
      };
    }
    return undefined;
  }, [selection, sim.vehicles, tab, draft.start, draft.destination, preview]);

  return (
    <div className="flex h-full min-h-0 flex-col gap-4">
      <PageTitle eyebrow={t("page.workspace.eyebrow")} before={t("page.workspace.title")} accent={t("page.workspace.accent")} />
      <KpiStrip sim={sim} />
      <div className="flex min-h-0 flex-1 flex-col gap-4 xl:flex-row">
        <MapCard
          sim={sim}
          selection={selection}
          onSelect={select}
          highlight={highlight}
          className="min-h-[460px] flex-1"
          padBottom={64}
          overlay={
            <div className="pointer-events-none absolute inset-x-3 bottom-3 flex justify-center">
              <PlaybackBar />
            </div>
          }
        />
        <aside className="flex min-h-0 w-full shrink-0 flex-col gap-4 xl:w-[372px]">
          <div className="card flex min-h-[380px] flex-1 flex-col overflow-hidden">
            <AnimatePresence mode="wait" initial={false}>
              {selection ? (
                <motion.div key="inspector" className="flex min-h-0 flex-1 flex-col" initial={{ opacity: 0, x: 12 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: 12 }} transition={{ duration: 0.18 }}>
                  <Inspector sim={sim} />
                </motion.div>
              ) : (
                <motion.div key={tab} className="flex min-h-0 flex-1 flex-col" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.15 }}>
                  <div className="px-4 pb-3 pt-4">
                    <PanelTabs />
                  </div>
                  {tab === "vehicles" && <VehicleList sim={sim} />}
                  {tab === "add" && <AddVehiclePanel />}
                  {tab === "city" && <CityPanel />}
                </motion.div>
              )}
            </AnimatePresence>
          </div>
          <div className={cx("card flex flex-col overflow-hidden transition-[height]", feedOpen ? "h-[260px]" : "h-auto")}>
            <button onClick={() => setFeedOpen(!feedOpen)} className="flex items-center justify-between px-4 py-3" aria-expanded={feedOpen}>
              <span className="flex items-center gap-2">
                <span className="text-[13px] font-medium">{t("events.title")}</span>
                <span className="relative flex size-1.5">
                  <span className="absolute inline-flex size-full animate-ping rounded-full bg-cobalt opacity-60" />
                  <span className="relative inline-flex size-1.5 rounded-full bg-cobalt" />
                </span>
              </span>
              <ChevronDown className={cx("size-4 text-ink-3 transition-transform", !feedOpen && "-rotate-90 rtl:rotate-90")} />
            </button>
            {feedOpen && <EventFeed events={sim.events} compact />}
          </div>
        </aside>
      </div>
    </div>
  );
}
