import { memo, useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { motion } from "motion/react";
import type { CrossroadJson, Pos, SideName, StateJson, StreetJson, VehicleJson } from "../api/types";
import { fmtPos, samePos, translate } from "../store";
import type { Lang } from "../api/types";
import {
  CAR_L,
  CAR_W,
  CELL,
  MARGIN,
  ROAD,
  SIDES,
  STUB,
  VISIBLE_SLOTS,
  center,
  extent,
  laneSegment,
  loadColor,
  placeVehicle,
  queueSlot,
  roadKey,
  signalPos,
  stopBar,
  streetKey,
} from "./geometry";

export type MapSelection =
  | { type: "crossroad"; pos: Pos }
  | { type: "road"; a: Pos; b: Pos }
  | { type: "vehicle"; name: string }
  | null;

export interface Highlight {
  planned?: Pos[];
  completed?: Pos[];
  preview?: Pos[];
  path?: Pos[];
  start?: Pos | null;
  destination?: Pos | null;
  entry?: { at: Pos; side: SideName } | null;
}

export interface CityMapProps {
  sim: StateJson;
  lang: Lang;
  selection: MapSelection;
  onSelect?: (s: MapSelection) => void;
  onPick?: (pos: Pos) => boolean;
  picking?: boolean;
  highlight?: Highlight;
  heat?: boolean;
  labels?: boolean;
  animSeconds: number;
  command?: { kind: "fit" | "zoomIn" | "zoomOut"; n: number } | null;
  interactiveRoads?: boolean;
  padBottom?: number;
}

type Hover =
  | { type: "crossroad"; c: CrossroadJson; x: number; y: number }
  | { type: "road"; a: StreetJson; b?: StreetJson; x: number; y: number }
  | { type: "vehicle"; v: VehicleJson; x: number; y: number }
  | null;

const SIGNAL = { Green: "#12a150", Yellow: "#f0a500", Red: "#e5484d" } as const;

export function CityMap(props: CityMapProps) {
  const { sim, lang, selection, onSelect, onPick, picking, highlight, heat = true, labels = true, animSeconds, command } = props;
  const t = (k: Parameters<typeof translate>[1], v?: Record<string, string | number>) => translate(lang, k, v);
  const box = useRef<HTMLDivElement>(null);
  const [size, setSize] = useState({ w: 800, h: 600 });
  const [view, setView] = useState({ k: 1, x: 0, y: 0 });
  const [hover, setHover] = useState<Hover>(null);
  const drag = useRef<{ x: number; y: number; vx: number; vy: number; moved: boolean; id: number } | null>(null);
  const justDragged = useRef(false);
  const ext = extent(sim.width, sim.height);

  // ----- viewport -------------------------------------------------------------------
  useLayoutEffect(() => {
    const el = box.current;
    if (!el) return;
    const ro = new ResizeObserver(([entry]) => {
      const r = entry.contentRect;
      setSize({ w: Math.max(200, r.width), h: Math.max(200, r.height) });
    });
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  const fit = useCallback(() => {
    const pad = 12;
    const bottom = props.padBottom ?? 0;
    const k = Math.min((size.w - pad * 2) / ext.w, (size.h - pad * 2 - bottom) / ext.h);
    setView({ k, x: (size.w - ext.w * k) / 2, y: (size.h - bottom - ext.h * k) / 2 });
  }, [size.w, size.h, ext.w, ext.h, props.padBottom]);

  useEffect(() => {
    fit();
  }, [fit, sim.width, sim.height, sim.id]);

  const zoomAt = useCallback((factor: number, cx: number, cy: number) => {
    setView((v) => {
      const minK = Math.min(size.w / ext.w, size.h / ext.h) * 0.5;
      const k = Math.max(minK, Math.min(6, v.k * factor));
      const f = k / v.k;
      return { k, x: cx - (cx - v.x) * f, y: cy - (cy - v.y) * f };
    });
  }, [size.w, size.h, ext.w, ext.h]);

  useEffect(() => {
    if (!command) return;
    if (command.kind === "fit") fit();
    if (command.kind === "zoomIn") zoomAt(1.3, size.w / 2, size.h / 2);
    if (command.kind === "zoomOut") zoomAt(1 / 1.3, size.w / 2, size.h / 2);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [command?.n]);

  useEffect(() => {
    const el = box.current;
    if (!el) return;
    const onWheel = (e: WheelEvent) => {
      e.preventDefault();
      const r = el.getBoundingClientRect();
      zoomAt(Math.exp(-e.deltaY * 0.0015), e.clientX - r.left, e.clientY - r.top);
    };
    el.addEventListener("wheel", onWheel, { passive: false });
    return () => el.removeEventListener("wheel", onWheel);
  }, [zoomAt]);

  const onPointerDown = (e: React.PointerEvent) => {
    if (e.button !== 0) return;
    justDragged.current = false;
    drag.current = { x: e.clientX, y: e.clientY, vx: view.x, vy: view.y, moved: false, id: e.pointerId };
  };
  const onPointerMove = (e: React.PointerEvent) => {
    const d = drag.current;
    if (d) {
      const dx = e.clientX - d.x;
      const dy = e.clientY - d.y;
      if (!d.moved && Math.hypot(dx, dy) > 4) {
        d.moved = true;
        (e.currentTarget as HTMLElement).setPointerCapture(d.id);
        setHover(null);
      }
      if (d.moved) setView((v) => ({ ...v, x: d.vx + dx, y: d.vy + dy }));
    }
  };
  const onPointerUp = (e: React.PointerEvent) => {
    const d = drag.current;
    drag.current = null;
    if (d?.moved) {
      justDragged.current = true;
      (e.currentTarget as HTMLElement).releasePointerCapture?.(d.id);
    }
  };

  // ----- data indexes ----------------------------------------------------------------
  const streetIndex = useMemo(() => {
    const m = new Map<string, StreetJson>();
    for (const s of sim.streets) m.set(streetKey(s.from, s.to), s);
    return m;
  }, [sim.streets]);

  const roads = useMemo(() => {
    const m = new Map<string, { a: StreetJson; b: StreetJson }>();
    for (const s of sim.streets) {
      const key = roadKey(s.from, s.to);
      const entry = m.get(key);
      if (entry) entry.b = s;
      else m.set(key, { a: s, b: s });
    }
    return [...m.values()];
  }, [sim.streets]);

  const crossroadAt = useMemo(() => {
    const m = new Map<string, CrossroadJson>();
    for (const c of sim.crossroads) m.set(`${c.x},${c.y}`, c);
    return m;
  }, [sim.crossroads]);

  const selectedVehicle = selection?.type === "vehicle" ? selection.name : null;

  const pointerPos = (e: React.MouseEvent) => {
    const r = box.current!.getBoundingClientRect();
    return { x: e.clientX - r.left, y: e.clientY - r.top };
  };

  const clickCrossroad = (pos: Pos) => {
    if (justDragged.current) return;
    if (picking && onPick?.(pos)) return;
    onSelect?.({ type: "crossroad", pos });
  };

  const dense = sim.width * sim.height > 120;
  const zoomedOut = view.k < 0.55;

  return (
    <div
      ref={box}
      dir="ltr"
      className="dot-grid relative h-full w-full touch-none select-none overflow-hidden"
      style={{ cursor: drag.current?.moved ? "grabbing" : picking ? "crosshair" : "grab" }}
      onPointerDown={onPointerDown}
      onPointerMove={onPointerMove}
      onPointerUp={onPointerUp}
      onPointerLeave={() => setHover(null)}
      onKeyDown={(e) => {
        if (e.key === "+" || e.key === "=") zoomAt(1.25, size.w / 2, size.h / 2);
        if (e.key === "-") zoomAt(0.8, size.w / 2, size.h / 2);
      }}
    >
      <svg width={size.w} height={size.h} className="block" role="img" aria-label={t("map.fig", { w: sim.width, h: sim.height })}>
        <defs>
          <pattern id="hatch" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
            <rect width="7" height="7" fill="#fff0e7" />
            <line x1="0" y1="0" x2="0" y2="7" stroke="#ff6a1a" strokeWidth="3" />
          </pattern>
          <filter id="block-shadow" x="-10%" y="-10%" width="120%" height="120%">
            <feDropShadow dx="0" dy="1" stdDeviation="1" floodColor="#0b1020" floodOpacity="0.06" />
          </filter>
        </defs>
        <g transform={`translate(${view.x} ${view.y}) scale(${view.k})`}>
          <StaticLayer width={sim.width} height={sim.height} labels={labels} />

          {/* Road overlays: load heat and roadworks */}
          <g>
            {roads.map(({ a, b }) => (
              <RoadOverlay key={roadKey(a.from, a.to)} a={a} b={b} heat={heat} />
            ))}
          </g>

          {/* Road hit targets */}
          {props.interactiveRoads !== false && (
            <g>
              {roads.map(({ a, b }) => {
                const p = center(a.from);
                const q = center(a.to);
                const horizontal = p.y === q.y;
                const x = Math.min(p.x, q.x) + (horizontal ? ROAD / 2 : -ROAD / 2);
                const y = Math.min(p.y, q.y) + (horizontal ? -ROAD / 2 : ROAD / 2);
                const w = horizontal ? CELL - ROAD : ROAD;
                const h = horizontal ? ROAD : CELL - ROAD;
                const selected =
                  selection?.type === "road" && roadKey(selection.a, selection.b) === roadKey(a.from, a.to);
                return (
                  <rect
                    key={roadKey(a.from, a.to)}
                    x={x}
                    y={y}
                    width={w}
                    height={h}
                    rx={4}
                    fill={selected ? "rgb(36 66 255 / 0.10)" : "transparent"}
                    stroke={selected ? "#2442ff" : "transparent"}
                    strokeWidth={1.5}
                    className="cursor-pointer transition-[fill] hover:fill-[rgb(36_66_255/0.06)]"
                    onMouseMove={(e) => setHover({ type: "road", a, b, ...pointerPos(e) })}
                    onMouseLeave={() => setHover(null)}
                    onClick={() => {
                      if (justDragged.current) return;
                      if (picking) return;
                      onSelect?.({ type: "road", a: a.from, b: a.to });
                    }}
                  />
                );
              })}
            </g>
          )}

          {/* Crossroads */}
          <g>
            {sim.crossroads.map((c) => {
              const p = center([c.x, c.y]);
              const selected = selection?.type === "crossroad" && samePos(selection.pos, [c.x, c.y]);
              return (
                <g key={`${c.x},${c.y}`}>
                  <rect
                    x={p.x - ROAD / 2 - 3}
                    y={p.y - ROAD / 2 - 3}
                    width={ROAD + 6}
                    height={ROAD + 6}
                    rx={9}
                    fill={selected ? "rgb(36 66 255 / 0.10)" : "transparent"}
                    stroke={selected ? "#2442ff" : "transparent"}
                    strokeWidth={1.5}
                    className="cursor-pointer hover:fill-[rgb(36_66_255/0.07)] hover:stroke-[#7d8dff]"
                    onMouseMove={(e) => setHover({ type: "crossroad", c, ...pointerPos(e) })}
                    onMouseLeave={() => setHover(null)}
                    onClick={() => clickCrossroad([c.x, c.y])}
                  />
                  {SIDES.map((side) => {
                    const light = c.lights[side];
                    const { a, b } = stopBar([c.x, c.y], side);
                    return (
                      <line
                        key={side}
                        pointerEvents="none"
                        x1={a.x}
                        y1={a.y}
                        x2={b.x}
                        y2={b.y}
                        stroke={SIGNAL[light.state]}
                        strokeWidth={3.4}
                        strokeLinecap="round"
                        style={{ transition: "stroke 380ms ease" }}
                      />
                    );
                  })}
                  {SIDES.map((side) => {
                    const q = c.lights[side].queue.length;
                    if (q <= VISIBLE_SLOTS) return null;
                    const { p: slot } = queueSlot([c.x, c.y], side, VISIBLE_SLOTS);
                    return (
                      <g key={`more-${side}`} pointerEvents="none">
                        <rect x={slot.x - 10} y={slot.y - 6.5} width={20} height={13} rx={6.5} fill="#0b1020" />
                        <text x={slot.x} y={slot.y + 3.2} textAnchor="middle" fontSize={8.5} fill="#fff" fontFamily="IBM Plex Mono">
                          +{q - VISIBLE_SLOTS + 1}
                        </text>
                      </g>
                    );
                  })}
                  {zoomedOut && dense && c.waiting > 0 && (
                    <g pointerEvents="none">
                      <circle cx={p.x} cy={p.y} r={10} fill="#0b1020" />
                      <text x={p.x} y={p.y + 3.5} textAnchor="middle" fontSize={10} fill="#fff" fontFamily="IBM Plex Mono">
                        {c.waiting}
                      </text>
                    </g>
                  )}
                </g>
              );
            })}
          </g>

          {/* Routes */}
          <Routes highlight={highlight} />

          {/* Entry light highlight for the add-vehicle preview */}
          {highlight?.entry && (
            <g pointerEvents="none">
              {(() => {
                const s = signalPos(highlight.entry.at, highlight.entry.side);
                return (
                  <circle cx={s.x} cy={s.y} r={7} fill="none" stroke="#2442ff" strokeWidth={1.6}>
                    <animate attributeName="r" values="6;9;6" dur="1.6s" repeatCount="indefinite" />
                  </circle>
                );
              })()}
            </g>
          )}

          {/* Vehicles */}
          <g>
            {sim.vehicles.map((v) => (
              <Car
                key={v.name}
                v={v}
                streetIndex={streetIndex}
                selected={selectedVehicle === v.name}
                animSeconds={animSeconds}
                onHover={(e) => setHover(e ? { type: "vehicle", v, ...pointerPos(e) } : null)}
                onClick={() => {
                  if (justDragged.current) return;
                  if (picking) return;
                  onSelect?.({ type: "vehicle", name: v.name });
                }}
              />
            ))}
          </g>

          {/* Start / destination markers */}
          <Markers highlight={highlight} />
        </g>
      </svg>

      {hover && <HoverCard hover={hover} lang={lang} crossroadAt={crossroadAt} size={size} />}
    </div>
  );
}

// ----- static layer: blocks, roads, lane markings, labels (memoised per grid size) ------------

const StaticLayer = memo(function StaticLayer({ width, height, labels }: { width: number; height: number; labels: boolean }) {
  const ext = extent(width, height);
  const x0 = MARGIN - STUB - ROAD / 2;
  const y0 = MARGIN - STUB - ROAD / 2;
  const xs = Array.from({ length: width }, (_, i) => MARGIN + i * CELL);
  const ys = Array.from({ length: height }, (_, j) => MARGIN + j * CELL);
  const left = MARGIN - STUB;
  const right = MARGIN + (width - 1) * CELL + STUB;
  const top = MARGIN - STUB;
  const bottom = MARGIN + (height - 1) * CELL + STUB;
  const blocks: { x: number; y: number; w: number; h: number }[] = [];
  for (let i = 0; i < width - 1; i++)
    for (let j = 0; j < height - 1; j++)
      blocks.push({ x: xs[i] + ROAD / 2 + 7, y: ys[j] + ROAD / 2 + 7, w: CELL - ROAD - 14, h: CELL - ROAD - 14 });

  return (
    <g pointerEvents="none">
      {/* Road surface */}
      <rect x={x0} y={y0} width={ext.w - 2 * x0} height={ext.h - 2 * y0} fill="transparent" />
      {ys.map((y) => (
        <rect key={`h${y}`} x={left} y={y - ROAD / 2} width={right - left} height={ROAD} fill="#e1e5ec" />
      ))}
      {xs.map((x) => (
        <rect key={`v${x}`} x={x - ROAD / 2} y={top} width={ROAD} height={bottom - top} fill="#e1e5ec" />
      ))}
      {/* City blocks */}
      {blocks.map((b, i) => (
        <rect key={i} x={b.x} y={b.y} width={b.w} height={b.h} rx={10} fill="#ffffff" filter="url(#block-shadow)" />
      ))}
      {/* Centre lines between opposite lanes */}
      {ys.map((y) => (
        <line key={`ch${y}`} x1={left} x2={right} y1={y} y2={y} stroke="#ffffff" strokeWidth={1.2} strokeDasharray="5 6" />
      ))}
      {xs.map((x) => (
        <line key={`cv${x}`} y1={top} y2={bottom} x1={x} x2={x} stroke="#ffffff" strokeWidth={1.2} strokeDasharray="5 6" />
      ))}
      {/* Crossroad boxes cover the centre lines */}
      {xs.map((x) =>
        ys.map((y) => <rect key={`x${x}-${y}`} x={x - ROAD / 2} y={y - ROAD / 2} width={ROAD} height={ROAD} fill="#dde1e9" />),
      )}
      {labels && (
        <g fontFamily="IBM Plex Mono" fontSize={10.5} fill="#9aa2b5">
          {xs.map((x, i) => (
            <text key={`lx${i}`} x={x} y={top - 12} textAnchor="middle">
              x{i}
            </text>
          ))}
          {ys.map((y, j) => (
            <text key={`ly${j}`} x={left - 12} y={y + 3.5} textAnchor="end">
              y{j}
            </text>
          ))}
        </g>
      )}
    </g>
  );
});

// ----- road overlay: heat and closures ---------------------------------------------------------

const RoadOverlay = memo(function RoadOverlay({ a, b, heat }: { a: StreetJson; b: StreetJson; heat: boolean }) {
  const p = center(a.from);
  const q = center(a.to);
  const horizontal = p.y === q.y;
  if (a.closed) {
    const x = Math.min(p.x, q.x) + (horizontal ? ROAD / 2 + 2 : -ROAD / 2);
    const y = Math.min(p.y, q.y) + (horizontal ? -ROAD / 2 : ROAD / 2 + 2);
    const w = horizontal ? CELL - ROAD - 4 : ROAD;
    const h = horizontal ? ROAD : CELL - ROAD - 4;
    const mx = (p.x + q.x) / 2;
    const my = (p.y + q.y) / 2;
    return (
      <g pointerEvents="none">
        <rect x={x} y={y} width={w} height={h} rx={3} fill="url(#hatch)" opacity={0.9} />
        <circle cx={mx} cy={my} r={9} fill="#ffffff" stroke="#ff6a1a" strokeWidth={1.6} />
        <path d={`M${mx - 3.5} ${my - 3.5} L${mx + 3.5} ${my + 3.5} M${mx + 3.5} ${my - 3.5} L${mx - 3.5} ${my + 3.5}`} stroke="#ff6a1a" strokeWidth={1.8} strokeLinecap="round" />
      </g>
    );
  }
  if (!heat) return null;
  return (
    <g pointerEvents="none">
      {[a, b].map((s) => {
        if (s.load === 0) return null;
        const { a: s0, b: s1 } = laneSegment(s.from, s.to);
        return (
          <line
            key={streetKey(s.from, s.to)}
            x1={s0.x}
            y1={s0.y}
            x2={s1.x}
            y2={s1.y}
            stroke={loadColor(s.load / s.capacity)}
            strokeOpacity={0.28}
            strokeWidth={ROAD / 2 - 2}
            strokeLinecap="round"
          />
        );
      })}
    </g>
  );
});

// ----- routes and markers ----------------------------------------------------------------------

function pathD(path: Pos[]) {
  return path.map((p, i) => `${i ? "L" : "M"}${center(p).x} ${center(p).y}`).join(" ");
}

function Routes({ highlight }: { highlight?: Highlight }) {
  if (!highlight) return null;
  return (
    <g pointerEvents="none" fill="none" strokeLinecap="round" strokeLinejoin="round">
      {highlight.completed && highlight.completed.length > 1 && (
        <path d={pathD(highlight.completed)} stroke="#0b1020" strokeOpacity={0.55} strokeWidth={3.5} />
      )}
      {highlight.planned && highlight.planned.length > 1 && (
        <>
          <path d={pathD(highlight.planned)} stroke="#2442ff" strokeOpacity={0.18} strokeWidth={9} />
          <path d={pathD(highlight.planned)} stroke="#2442ff" strokeWidth={2.5} strokeDasharray="7 5" className="route-flow" />
        </>
      )}
      {highlight.preview && highlight.preview.length > 1 && (
        <>
          <path d={pathD(highlight.preview)} stroke="#2442ff" strokeOpacity={0.16} strokeWidth={10} />
          <path d={pathD(highlight.preview)} stroke="#2442ff" strokeWidth={2.5} strokeDasharray="7 5" className="route-flow" />
        </>
      )}
      {highlight.path && highlight.path.length > 1 && (
        <>
          <path d={pathD(highlight.path)} stroke="#2442ff" strokeOpacity={0.2} strokeWidth={12} />
          <path d={pathD(highlight.path)} stroke="#2442ff" strokeWidth={3.5} />
          {highlight.path.slice(1, -1).map((p, i) => {
            const c = center(p);
            return (
              <g key={i}>
                <circle cx={c.x} cy={c.y} r={7.5} fill="#ffffff" stroke="#2442ff" strokeWidth={1.5} />
                <text x={c.x} y={c.y + 3} textAnchor="middle" fontSize={8} fontFamily="IBM Plex Mono" fill="#2442ff">
                  {i + 1}
                </text>
              </g>
            );
          })}
        </>
      )}
    </g>
  );
}

function Markers({ highlight }: { highlight?: Highlight }) {
  if (!highlight) return null;
  const { start, destination } = highlight;
  return (
    <g pointerEvents="none">
      {start && (
        <g transform={`translate(${center(start).x} ${center(start).y})`}>
          <circle r={11} fill="none" stroke="#0b1020" strokeWidth={2} />
          <circle r={3.5} fill="#0b1020" />
        </g>
      )}
      {destination && (
        <g transform={`translate(${center(destination).x} ${center(destination).y - 4})`}>
          <path d="M0 6 C -8 -2, -8 -14, 0 -14 C 8 -14, 8 -2, 0 6 Z" fill="#2442ff" stroke="#ffffff" strokeWidth={1.5} />
          <circle cy={-7.5} r={2.6} fill="#ffffff" />
        </g>
      )}
    </g>
  );
}

// ----- vehicles ---------------------------------------------------------------------------------

const angleMemory = new Map<string, number>();

function continuousAngle(name: string, angle: number) {
  const previous = angleMemory.get(name);
  let a = angle;
  if (previous !== undefined) {
    while (a - previous > 180) a -= 360;
    while (a - previous < -180) a += 360;
  }
  angleMemory.set(name, a);
  return a;
}

function Car({
  v,
  streetIndex,
  selected,
  animSeconds,
  onHover,
  onClick,
}: {
  v: VehicleJson;
  streetIndex: Map<string, StreetJson>;
  selected: boolean;
  animSeconds: number;
  onHover: (e: React.MouseEvent | null) => void;
  onClick: () => void;
}) {
  const placed = placeVehicle(v, streetIndex);
  const angle = continuousAngle(v.name, placed.angle);
  const hidden = placed.hidden || v.arrived;
  const fill = v.priority ? "#ff6a1a" : "#2442ff";
  return (
    <motion.g
      initial={false}
      animate={{ x: placed.x, y: placed.y, rotate: angle, opacity: hidden ? 0 : 1, scale: hidden ? 0.6 : 1 }}
      transition={{ duration: animSeconds, ease: [0.45, 0, 0.25, 1], opacity: { duration: Math.min(0.3, animSeconds) } }}
      style={{ pointerEvents: hidden ? "none" : "auto" }}
      className="cursor-pointer"
      onMouseMove={(e) => onHover(e)}
      onMouseLeave={() => onHover(null)}
      onClick={(e) => {
        e.stopPropagation();
        onClick();
      }}
    >
      {selected && <circle r={10} fill="none" stroke="#0b1020" strokeWidth={1.6} />}
      <rect x={-CAR_L / 2} y={-CAR_W / 2} width={CAR_L} height={CAR_W} rx={2.4} fill={fill} />
      <rect x={CAR_L / 2 - 3.4} y={-CAR_W / 2 + 1.1} width={1.6} height={CAR_W - 2.2} rx={0.6} fill="#ffffff" opacity={0.85} />
      {v.priority && <circle cx={-1} cy={0} r={1.2} fill="#ffffff" />}
      {v.noRoute && <circle cx={0} cy={-6.5} r={2.2} fill="#e5484d" />}
    </motion.g>
  );
}

// ----- hover card (Caliper "lens" style) -----------------------------------------------------------

function HoverCard({
  hover,
  lang,
  size,
}: {
  hover: NonNullable<Hover>;
  lang: Lang;
  crossroadAt: Map<string, CrossroadJson>;
  size: { w: number; h: number };
}) {
  const t = (k: Parameters<typeof translate>[1], v?: Record<string, string | number>) => translate(lang, k, v);
  const W = 232;
  const flipX = hover.x + W + 24 > size.w;
  const left = flipX ? hover.x - W - 14 : hover.x + 14;
  const top = Math.min(hover.y + 14, size.h - 170);
  let title = "";
  let rows: [string, React.ReactNode][] = [];
  let tag: React.ReactNode = null;

  if (hover.type === "crossroad") {
    const c = hover.c;
    title = `${t("map.crossroad")} ${fmtPos([c.x, c.y])}`;
    rows = SIDES.map((side) => {
      const l = c.lights[side];
      return [
        t(`side.${side}` as const),
        <span key={side} className="inline-flex items-center gap-1.5">
          <span className="inline-block size-1.5 rounded-full" style={{ background: SIGNAL[l.state] }} />
          {l.queue.length}/{l.queueCapacity}
        </span>,
      ];
    });
    tag = <span className="caption">{c.waiting} {t("map.waiting")}</span>;
  } else if (hover.type === "road") {
    const { a, b } = hover;
    title = `${t("map.road")} ${fmtPos(a.from)} ↔ ${fmtPos(a.to)}`;
    rows = [a, b!].map((s) => [`${fmtPos(s.from)} → ${fmtPos(s.to)}`, `${s.load}/${s.capacity} · ${s.travelTime} ${t("common.min")}`]);
    tag = a.closed ? (
      <span className="rounded-full bg-orange-tint px-1.5 py-0.5 text-[10.5px] font-medium text-orange">{t("map.closed")}</span>
    ) : (
      <span className="caption">{t("map.open")}</span>
    );
  } else {
    const v = hover.v;
    title = v.name;
    rows = [
      [t("add.destination"), fmtPos(v.destination)],
      [t("insp.total"), `${v.travelTime} ${t("common.min")}`],
      [t("insp.driving"), `${v.drivingTime} ${t("common.min")}`],
      [t("insp.waiting"), `${v.waitingTime} ${t("common.min")}`],
    ];
    tag = v.priority ? (
      <span className="rounded-full bg-orange-tint px-1.5 py-0.5 text-[10.5px] font-medium text-orange">{t("add.priority")}</span>
    ) : null;
  }

  return (
    <div
      className="pointer-events-none absolute z-20 rounded-[12px] bg-surface p-3 shadow-lens ring-1 ring-line"
      style={{ left, top, width: W }}
      dir={lang === "ar" ? "rtl" : "ltr"}
    >
      <div className="mb-1.5 flex items-center justify-between gap-2">
        <span className="truncate text-[13px] font-medium text-ink" dir="auto">
          {title}
        </span>
        {tag}
      </div>
      {hover.type === "vehicle" && <p className="mb-1.5 text-[12px] leading-snug text-ink-2">{hover.v.status}</p>}
      <div className="space-y-0.5">
        {rows.map(([k, v], i) => (
          <div key={i} className="flex items-center justify-between gap-2 font-mono text-[11px] text-ink-2">
            <span className={lang === "ar" ? "font-sans text-[11.5px]" : ""}>{k}</span>
            <span className="text-ink" dir="ltr">
              {v}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
