import { useEffect } from "react";
import { ArrowDown, ArrowLeft, ArrowRight, ArrowUp, Ban, Route } from "lucide-react";
import type { SideName, StateJson } from "../api/types";
import { fmtPos, useApp } from "../store";
import { MapCard } from "../map/MapCard";
import { PosPicker } from "../components/Panels";
import { Button, PageTitle, SectionTitle } from "../components/ui";

const ARROW: Record<SideName, typeof ArrowUp> = { North: ArrowUp, East: ArrowRight, South: ArrowDown, West: ArrowLeft };

export function PathView({ sim }: { sim: StateJson }) {
  const t = useApp((s) => s.t);
  const draft = useApp((s) => s.pathDraft);
  const result = useApp((s) => s.pathResult);
  const findPath = useApp((s) => s.findPath);
  const setPick = useApp((s) => s.setPick);
  const pick = useApp((s) => s.pick);

  useEffect(() => {
    if (!draft.from && !pick) setPick("from");
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Recompute when the city changes (roadworks, travel times) so the route stays true.
  useEffect(() => {
    if (draft.from && draft.to) void findPath();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sim.version]);

  const current = result && draft.from && draft.to && fmtPos(result.start) === fmtPos(draft.from) && fmtPos(result.destination) === fmtPos(draft.to) ? result : null;

  return (
    <div className="flex h-full min-h-0 flex-col gap-4">
      <PageTitle eyebrow={t("page.path.eyebrow")} before={t("page.path.title")} accent={t("page.path.accent")} after={t("page.path.title2")} />
      <div className="flex min-h-0 flex-1 flex-col gap-4 xl:flex-row">
        <MapCard
          sim={sim}
          selection={null}
          highlight={{ path: current?.path, start: draft.from, destination: draft.to }}
          className="min-h-[460px] flex-1"
        />
        <aside className="scroll-thin flex w-full shrink-0 flex-col gap-4 overflow-y-auto xl:w-[372px]">
          <div className="card space-y-3 p-4">
            <PosPicker label={t("path.from")} value={draft.from} target="from" />
            <PosPicker label={t("path.to")} value={draft.to} target="to" />
            <Button variant="primary" className="w-full" icon={<Route className="size-4" />} disabled={!draft.from || !draft.to} onClick={() => void findPath()}>
              {t("path.find")}
            </Button>
            <p className="text-[12px] leading-relaxed text-ink-3">{t("path.hint")}</p>
          </div>

          {current && (
            <div className="card p-4">
              <div className="eyebrow mb-2">{t("path.result")}</div>
              {current.found ? (
                <>
                  <div className="flex items-end justify-between gap-4">
                    <div>
                      <div className="text-[11.5px] text-ink-2">{t("path.total")}</div>
                      <div className="num text-[34px] leading-none tracking-[-0.03em]">
                        {current.minutes}
                        <span className="ms-1 text-[13px] text-ink-3">{t("common.min")}</span>
                      </div>
                    </div>
                    <div className="text-end">
                      <div className="text-[11.5px] text-ink-2">{t("path.streets")}</div>
                      <div className="num text-[22px] leading-none">{current.steps.length}</div>
                    </div>
                  </div>
                  <p className="mt-2 text-[12.5px] text-ink-2">{current.text}</p>
                  {current.steps.length === 0 && <p className="mt-2 text-[13px] text-ink-2">{t("path.same")}</p>}
                  {current.steps.length > 0 && (
                    <>
                      <SectionTitle>
                        <span className="mt-4 block">{t("path.steps")}</span>
                      </SectionTitle>
                      <ol className="space-y-1">
                        {current.steps.map((s, i) => {
                          const Icon = ARROW[s.direction];
                          return (
                            <li key={i} className="flex items-center gap-3 rounded-[10px] bg-subtle px-2.5 py-1.5">
                              <span className="num flex size-5 items-center justify-center rounded-full bg-surface text-[10.5px] text-cobalt ring-1 ring-cobalt/30">{i + 1}</span>
                              <Icon className="size-3.5 text-ink-2" />
                              <span className="num flex-1 text-[12.5px]" dir="ltr">
                                {fmtPos(s.from)} → {fmtPos(s.to)}
                              </span>
                              <span className="num text-[11.5px] text-ink-2">{t("path.minutes", { n: s.travelTime })}</span>
                            </li>
                          );
                        })}
                      </ol>
                    </>
                  )}
                </>
              ) : (
                <div className="flex items-start gap-3 rounded-[12px] bg-orange-tint p-3 text-[13px] text-orange">
                  <Ban className="mt-0.5 size-4 shrink-0" />
                  <span>
                    {t("path.none")}
                    <span className="mt-1 block text-[12px] text-ink-2">{current.text}</span>
                  </span>
                </div>
              )}
            </div>
          )}

          <div className="card p-4">
            <div className="eyebrow mb-3">{t("path.howTitle")}</div>
            <ol className="space-y-3">
              {(["path.how1", "path.how2", "path.how3", "path.how4"] as const).map((k, i) => (
                <li key={k} className="flex gap-3">
                  <span className="num mt-0.5 flex size-5 shrink-0 items-center justify-center rounded-full bg-ink text-[10.5px] text-white">{i + 1}</span>
                  <p className="text-[13px] leading-relaxed text-ink-2">{t(k)}</p>
                </li>
              ))}
            </ol>
          </div>
        </aside>
      </div>
    </div>
  );
}
