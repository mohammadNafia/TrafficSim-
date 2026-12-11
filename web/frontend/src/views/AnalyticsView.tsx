import { useEffect, useMemo, useState } from "react";
import { Area, AreaChart, Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { BarChart3 } from "lucide-react";
import { api } from "../api/client";
import type { HistoryPoint, StateJson } from "../api/types";
import { fmtPos, useApp } from "../store";
import { EmptyState, PageTitle, Pill, cx } from "../components/ui";

const C = { cobalt: "#2442ff", soft: "#7d8dff", orange: "#ff6a1a", ink: "#0b1020", ink3: "#9aa2b5", line: "#e3e6ed", go: "#12a150" };
const axis = { fontSize: 11, fontFamily: "IBM Plex Mono", fill: C.ink3 };

function ChartCard({ title, hint, children, className }: { title: string; hint: string; children: React.ReactNode; className?: string }) {
  return (
    <section className={cx("card flex flex-col p-5", className)}>
      <h2 className="text-[15px] font-medium tracking-[-0.01em]">{title}</h2>
      <p className="mb-4 mt-0.5 text-[12.5px] text-ink-3">{hint}</p>
      <div className="min-h-0 flex-1">{children}</div>
    </section>
  );
}

function TooltipBox({ active, payload, label, unit }: { active?: boolean; payload?: { name: string; value: number; color: string }[]; label?: string | number; unit?: string }) {
  if (!active || !payload?.length) return null;
  return (
    <div className="rounded-[12px] bg-surface p-2.5 shadow-lens ring-1 ring-line">
      <div className="num mb-1 text-[11px] text-ink-3">{label}</div>
      {payload.map((p) => (
        <div key={p.name} className="flex items-center justify-between gap-4 text-[12px]">
          <span className="flex items-center gap-1.5 text-ink-2">
            <span className="size-2 rounded-full" style={{ background: p.color }} />
            {p.name}
          </span>
          <span className="num text-ink">
            {p.value}
            {unit ? ` ${unit}` : ""}
          </span>
        </div>
      ))}
    </div>
  );
}

export function AnalyticsView({ sim }: { sim: StateJson }) {
  const t = useApp((s) => s.t);
  const lang = useApp((s) => s.lang);
  const sid = useApp((s) => s.sid);
  const [history, setHistory] = useState<HistoryPoint[]>([]);

  useEffect(() => {
    if (!sid) return;
    api.history(lang, sid).then((h) => setHistory(h.history)).catch(() => setHistory([]));
  }, [sid, lang, sim.version]);

  const trips = useMemo(
    () =>
      sim.vehicles.map((v) => ({
        name: v.name,
        [t("an.driving")]: v.drivingTime,
        [t("an.waiting")]: v.waitingTime,
      })),
    [sim.vehicles, t],
  );

  const busyStreets = useMemo(
    () =>
      sim.streets
        .filter((s) => s.load > 0)
        .sort((a, b) => b.load / b.capacity - a.load / a.capacity || b.load - a.load)
        .slice(0, 8),
    [sim.streets],
  );
  const busyQueues = useMemo(() => {
    const out: { pos: string; side: string; count: number; cap: number; state: string }[] = [];
    for (const c of sim.crossroads)
      for (const [side, l] of Object.entries(c.lights))
        if (l.queue.length) out.push({ pos: fmtPos([c.x, c.y]), side, count: l.queue.length, cap: l.queueCapacity, state: l.state });
    return out.sort((a, b) => b.count / b.cap - a.count / a.cap || b.count - a.count).slice(0, 8);
  }, [sim.crossroads]);

  const series = history.map((h) => ({
    minute: h.minute,
    [t("an.series.arrived")]: h.arrived,
    [t("an.series.moving")]: h.moving,
    [t("an.series.waiting")]: h.waiting,
  }));

  return (
    <div className="flex flex-col gap-4">
      <PageTitle eyebrow={t("page.analytics.eyebrow")} before={t("page.analytics.title")} accent={t("page.analytics.accent")} />

      {sim.vehicles.length === 0 ? (
        <div className="card">
          <EmptyState icon={<BarChart3 className="size-5" />} title={t("vehicles.empty.title")} body={t("an.noData")} />
        </div>
      ) : (
        <>
          <div className="grid gap-4 xl:grid-cols-5">
            <ChartCard title={t("an.timeline")} hint={t("an.timelineHint")} className="h-[340px] xl:col-span-3">
              <div dir="ltr" className="h-full">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={series} margin={{ top: 4, right: 8, left: -18, bottom: 0 }}>
                    <CartesianGrid stroke={C.line} vertical={false} />
                    <XAxis dataKey="minute" tick={axis} tickLine={false} axisLine={{ stroke: C.line }} />
                    <YAxis allowDecimals={false} tick={axis} tickLine={false} axisLine={false} />
                    <Tooltip content={<TooltipBox />} />
                    <Legend iconType="circle" iconSize={7} wrapperStyle={{ fontSize: 12, color: "#5a6275" }} />
                    <Area type="stepAfter" dataKey={t("an.series.arrived")} stackId="1" stroke={C.ink} fill={C.ink} fillOpacity={0.12} strokeWidth={1.5} isAnimationActive={false} />
                    <Area type="stepAfter" dataKey={t("an.series.moving")} stackId="1" stroke={C.cobalt} fill={C.cobalt} fillOpacity={0.25} strokeWidth={1.5} isAnimationActive={false} />
                    <Area type="stepAfter" dataKey={t("an.series.waiting")} stackId="1" stroke={C.orange} fill={C.orange} fillOpacity={0.22} strokeWidth={1.5} isAnimationActive={false} />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </ChartCard>
            <ChartCard title={t("an.trips")} hint={t("an.tripsHint")} className="h-[340px] xl:col-span-2">
              <div dir="ltr" className="h-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={trips.slice(0, 30)} margin={{ top: 4, right: 8, left: -18, bottom: 0 }}>
                    <CartesianGrid stroke={C.line} vertical={false} />
                    <XAxis dataKey="name" tick={axis} tickLine={false} axisLine={{ stroke: C.line }} interval={trips.length <= 12 ? 0 : "preserveStartEnd"} />
                    <YAxis allowDecimals={false} tick={axis} tickLine={false} axisLine={false} />
                    <Tooltip content={<TooltipBox unit={t("common.min")} />} cursor={{ fill: "rgb(11 16 32 / 0.04)" }} />
                    <Legend iconType="circle" iconSize={7} wrapperStyle={{ fontSize: 12, color: "#5a6275" }} />
                    <Bar dataKey={t("an.driving")} stackId="t" fill={C.cobalt} radius={[0, 0, 0, 0]} isAnimationActive={false} />
                    <Bar dataKey={t("an.waiting")} stackId="t" fill={C.orange} radius={[4, 4, 0, 0]} isAnimationActive={false} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </ChartCard>
          </div>

          <div className="grid gap-4 lg:grid-cols-2">
            <ChartCard title={t("an.streets")} hint={t("an.streetsHint")}>
              <UsageList
                empty={t("an.noBusy")}
                rows={busyStreets.map((s) => ({
                  key: `${fmtPos(s.from)}→${fmtPos(s.to)}`,
                  label: `${fmtPos(s.from)} → ${fmtPos(s.to)}`,
                  value: s.load,
                  max: s.capacity,
                }))}
              />
            </ChartCard>
            <ChartCard title={t("an.queues")} hint={t("an.queuesHint")}>
              <UsageList
                empty={t("an.noBusy")}
                rows={busyQueues.map((q) => ({
                  key: q.pos + q.side,
                  label: `${q.pos} · ${t(`side.${q.side}` as "side.North")}`,
                  value: q.count,
                  max: q.cap,
                  tag: t(`light.${q.state}` as "light.Green"),
                }))}
              />
            </ChartCard>
          </div>

          <section className="card overflow-hidden">
            <div className="px-5 pb-3 pt-5">
              <h2 className="text-[15px] font-medium">{t("an.table")}</h2>
              <p className="mt-0.5 text-[12.5px] text-ink-3">{t("an.tripsHint")}</p>
            </div>
            <div className="scroll-thin overflow-x-auto">
              <table className="w-full min-w-[760px] text-[13px]">
                <thead>
                  <tr className="border-y border-line bg-subtle text-start text-[11.5px] text-ink-2">
                    {[t("an.name"), t("an.kind"), t("an.state"), t("an.total"), t("an.driving"), t("an.waiting"), t("an.estimate"), t("an.route")].map((h, i) => (
                      <th key={h} className={cx("px-4 py-2 font-medium", i >= 3 && i <= 6 ? "text-end" : "text-start")}>
                        {h}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {sim.vehicles.map((v) => (
                    <tr key={v.name} className="border-b border-line last:border-0 hover:bg-subtle/60">
                      <td className="px-4 py-2.5 font-medium" dir="auto">
                        {v.name}
                      </td>
                      <td className="px-4 py-2.5">{v.priority ? <Pill tone="orange">{t("an.priority")}</Pill> : <Pill>{t("an.regular")}</Pill>}</td>
                      <td className="px-4 py-2.5">{v.arrived ? <Pill tone="go">{t("an.arrived")}</Pill> : <Pill tone="cobalt">{t("an.onTheWay")}</Pill>}</td>
                      <td className="num px-4 py-2.5 text-end">{v.travelTime}</td>
                      <td className="num px-4 py-2.5 text-end text-cobalt">{v.drivingTime}</td>
                      <td className="num px-4 py-2.5 text-end text-orange">{v.waitingTime}</td>
                      <td className="num px-4 py-2.5 text-end text-ink-2">{v.estimatedMinutes ?? "—"}</td>
                      <td className="num max-w-[320px] truncate px-4 py-2.5 text-[12px] text-ink-2" dir="ltr" title={v.route.map(fmtPos).join(" → ")}>
                        {v.route.map(fmtPos).join(" → ")}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}
    </div>
  );
}

function UsageList({ rows, empty }: { rows: { key: string; label: string; value: number; max: number; tag?: string }[]; empty: string }) {
  if (!rows.length) return <p className="py-6 text-center text-[13px] text-ink-3">{empty}</p>;
  return (
    <ul className="space-y-2.5">
      {rows.map((r) => {
        const ratio = r.value / r.max;
        return (
          <li key={r.key}>
            <div className="mb-1 flex items-center justify-between gap-3">
              <span className="num text-[12.5px] text-ink" dir="auto">
                {r.label}
              </span>
              <span className="flex items-center gap-2">
                {r.tag && <span className="text-[11px] text-ink-3">{r.tag}</span>}
                <span className="num text-[12px] text-ink-2" dir="ltr">
                  {r.value}/{r.max} · {Math.round(ratio * 100)}%
                </span>
              </span>
            </div>
            <div className="h-1.5 overflow-hidden rounded-full bg-subtle">
              <div className={cx("h-full rounded-full", ratio >= 0.8 ? "bg-orange" : "bg-cobalt")} style={{ width: `${Math.max(2, ratio * 100)}%` }} />
            </div>
          </li>
        );
      })}
    </ul>
  );
}
