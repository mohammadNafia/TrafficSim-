import { useEffect, useMemo, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import {
  ArrowLeft,
  ArrowRight,
  Ambulance,
  Car,
  CircleDot,
  Construction,
  Crosshair,
  MapPin,
  Plus,
  Route,
  Search,
  Shuffle,
  TrafficCone,
  X,
} from "lucide-react";
import type { Pos, SideName, StateJson, StreetJson, VehicleJson } from "../api/types";
import { fmtPos, samePos, useApp } from "../store";
import { Button, EmptyState, Field, KeyValue, NumberInput, Pill, SectionTitle, Segmented, TextInput, cx } from "./ui";

const SIDES: SideName[] = ["North", "East", "South", "West"];
const LIGHT_DOT = { Green: "bg-go", Yellow: "bg-caution", Red: "bg-stop" } as const;

function Back({ onClick }: { onClick: () => void }) {
  const t = useApp((s) => s.t);
  return (
    <button data-back onClick={onClick} aria-label={t("insp.close")} className="flex size-8 items-center justify-center rounded-full text-ink-2 hover:bg-subtle hover:text-ink">
      <X className="size-4" />
    </button>
  );
}

// ----- vehicles list ------------------------------------------------------------------------------

export function VehicleList({ sim }: { sim: StateJson }) {
  const t = useApp((s) => s.t);
  const select = useApp((s) => s.select);
  const setRightTab = useApp((s) => s.setRightTab);
  const [filter, setFilter] = useState<"all" | "active" | "arrived">("all");
  const [query, setQuery] = useState("");
  const list = sim.vehicles.filter(
    (v) =>
      (filter === "all" || (filter === "active" ? !v.arrived : v.arrived)) &&
      v.name.toLowerCase().includes(query.trim().toLowerCase()),
  );

  if (!sim.vehicles.length)
    return (
      <EmptyState
        icon={<Car className="size-5" />}
        title={t("vehicles.empty.title")}
        body={t("vehicles.empty.body")}
        action={
          <Button variant="primary" icon={<Plus className="size-4" />} onClick={() => setRightTab("add")}>
            {t("vehicles.add")}
          </Button>
        }
      />
    );

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div className="flex flex-col gap-2 px-4 pb-3">
        <div className="relative">
          <Search className="pointer-events-none absolute start-3 top-1/2 size-3.5 -translate-y-1/2 text-ink-3" />
          <TextInput value={query} onChange={(e) => setQuery(e.target.value)} placeholder={t("vehicles.search")} aria-label={t("vehicles.search")} className="ps-8" />
        </div>
        <Segmented
          size="sm"
          value={filter}
          onChange={setFilter}
          options={[
            { value: "all", label: `${t("vehicles.filter.all")} ${sim.summary.total}` },
            { value: "active", label: `${t("vehicles.filter.active")} ${sim.summary.active}` },
            { value: "arrived", label: `${t("vehicles.filter.arrived")} ${sim.summary.arrived}` },
          ]}
        />
      </div>
      <ul className="scroll-thin min-h-0 flex-1 overflow-y-auto px-2 pb-2">
        {list.length === 0 && <li className="px-3 py-6 text-center text-[13px] text-ink-3">{t("vehicles.none")}</li>}
        {list.map((v) => (
          <li key={v.name}>
            <button
              onClick={() => select({ type: "vehicle", name: v.name })}
              className="group flex w-full items-start gap-3 rounded-[12px] px-2.5 py-2 text-start transition-colors hover:bg-subtle"
            >
              <span className={cx("mt-1.5 h-[7px] w-[13px] shrink-0 rounded-[2.5px]", v.arrived ? "bg-ink-3" : v.priority ? "bg-orange" : "bg-cobalt")} />
              <span className="min-w-0 flex-1">
                <span className="flex items-center gap-2">
                  <span className="truncate text-[13.5px] font-medium text-ink" dir="auto">
                    {v.name}
                  </span>
                  {v.priority && <Pill tone="orange">{t("add.priority")}</Pill>}
                  {v.noRoute && <Pill tone="stop">!</Pill>}
                </span>
                <span className="mt-0.5 block truncate text-[12px] text-ink-2">{v.status}</span>
              </span>
              <span className="num shrink-0 pt-0.5 text-[11.5px] text-ink-3" dir="ltr">
                {fmtPos(v.start)}→{fmtPos(v.destination)}
              </span>
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}

// ----- add vehicle ----------------------------------------------------------------------------------

function PosPicker({ label, value, target }: { label: string; value: Pos | null; target: "start" | "destination" | "from" | "to" }) {
  const t = useApp((s) => s.t);
  const pick = useApp((s) => s.pick);
  const setPick = useApp((s) => s.setPick);
  const sim = useApp((s) => s.sim)!;
  const update = useApp((s) => (target === "start" || target === "destination" ? s.updateAddDraft : s.setPathDraft));
  const refresh = useApp((s) => (target === "start" || target === "destination" ? s.refreshPreview : s.findPath));
  const active = pick === target;
  const set = (p: Pos) => {
    update({ [target]: p } as never);
    void refresh();
  };
  return (
    <div className={cx("rounded-[12px] p-2.5 ring-1 ring-inset transition-colors", active ? "bg-cobalt-tint ring-cobalt" : "bg-subtle ring-transparent")}>
      <div className="mb-2 flex items-center justify-between">
        <span className="flex items-center gap-1.5 text-[12.5px] font-medium text-ink-2">
          {target === "start" || target === "from" ? <CircleDot className="size-3.5" /> : <MapPin className="size-3.5" />}
          {label}
        </span>
        <button
          onClick={() => setPick(active ? null : target)}
          className={cx(
            "inline-flex h-6 items-center gap-1 rounded-full px-2 text-[11.5px] font-medium transition-colors",
            active ? "bg-cobalt text-white" : "bg-surface text-ink-2 ring-1 ring-line hover:text-ink",
          )}
        >
          <Crosshair className="size-3" />
          {active ? t("add.picking") : t("add.pickOnMap")}
        </button>
      </div>
      <div className="flex items-center gap-2" dir="ltr">
        {(["x", "y"] as const).map((axis, i) => (
          <label key={axis} className="flex flex-1 items-center gap-1.5 rounded-[9px] bg-surface px-2.5 ring-1 ring-line focus-within:ring-2 focus-within:ring-cobalt">
            <span className="num text-[11px] text-ink-3">{axis}</span>
            <select
              aria-label={`${label} ${axis}`}
              value={value ? value[i] : ""}
              onChange={(e) => {
                const n = Number(e.target.value);
                const next: Pos = value ? [...value] : [0, 0];
                next[i] = n;
                set(next);
              }}
              className="num h-8 w-full cursor-pointer bg-transparent text-[13px] outline-none"
            >
              {value === null && <option value="">–</option>}
              {Array.from({ length: i === 0 ? sim.width : sim.height }, (_, n) => (
                <option key={n} value={n}>
                  {n}
                </option>
              ))}
            </select>
          </label>
        ))}
      </div>
    </div>
  );
}

export { PosPicker };

export function AddVehiclePanel() {
  const t = useApp((s) => s.t);
  const draft = useApp((s) => s.addDraft);
  const update = useApp((s) => s.updateAddDraft);
  const preview = useApp((s) => s.preview);
  const addVehicle = useApp((s) => s.addVehicle);
  const sim = useApp((s) => s.sim)!;
  const meta = useApp((s) => s.meta);
  const setPick = useApp((s) => s.setPick);
  const pick = useApp((s) => s.pick);
  const [saving, setSaving] = useState(false);
  const taken = sim.vehicles.some((v) => v.name === draft.name.trim());

  useEffect(() => {
    if (!draft.start && !pick) setPick("start");
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const suggest = () => {
    const prefix = draft.priority ? "Ambulance" : "Car";
    let n = 1;
    while (sim.vehicles.some((v) => v.name === `${prefix}${n}`)) n++;
    update({ name: `${prefix}${n}` });
  };

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    await addVehicle();
    setSaving(false);
  };

  return (
    <form onSubmit={submit} className="scroll-thin flex min-h-0 flex-1 flex-col gap-4 overflow-y-auto px-4 pb-4">
      <Field
        label={t("add.name")}
        htmlFor="vehicle-name"
        hint={taken ? <span className="text-stop">{t("add.nameTaken", { name: draft.name.trim() })}</span> : undefined}
      >
        <div className="flex gap-2">
          <TextInput
            id="vehicle-name"
            dir="auto"
            value={draft.name}
            maxLength={meta?.maxNameLength ?? 40}
            aria-invalid={taken}
            placeholder={t("add.namePlaceholder")}
            onChange={(e) => update({ name: e.target.value })}
          />
          <Button type="button" variant="secondary" size="md" onClick={suggest} aria-label={t("add.suggest")} className="px-3">
            <Shuffle className="size-4" />
          </Button>
        </div>
      </Field>

      <div className="grid gap-2">
        <PosPicker label={t("add.start")} value={draft.start} target="start" />
        <PosPicker label={t("add.destination")} value={draft.destination} target="destination" />
      </div>

      <Field label={t("add.type")} hint={draft.priority ? t("add.priorityHint") : undefined}>
        <Segmented
          value={draft.priority ? "priority" : "regular"}
          onChange={(v) => update({ priority: v === "priority" })}
          options={[
            { value: "regular", label: t("add.regular"), icon: <Car className="size-3.5" /> },
            { value: "priority", label: t("add.priority"), icon: <Ambulance className="size-3.5" /> },
          ]}
        />
      </Field>

      <AnimatePresence initial={false}>
        {preview && draft.start && draft.destination && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            className="overflow-hidden"
          >
            <div className="rounded-[14px] bg-subtle p-3.5">
              <div className="eyebrow mb-2">{t("add.preview")}</div>
              {preview.same ? (
                <p className="text-[13px] text-ink-2">{t("add.same")}</p>
              ) : preview.path.length ? (
                <>
                  <p className="num mb-2 text-[12px] leading-relaxed text-ink" dir="ltr">
                    {preview.path.map(fmtPos).join(" → ")}
                  </p>
                  <KeyValue k={t("add.drivingTime")} v={t("path.minutes", { n: preview.minutes ?? 0 })} />
                  <KeyValue k={t("add.firstLight")} v={t("add.firstLightValue", { side: preview.entrySideText ?? "", pos: fmtPos(preview.start) })} mono={false} />
                </>
              ) : (
                <p className="text-[13px] text-orange">{t("add.noRoute", { pos: fmtPos(preview.start) })}</p>
              )}
              {preview.queue && (
                <p className={cx("mt-1.5 text-[12px]", preview.queue.full ? "text-stop" : "text-ink-3")}>
                  {preview.queue.full
                    ? t("add.queueFull", { count: preview.queue.count, cap: preview.queue.capacity })
                    : t("add.queueInfo", { count: preview.queue.count, cap: preview.queue.capacity })}
                </p>
              )}
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      <div className="mt-auto pt-1">
        <Button type="submit" variant="primary" className="w-full" disabled={saving || taken || !draft.name.trim() || !draft.start || !draft.destination || !!preview?.queue?.full} icon={<Plus className="size-4" />}>
          {t("add.submit")}
        </Button>
      </div>
    </form>
  );
}

// ----- city configuration ---------------------------------------------------------------------------

export function CityPanel() {
  const t = useApp((s) => s.t);
  const sim = useApp((s) => s.sim)!;
  const meta = useApp((s) => s.meta);
  const newCity = useApp((s) => s.newCity);
  const ask = useApp((s) => s.ask);
  const select = useApp((s) => s.select);
  const L = meta?.limits;
  const [form, setForm] = useState({
    width: sim.width,
    height: sim.height,
    travelTime: sim.settings.travel_time,
    streetCapacity: sim.settings.street_capacity,
    flow: sim.settings.flow,
    queueCapacity: sim.settings.queue_capacity,
  });
  const closed = useMemo(() => {
    const seen = new Set<string>();
    const out: StreetJson[] = [];
    for (const s of sim.streets) {
      if (!s.closed) continue;
      const k = [s.from, s.to].map(fmtPos).sort().join();
      if (seen.has(k)) continue;
      seen.add(k);
      out.push(s);
    }
    return out;
  }, [sim.streets]);

  const create = () => {
    const run = async () => {
      await newCity(form);
    };
    if (sim.summary.total > 0 || sim.minute > 0)
      ask({ title: t("city.confirmTitle"), body: t("city.confirmBody", { count: sim.summary.total }), confirmLabel: t("city.create"), danger: true, onConfirm: run });
    else void run();
  };

  return (
    <div className="scroll-thin flex min-h-0 flex-1 flex-col gap-5 overflow-y-auto px-4 pb-4">
      <p className="rounded-[12px] bg-subtle p-3 text-[12.5px] leading-relaxed text-ink-2">{t("city.inspectHint")}</p>

      <section>
        <SectionTitle>{t("city.closedRoads")}</SectionTitle>
        {closed.length === 0 ? (
          <p className="text-[12.5px] text-ink-3">{t("city.noneClosed")}</p>
        ) : (
          <ul className="flex flex-wrap gap-1.5">
            {closed.map((s) => (
              <li key={fmtPos(s.from) + fmtPos(s.to)}>
                <button onClick={() => select({ type: "road", a: s.from, b: s.to })} className="num inline-flex h-7 items-center gap-1.5 rounded-full bg-orange-tint px-2.5 text-[11.5px] text-orange hover:brightness-95" dir="ltr">
                  <Construction className="size-3" />
                  {fmtPos(s.from)} ↔ {fmtPos(s.to)}
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="flex flex-col gap-3">
        <SectionTitle>{t("city.size")}</SectionTitle>
        <div className="grid grid-cols-2 gap-2">
          <Field label={t("city.width")} htmlFor="cw">
            <NumberInput id="cw" value={form.width} min={1} max={L?.grid_max ?? 20} onChange={(n) => setForm({ ...form, width: n })} />
          </Field>
          <Field label={t("city.height")} htmlFor="ch">
            <NumberInput id="ch" value={form.height} min={1} max={L?.grid_max ?? 20} onChange={(n) => setForm({ ...form, height: n })} />
          </Field>
        </div>
        {form.width * form.height > 150 && <p className="text-[12px] text-ink-3">{t("city.large")}</p>}
        <SectionTitle>{t("city.defaults")}</SectionTitle>
        <div className="grid grid-cols-2 gap-2">
          <Field label={t("city.travel")} htmlFor="ct">
            <NumberInput id="ct" value={form.travelTime} min={1} max={L?.travel_time_max ?? 60} onChange={(n) => setForm({ ...form, travelTime: n })} />
          </Field>
          <Field label={t("city.capacity")} htmlFor="cc">
            <NumberInput id="cc" value={form.streetCapacity} min={1} max={L?.capacity_max ?? 1000} onChange={(n) => setForm({ ...form, streetCapacity: n })} />
          </Field>
          <Field label={t("city.flow")} htmlFor="cf">
            <NumberInput id="cf" value={form.flow} min={1} max={L?.flow_max ?? 50} onChange={(n) => setForm({ ...form, flow: n })} />
          </Field>
          <Field label={t("city.queue")} htmlFor="cq">
            <NumberInput id="cq" value={form.queueCapacity} min={1} max={L?.queue_capacity_max ?? 1000} onChange={(n) => setForm({ ...form, queueCapacity: n })} />
          </Field>
        </div>
        <Button variant="primary" onClick={create}>
          {t("city.create")}
        </Button>
      </section>
    </div>
  );
}

// ----- inspectors ------------------------------------------------------------------------------------

export function Inspector({ sim }: { sim: StateJson }) {
  const selection = useApp((s) => s.selection);
  if (!selection) return null;
  if (selection.type === "crossroad") return <CrossroadInspector sim={sim} pos={selection.pos} />;
  if (selection.type === "road") return <RoadInspector sim={sim} a={selection.a} b={selection.b} />;
  const v = sim.vehicles.find((x) => x.name === selection.name);
  return v ? <VehicleInspector v={v} /> : null;
}

function Header({ eyebrow, title, right }: { eyebrow: string; title: React.ReactNode; right?: React.ReactNode }) {
  const select = useApp((s) => s.select);
  return (
    <div className="flex items-start justify-between gap-2 px-4 pb-3 pt-4">
      <div className="min-w-0">
        <div className="eyebrow">{eyebrow}</div>
        <div className="mt-1 truncate text-[18px] font-medium tracking-[-0.02em]" dir="auto">
          {title}
        </div>
      </div>
      <div className="flex items-center gap-1">
        {right}
        <Back onClick={() => select(null)} />
      </div>
    </div>
  );
}

function LightEditor({ pos, side, sim }: { pos: Pos; side: SideName; sim: StateJson }) {
  const t = useApp((s) => s.t);
  const meta = useApp((s) => s.meta);
  const setLight = useApp((s) => s.setLight);
  const c = sim.crossroads.find((x) => x.x === pos[0] && x.y === pos[1])!;
  const light = c.lights[side];
  const [flow, setFlow] = useState(light.flow);
  const [cap, setCap] = useState(light.queueCapacity);
  useEffect(() => {
    setFlow(light.flow);
    setCap(light.queueCapacity);
  }, [light.flow, light.queueCapacity, pos[0], pos[1], side]);
  const dirty = flow !== light.flow || cap !== light.queueCapacity;
  return (
    <div className="rounded-[14px] bg-subtle p-3">
      <div className="mb-2 flex items-center justify-between">
        <span className="flex items-center gap-2 text-[13px] font-medium">
          <span className={cx("size-2.5 rounded-full ring-2 ring-ink", LIGHT_DOT[light.state])} />
          {t(`side.${side}` as const)}
        </span>
        <span className="num text-[11.5px] text-ink-2" dir="ltr">
          {t(`light.${light.state}` as const)} {light.minute}/{light.duration} · {light.releaseLimit}/min
        </span>
      </div>
      <div className="mb-2 flex flex-wrap items-center gap-1">
        <span className="text-[11.5px] text-ink-3">{t("insp.queue")}</span>
        <span className="num text-[11.5px] text-ink" dir="ltr">
          {light.queue.length}/{light.queueCapacity}
        </span>
        {light.queue.slice(0, 8).map((n) => (
          <span key={n} className="rounded-full bg-surface px-1.5 text-[11px] text-ink-2 ring-1 ring-line" dir="auto">
            {n}
          </span>
        ))}
        {light.queue.length > 8 && <span className="text-[11px] text-ink-3">+{light.queue.length - 8}</span>}
      </div>
      <div className="grid grid-cols-[1fr_1fr_auto] items-end gap-2">
        <Field label={<span className="text-[11.5px]">{t("insp.flow")}</span>}>
          <NumberInput value={flow} min={1} max={meta?.limits.flow_max ?? 50} onChange={setFlow} ariaLabel={t("insp.flow")} />
        </Field>
        <Field label={<span className="text-[11.5px]">{t("insp.queueCap")}</span>}>
          <NumberInput value={cap} min={1} max={meta?.limits.queue_capacity_max ?? 1000} onChange={setCap} ariaLabel={t("insp.queueCap")} />
        </Field>
        <Button size="md" variant={dirty ? "primary" : "secondary"} disabled={!dirty} onClick={() => void setLight(pos, side, flow, cap)}>
          {t("insp.save")}
        </Button>
      </div>
      <p className="num mt-1.5 text-[11px] text-ink-3">
        {Math.floor(flow / 2)} {t("insp.yellowFlow")}
      </p>
    </div>
  );
}

function CrossroadInspector({ sim, pos }: { sim: StateJson; pos: Pos }) {
  const t = useApp((s) => s.t);
  const select = useApp((s) => s.select);
  const roads = SIDES.map((side) => {
    const d = { North: [0, -1], East: [1, 0], South: [0, 1], West: [-1, 0] }[side];
    const to: Pos = [pos[0] + d[0], pos[1] + d[1]];
    const street = sim.streets.find((s) => samePos(s.from, pos) && samePos(s.to, to));
    return { side, to, street };
  }).filter((r) => r.street);
  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <Header eyebrow={t("map.crossroad")} title={<span className="num">{fmtPos(pos)}</span>} />
      <div className="scroll-thin min-h-0 flex-1 space-y-4 overflow-y-auto px-4 pb-4">
        <section>
          <SectionTitle>{t("insp.lights")}</SectionTitle>
          <p className="mb-2 text-[12px] text-ink-3">{t("insp.lightHint")}</p>
          <div className="space-y-2">
            {SIDES.map((side) => (
              <LightEditor key={side} pos={pos} side={side} sim={sim} />
            ))}
          </div>
        </section>
        {roads.length > 0 && (
          <section>
            <SectionTitle>{t("insp.roads")}</SectionTitle>
            <ul className="space-y-1">
              {roads.map(({ side, to, street }) => (
                <li key={side}>
                  <button onClick={() => select({ type: "road", a: pos, b: to })} className="flex w-full items-center justify-between rounded-[10px] px-2.5 py-2 text-start hover:bg-subtle">
                    <span className="text-[13px]">
                      {t(`side.${side}` as const)} <span className="num text-[12px] text-ink-2" dir="ltr">→ {fmtPos(to)}</span>
                    </span>
                    <span className="flex items-center gap-2">
                      {street!.closed && <Pill tone="orange">{t("map.closed")}</Pill>}
                      <span className="num text-[11.5px] text-ink-3" dir="ltr">
                        {street!.load}/{street!.capacity} · {street!.travelTime}m
                      </span>
                      <ArrowRight className="size-3.5 text-ink-3 rtl:rotate-180" />
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          </section>
        )}
      </div>
    </div>
  );
}

function RoadInspector({ sim, a, b }: { sim: StateJson; a: Pos; b: Pos }) {
  const t = useApp((s) => s.t);
  const meta = useApp((s) => s.meta);
  const setStreet = useApp((s) => s.setStreet);
  const setRoadworks = useApp((s) => s.setRoadworks);
  const ask = useApp((s) => s.ask);
  const select = useApp((s) => s.select);
  const ab = sim.streets.find((s) => samePos(s.from, a) && samePos(s.to, b));
  const ba = sim.streets.find((s) => samePos(s.from, b) && samePos(s.to, a));
  const [travel, setTravel] = useState(ab?.travelTime ?? 1);
  const [cap, setCap] = useState(ab?.capacity ?? 100);
  useEffect(() => {
    setTravel(ab?.travelTime ?? 1);
    setCap(ab?.capacity ?? 100);
  }, [ab?.travelTime, ab?.capacity, a[0], a[1], b[0], b[1]]);
  if (!ab || !ba) return null;
  const road = `${fmtPos(a)} ↔ ${fmtPos(b)}`;
  const minCap = Math.max(1, ab.load, ba.load);
  const dirty = travel !== ab.travelTime || cap !== ab.capacity || ab.travelTime !== ba.travelTime || ab.capacity !== ba.capacity;

  const toggle = () => {
    if (ab.closed) void setRoadworks(a, b, false);
    else
      ask({
        title: t("insp.closeConfirmTitle", { road }),
        body: t("insp.closeConfirmBody"),
        confirmLabel: t("insp.closeRoad"),
        danger: true,
        onConfirm: async () => {
          await setRoadworks(a, b, true);
        },
      });
  };

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <Header eyebrow={t("map.road")} title={<span className="num" dir="ltr">{road}</span>} right={ab.closed ? <Pill tone="orange">{t("map.closed")}</Pill> : <Pill tone="go">{t("map.open")}</Pill>} />
      <div className="scroll-thin min-h-0 flex-1 space-y-4 overflow-y-auto px-4 pb-4">
        <Button variant={ab.closed ? "cobalt" : "secondary"} className={cx("w-full", !ab.closed && "text-orange ring-orange/40 hover:bg-orange-tint")} icon={<TrafficCone className="size-4" />} onClick={toggle}>
          {ab.closed ? t("insp.reopenRoad") : t("insp.closeRoad")}
        </Button>

        <section className="space-y-2">
          {[ab, ba].map((s) => (
            <div key={fmtPos(s.from)} className="rounded-[14px] bg-subtle p-3">
              <div className="mb-1.5 flex items-center justify-between">
                <span className="num text-[12.5px] text-ink" dir="ltr">
                  {fmtPos(s.from)} → {fmtPos(s.to)}
                </span>
                <span className="num text-[11.5px] text-ink-2" dir="ltr">
                  {s.load}/{s.capacity}
                </span>
              </div>
              <div className="h-1.5 overflow-hidden rounded-full bg-surface">
                <div className={cx("h-full rounded-full", s.load / s.capacity > 0.8 ? "bg-orange" : "bg-cobalt")} style={{ width: `${(s.load / s.capacity) * 100}%` }} />
              </div>
              {s.vehicles.length > 0 && (
                <div className="mt-2 flex flex-wrap gap-1">
                  {s.vehicles.map(([name, left]) => (
                    <button key={name} onClick={() => select({ type: "vehicle", name })} className="rounded-full bg-surface px-1.5 text-[11px] text-ink-2 ring-1 ring-line hover:text-ink" dir="auto">
                      {name} <span className="num text-ink-3">{left}m</span>
                    </button>
                  ))}
                </div>
              )}
            </div>
          ))}
        </section>

        <section className="space-y-2">
          <div className="grid grid-cols-2 gap-2">
            <Field label={t("insp.travelTime")}>
              <NumberInput value={travel} min={1} max={meta?.limits.travel_time_max ?? 60} onChange={setTravel} ariaLabel={t("insp.travelTime")} />
            </Field>
            <Field label={t("insp.capacity")}>
              <NumberInput value={cap} min={minCap} max={meta?.limits.capacity_max ?? 1000} onChange={setCap} ariaLabel={t("insp.capacity")} />
            </Field>
          </div>
          <Button variant={dirty ? "primary" : "secondary"} className="w-full" disabled={!dirty} onClick={() => void setStreet(a, b, travel, cap)}>
            {t("insp.save")}
          </Button>
        </section>
      </div>
    </div>
  );
}

function VehicleInspector({ v }: { v: VehicleJson }) {
  const t = useApp((s) => s.t);
  const min = t("common.min");
  const share = v.travelTime ? v.drivingTime / v.travelTime : 0;
  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <Header
        eyebrow={v.priority ? t("add.priority") : t("add.regular")}
        title={v.name}
        right={v.arrived ? <Pill tone="neutral">{t("an.arrived")}</Pill> : v.noRoute ? <Pill tone="stop">{t("insp.noPlan")}</Pill> : <Pill tone="cobalt">{t("an.onTheWay")}</Pill>}
      />
      <div className="scroll-thin min-h-0 flex-1 space-y-4 overflow-y-auto px-4 pb-4">
        <div className={cx("rounded-[14px] p-3", v.priority ? "bg-orange-tint" : "bg-cobalt-tint")}>
          <div className="text-[11.5px] text-ink-2">{t("insp.status")}</div>
          <p className="mt-0.5 text-[13.5px] leading-snug text-ink">{v.status}</p>
        </div>

        <section>
          <SectionTitle>{t("insp.trip")}</SectionTitle>
          <div className="num mb-3 flex items-center gap-2 text-[13px]" dir="ltr">
            <span className="rounded-full bg-subtle px-2 py-0.5">{fmtPos(v.start)}</span>
            <ArrowRight className="size-3.5 text-ink-3" />
            <span className="rounded-full bg-cobalt-tint px-2 py-0.5 text-cobalt">{fmtPos(v.destination)}</span>
          </div>
          <div className="grid grid-cols-3 gap-2">
            {[
              [t("insp.total"), v.travelTime],
              [t("insp.driving"), v.drivingTime],
              [t("insp.waiting"), v.waitingTime],
            ].map(([k, n]) => (
              <div key={k as string} className="rounded-[12px] bg-subtle px-3 py-2">
                <div className="text-[11px] text-ink-2">{k}</div>
                <div className="num text-[18px] leading-tight">
                  {n} <span className="text-[11px] text-ink-3">{min}</span>
                </div>
              </div>
            ))}
          </div>
          {v.travelTime > 0 && (
            <div className="mt-2 flex h-1.5 overflow-hidden rounded-full bg-subtle" title={`${v.drivingTime} / ${v.waitingTime}`}>
              <div className="bg-cobalt" style={{ width: `${share * 100}%` }} />
              <div className="bg-orange/70" style={{ width: `${(1 - share) * 100}%` }} />
            </div>
          )}
        </section>

        <section>
          <SectionTitle>{t("insp.timeline")}</SectionTitle>
          <ol className="relative ms-1.5 border-s border-line ps-4">
            {v.route.map((p, i) => (
              <li key={`r${i}`} className="relative pb-2">
                <span className="absolute -start-[21px] top-1.5 size-2 rounded-full bg-ink" />
                <span className="num text-[12.5px] text-ink" dir="ltr">
                  {fmtPos(p)}
                </span>
                {i === 0 && <span className="ms-2 text-[11.5px] text-ink-3">{t("legend.start")}</span>}
                {v.arrived && i === v.route.length - 1 && <span className="ms-2 text-[11.5px] text-ink-3">{t("insp.arrivedAt", { pos: "" }).trim()}</span>}
              </li>
            ))}
            {!v.arrived &&
              (v.plannedPath.length ? (
                v.plannedPath.map((p, i) => (
                  <li key={`p${i}`} className="relative pb-2">
                    <span className="absolute -start-[21px] top-1.5 size-2 rounded-full border-2 border-cobalt bg-surface" />
                    <span className="num text-[12.5px] text-cobalt" dir="ltr">
                      {fmtPos(p)}
                    </span>
                    {i === 0 && <span className="ms-2 text-[11.5px] text-ink-3">{t("insp.planned")}</span>}
                  </li>
                ))
              ) : (
                <li className="relative pb-1 text-[12.5px] text-stop">
                  <span className="absolute -start-[21px] top-1.5 size-2 rounded-full bg-stop" />
                  {t("insp.noPlan")}
                </li>
              ))}
          </ol>
        </section>
      </div>
    </div>
  );
}

export function PanelTabs() {
  const t = useApp((s) => s.t);
  const tab = useApp((s) => s.rightTab);
  const setTab = useApp((s) => s.setRightTab);
  return (
    <Segmented
      value={tab}
      onChange={setTab}
      label={t("tab.vehicles")}
      options={[
        { value: "vehicles", label: t("tab.vehicles"), icon: <Car className="size-3.5" /> },
        { value: "add", label: t("tab.add"), icon: <Plus className="size-3.5" /> },
        { value: "city", label: t("tab.city"), icon: <Route className="size-3.5" /> },
      ]}
    />
  );
}

export { ArrowLeft };
