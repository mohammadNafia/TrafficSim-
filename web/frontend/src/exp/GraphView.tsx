// Engineering layer: the city as the engine sees it — a directed grid graph. Every number
// shown here is read from the state the backend returned (travel time, load, capacity,
// light state, waiting vehicles). Clicks go through the same actions as the 3D city.
import { useMemo, useRef, useState, type PointerEvent as RPointerEvent, type WheelEvent } from "react";
import type { PathResult, Pos, StateJson } from "../api/types";
import { useApp, samePos } from "../store";
import { clickCrossroad, clickRoad } from "./actions";
import { useExp } from "./store";

const G = 170; // px between crossroads
const SIG = { Green: "#12A150", Yellow: "#F0A500", Red: "#E5484D" } as const;
const OFF: Record<string, [number, number]> = { North: [0, -1], East: [1, 0], South: [0, 1], West: [-1, 0] };

export function GraphView({ sim, pathResult }: { sim: StateJson; pathResult: PathResult | null }) {
  const selection = useApp((s) => s.selection);
  const tool = useExp((s) => s.tool);
  const theme = useExp((s) => s.theme);
  const addDraft = useApp((s) => s.addDraft);
  const preview = useApp((s) => s.preview);
  const night = theme === "night";
  const pad = 70;
  const W = (sim.width - 1) * G + pad * 2;
  const H = (sim.height - 1) * G + pad * 2;
  const [view, setView] = useState({ x: 0, y: 0, k: 1 });
  const drag = useRef<{ x: number; y: number; vx: number; vy: number; moved: boolean } | null>(null);
  const showLabels = sim.width * sim.height <= 144;

  const pairs = useMemo(() => {
    const seen = new Map<string, { a: Pos; b: Pos }>();
    for (const s of sim.streets) {
      const [a, b] = s.from[0] + s.from[1] * 1000 < s.to[0] + s.to[1] * 1000 ? [s.from, s.to] : [s.to, s.from];
      seen.set(`${a}|${b}`, { a, b });
    }
    return [...seen.values()];
  }, [sim.streets]);
  const street = (a: Pos, b: Pos) => sim.streets.find((s) => samePos(s.from, a) && samePos(s.to, b));
  const px = (p: Pos) => [pad + p[0] * G, pad + p[1] * G] as const;

  const pathEdges = useMemo(() => {
    const set = new Set<string>();
    let path: Pos[] = [];
    if (tool === "path" && pathResult?.found) path = pathResult.path;
    else if (tool === "add" && preview) path = preview.path;
    else if (selection?.type === "vehicle") {
      const v = sim.vehicles.find((x) => x.name === selection.name);
      if (v && !v.arrived) path = [v.location.kind === "street" ? v.location.to : v.route[v.route.length - 1] ?? v.start, ...v.plannedPath];
    }
    for (let i = 1; i < path.length; i++) set.add(`${path[i - 1]}>${path[i]}`);
    return set;
  }, [tool, pathResult, preview, selection, sim.vehicles]);

  const ink = night ? "#E8EBF4" : "#0B1020";
  const muted = night ? "#7C859C" : "#9AA2B5";
  const edge = night ? "#3A4258" : "#C9CFDC";
  const nodeFill = night ? "#161C30" : "#FFFFFF";

  const onWheel = (e: WheelEvent<SVGSVGElement>) => {
    const k = Math.min(3, Math.max(0.5, view.k * (e.deltaY > 0 ? 0.9 : 1.1)));
    setView({ ...view, k });
  };
  const onDown = (e: RPointerEvent<SVGSVGElement>) => {
    drag.current = { x: e.clientX, y: e.clientY, vx: view.x, vy: view.y, moved: false };
  };
  const onMove = (e: RPointerEvent<SVGSVGElement>) => {
    const d = drag.current;
    if (!d || e.buttons !== 1) return;
    const dx = e.clientX - d.x;
    const dy = e.clientY - d.y;
    if (Math.abs(dx) + Math.abs(dy) > 4) d.moved = true;
    if (d.moved) setView({ ...view, x: d.vx + dx / view.k, y: d.vy + dy / view.k });
  };
  const wasDrag = () => !!drag.current?.moved;

  return (
    <div className="absolute inset-0 pb-20 pe-3 ps-16 pt-20 md:pb-24 md:ps-24 md:pt-24" dir="ltr" style={{ background: night ? "#0B1020" : "#EEF0F4" }}>
      <svg
        className="h-full w-full touch-none select-none"
        viewBox={`${-view.x + (W - W / view.k) / 2} ${-view.y + (H - H / view.k) / 2} ${W / view.k} ${H / view.k}`}
        preserveAspectRatio="xMidYMid meet"
        onWheel={onWheel}
        onPointerDown={onDown}
        onPointerMove={onMove}
        onPointerUp={() => setTimeout(() => (drag.current = null))}
        role="img"
        aria-label="Road graph"
      >
        <defs>
          <marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">
            <path d="M0,0 L10,5 L0,10 z" fill={muted} />
          </marker>
          <marker id="arrowHi" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">
            <path d="M0,0 L10,5 L0,10 z" fill="#2442FF" />
          </marker>
          <pattern id="dots" width="24" height="24" patternUnits="userSpaceOnUse">
            <circle cx="1" cy="1" r="1" fill={night ? "#232A42" : "#D5DAE4"} />
          </pattern>
        </defs>
        <rect x={-W} y={-H} width={W * 3} height={H * 3} fill="url(#dots)" />

        {pairs.map(({ a, b }) => {
          const [ax, ay] = px(a);
          const [bx, by] = px(b);
          const horizontal = ay === by;
          const ab = street(a, b);
          const ba = street(b, a);
          const closed = !!ab?.closed;
          const selected = selection?.type === "road" && ((samePos(selection.a, a) && samePos(selection.b, b)) || (samePos(selection.a, b) && samePos(selection.b, a)));
          const lane = (s: typeof ab, from: Pos, to: Pos, sign: number) => {
            if (!s) return null;
            const [fx, fy] = px(from);
            const [tx, ty] = px(to);
            const nx = horizontal ? 0 : sign * 7;
            const ny = horizontal ? sign * 7 : 0;
            const shrink = 22;
            const ux = Math.sign(tx - fx);
            const uy = Math.sign(ty - fy);
            const hi = pathEdges.has(`${from}>${to}`);
            const full = s.load >= s.capacity && s.capacity > 0;
            return (
              <g key={`${from}>${to}`}>
                <line
                  x1={fx + ux * shrink + nx}
                  y1={fy + uy * shrink + ny}
                  x2={tx - ux * shrink + nx}
                  y2={ty - uy * shrink + ny}
                  stroke={hi ? "#2442FF" : closed ? "#FF6A1A" : full ? "#E5484D" : edge}
                  strokeWidth={hi ? 3.5 : 2}
                  strokeDasharray={closed ? "6 5" : undefined}
                  markerEnd={closed ? undefined : hi ? "url(#arrowHi)" : "url(#arrow)"}
                />
                {showLabels && !closed && (
                  <text
                    x={(fx + tx) / 2 + (horizontal ? 0 : sign * 12)}
                    y={(fy + ty) / 2 + (horizontal ? ny * 2.4 + 3.5 : 3.5)}
                    textAnchor={horizontal ? "middle" : sign > 0 ? "start" : "end"}
                    fontSize={10.5}
                    fontFamily="IBM Plex Mono, monospace"
                    fill={hi ? "#2442FF" : s.load > 0 ? ink : muted}
                  >
                    {s.travelTime}′ · {s.load}/{s.capacity}
                  </text>
                )}
              </g>
            );
          };
          return (
            <g
              key={`${a}|${b}`}
              className="cursor-pointer"
              onClick={() => {
                if (!wasDrag()) void clickRoad(a, b);
              }}
            >
              <line x1={ax} y1={ay} x2={bx} y2={by} stroke="transparent" strokeWidth={26} />
              {selected && <line x1={ax} y1={ay} x2={bx} y2={by} stroke="#2442FF" strokeOpacity={0.14} strokeWidth={30} strokeLinecap="round" />}
              {lane(ab, a, b, 1)}
              {lane(ba, b, a, -1)}
              {closed && showLabels && (
                <text x={(ax + bx) / 2} y={(ay + by) / 2 + 4} textAnchor="middle" fontSize={11} fontWeight={600} fill="#FF6A1A">
                  ✕
                </text>
              )}
            </g>
          );
        })}

        {sim.crossroads.map((c) => {
          const p: Pos = [c.x, c.y];
          const [x, y] = px(p);
          const selected = selection?.type === "crossroad" && samePos(selection.pos, p);
          const isA = (tool === "add" && samePos(addDraft.start, p)) || (tool === "path" && samePos(useApp.getState().pathDraft.from, p));
          const isB = (tool === "add" && samePos(addDraft.destination, p)) || (tool === "path" && samePos(useApp.getState().pathDraft.to, p));
          return (
            <g
              key={`${c.x},${c.y}`}
              transform={`translate(${x} ${y})`}
              className="cursor-pointer"
              onClick={() => {
                if (!wasDrag()) clickCrossroad(p);
              }}
            >
              {selected && <circle r={24} fill="none" stroke="#2442FF" strokeWidth={2} />}
              <circle r={15} fill={isA ? "#0B1020" : isB ? "#2442FF" : nodeFill} stroke={c.waiting ? ink : edge} strokeWidth={1.5} />
              {(Object.keys(c.lights) as (keyof typeof c.lights)[]).map((side) => {
                const l = c.lights[side];
                const [ox, oy] = OFF[side];
                return <circle key={side} cx={ox * 10} cy={oy * 10} r={3} fill={SIG[l.state]} />;
              })}
              <text y={4} textAnchor="middle" fontSize={9.5} fontFamily="IBM Plex Mono, monospace" fontWeight={500} fill={isA || isB ? "#fff" : ink}>
                {isA ? "A" : isB ? "B" : c.waiting || ""}
              </text>
              {showLabels && (
                <text x={13} y={27} textAnchor="start" fontSize={10} fontFamily="IBM Plex Mono, monospace" fill={muted}>
                  ({c.x},{c.y})
                </text>
              )}
            </g>
          );
        })}
      </svg>
    </div>
  );
}
