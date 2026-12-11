// Command menu (Ctrl/⌘ K): jump to layers, tools, views, sheets, vehicles and crossroads.
import { useEffect, useMemo, useRef, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import { CarFront, CornerDownLeft, Crosshair, Search, Ambulance } from "lucide-react";
import type { StateJson } from "../api/types";
import { cx } from "../components/ui";
import { useApp } from "../store";
import { useT, type AnyKey } from "../i18n/exp";
import { useExp, type CamView, type Layer, type Sheet, type Tool } from "./store";

interface Item {
  id: string;
  group: AnyKey;
  label: string;
  hint?: string;
  icon?: typeof Search;
  run: () => void;
}

export function Palette({ sim }: { sim: StateJson }) {
  const t = useT();
  const open = useExp((s) => s.palette);
  const setPalette = useExp((s) => s.setPalette);
  const [q, setQ] = useState("");
  const [active, setActive] = useState(0);
  const inputRef = useRef<HTMLInputElement>(null);
  const listRef = useRef<HTMLUListElement>(null);

  useEffect(() => {
    if (open) {
      setQ("");
      setActive(0);
      window.setTimeout(() => inputRef.current?.focus(), 20);
    }
  }, [open]);

  const items = useMemo<Item[]>(() => {
    const e = useExp.getState;
    const app = useApp.getState;
    const close = () => setPalette(false);
    const list: Item[] = [];
    const layers: [Layer, AnyKey][] = [["city", "x.layer.city"], ["heat", "x.layer.heat"], ["routes", "x.layer.routes"], ["graph", "x.layer.graph"], ["dijkstra", "x.layer.dijkstra"]];
    layers.forEach(([l, k], i) => list.push({ id: `layer-${l}`, group: "x.layers", label: t(k), hint: String(i + 1), run: () => (e().setLayer(l), close()) }));
    const tools: [Tool, AnyKey, string][] = [["select", "x.tool.select", "V"], ["add", "x.tool.add", "A"], ["close", "x.tool.close", "R"], ["path", "x.tool.path", "P"]];
    tools.forEach(([x, k, kbd]) => list.push({ id: `tool-${x}`, group: "x.tools", label: t(k), hint: kbd, run: () => (e().setTool(x), close()) }));
    const views: [CamView, AnyKey][] = [["perspective", "x.cam.perspective"], ["iso", "x.cam.iso"], ["top", "x.cam.top"]];
    views.forEach(([v, k]) => list.push({ id: `view-${v}`, group: "x.palette.go", label: t(k), run: () => (e().camera({ kind: "view", view: v }), close()) }));
    list.push({ id: "fit", group: "x.palette.go", label: t("x.cam.fit"), hint: "F", run: () => (e().camera({ kind: "fit" }), close()) });
    list.push({ id: "cine", group: "x.palette.go", label: t("x.cam.cinematic"), run: () => (e().camera({ kind: "cinematic" }), close()) });
    const sheets: [Exclude<Sheet, null>, AnyKey][] = [["scenarios", "x.menu.scenarios"], ["settings", "x.menu.settings"], ["analytics", "x.menu.analytics"], ["console", "x.menu.console"], ["guide", "x.menu.guide"], ["about", "x.menu.about"]];
    sheets.forEach(([s, k]) => list.push({ id: `sheet-${s}`, group: "x.palette.actions", label: t(k), run: () => e().setSheet(s) }));
    list.push({ id: "present", group: "x.palette.actions", label: t("x.p.start"), hint: "⇧P", run: () => (close(), window.dispatchEvent(new CustomEvent("exp:present"))) });
    list.push({ id: "theme", group: "x.palette.actions", label: `${t("x.set.theme")}: ${e().theme === "day" ? t("x.set.night") : t("x.set.day")}`, run: () => (e().setPref("theme", e().theme === "day" ? "night" : "day"), close()) });
    list.push({ id: "lang", group: "x.palette.actions", label: app().lang === "en" ? "العربية" : "English", run: () => (void app().setLang(app().lang === "en" ? "ar" : "en"), close()) });
    list.push({ id: "play", group: "x.palette.actions", label: app().playing ? t("play.pause") : t("play.play"), hint: "Space", run: () => (app().setPlaying(!app().playing), close()) });
    list.push({ id: "run", group: "x.palette.actions", label: t("x.time.run"), run: () => (void app().run(), close()) });
    for (const v of sim.vehicles) {
      list.push({
        id: `veh-${v.name}`,
        group: "x.palette.vehicles",
        label: v.name,
        hint: v.status,
        icon: v.priority ? Ambulance : CarFront,
        run: () => {
          app().select({ type: "vehicle", name: v.name });
          e().camera({ kind: "fitPoints", points: [v.start, ...v.route, ...v.plannedPath, v.destination] });
          close();
        },
      });
    }
    for (const c of sim.crossroads) {
      list.push({
        id: `x-${c.x},${c.y}`,
        group: "x.palette.crossroads",
        label: `(${c.x},${c.y})`,
        hint: c.waiting ? `${c.waiting} ⏳` : undefined,
        icon: Crosshair,
        run: () => {
          app().select({ type: "crossroad", pos: [c.x, c.y] });
          e().camera({ kind: "focus", pos: [c.x * 10, 0, c.y * 10], distance: 46 });
          close();
        },
      });
    }
    return list;
  }, [sim, t, setPalette]);

  const filtered = useMemo(() => {
    const s = q.trim().toLowerCase();
    const base = s ? items.filter((i) => `${i.label} ${i.hint ?? ""} ${t(i.group)}`.toLowerCase().includes(s)) : items.filter((i) => !i.id.startsWith("veh-") && !i.id.startsWith("x-"));
    return base.slice(0, 60);
  }, [items, q, t]);

  useEffect(() => setActive(0), [q]);
  useEffect(() => {
    listRef.current?.querySelector(`[data-i="${active}"]`)?.scrollIntoView({ block: "nearest" });
  }, [active]);

  let lastGroup = "";
  return (
    <AnimatePresence>
      {open && (
        <motion.div className="fixed inset-0 z-[65] flex items-start justify-center px-3 pt-[12vh]" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
          <div className="absolute inset-0 bg-ink/25" onClick={() => setPalette(false)} />
          <motion.div
            role="dialog"
            aria-modal="true"
            aria-label={t("x.menu.command")}
            initial={{ y: -8, scale: 0.98 }}
            animate={{ y: 0, scale: 1 }}
            exit={{ y: -8, opacity: 0 }}
            transition={{ type: "spring", stiffness: 500, damping: 38 }}
            className="relative w-full max-w-[560px] overflow-hidden rounded-[18px] bg-surface shadow-pop ring-1 ring-ink/[0.06]"
          >
            <div className="flex items-center gap-2.5 border-b border-line px-4">
              <Search className="size-4 text-ink-3" />
              <input
                ref={inputRef}
                value={q}
                onChange={(e) => setQ(e.target.value)}
                placeholder={t("x.palette.placeholder")}
                className="h-12 flex-1 bg-transparent text-[14px] outline-none placeholder:text-ink-3"
                role="combobox"
                aria-expanded="true"
                aria-controls="palette-list"
                aria-activedescendant={filtered[active] ? `pal-${active}` : undefined}
                onKeyDown={(e) => {
                  if (e.key === "ArrowDown") {
                    e.preventDefault();
                    setActive((a) => Math.min(filtered.length - 1, a + 1));
                  } else if (e.key === "ArrowUp") {
                    e.preventDefault();
                    setActive((a) => Math.max(0, a - 1));
                  } else if (e.key === "Enter") {
                    filtered[active]?.run();
                  } else if (e.key === "Escape") setPalette(false);
                }}
              />
              <kbd className="num rounded bg-subtle px-1.5 py-0.5 text-[11px] text-ink-3">Esc</kbd>
            </div>
            <ul id="palette-list" ref={listRef} role="listbox" className="scroll-thin max-h-[50vh] overflow-y-auto p-1.5">
              {filtered.length === 0 && <li className="px-3 py-6 text-center text-[13px] text-ink-3">{t("x.palette.empty")}</li>}
              {filtered.map((item, i) => {
                const header = item.group !== lastGroup ? t(item.group) : null;
                lastGroup = item.group;
                const Icon = item.icon;
                return (
                  <li key={item.id}>
                    {header && <div className="px-3 pb-1 pt-2.5 text-[11px] font-medium uppercase tracking-wide text-ink-3">{header}</div>}
                    <button
                      id={`pal-${i}`}
                      data-i={i}
                      role="option"
                      aria-selected={i === active}
                      onMouseMove={() => setActive(i)}
                      onClick={() => item.run()}
                      className={cx("flex h-10 w-full items-center gap-2.5 rounded-[10px] px-3 text-start text-[13.5px]", i === active ? "bg-subtle text-ink" : "text-ink-2")}
                    >
                      {Icon && <Icon className="size-4 text-ink-3" />}
                      <span className="truncate" dir="auto">
                        {item.label}
                      </span>
                      {item.hint && <span className="ms-auto truncate ps-3 text-[11.5px] text-ink-3" dir="auto">{item.hint}</span>}
                      {i === active && <CornerDownLeft className="size-3.5 shrink-0 text-ink-3" />}
                    </button>
                  </li>
                );
              })}
            </ul>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
