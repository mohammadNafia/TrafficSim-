// Everything drawn on top of the city: picking, highlights, routes, barriers, heat, Dijkstra.
import { clickCrossroad, clickRoad } from "../exp/actions";
import { Html, Line } from "@react-three/drei";
import { useFrame, type ThreeEvent } from "@react-three/fiber";
import { useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { useLive } from "../live/client";
import * as THREE from "three";
import type { PathResult, Pos, StateJson, VehicleJson } from "../api/types";
import { useExp } from "../exp/store";
import { samePos, useApp } from "../store";
import { poses } from "./Vehicles";
import {
  CELL,
  HALF,
  LANE,
  QUEUE_SLOTS,
  ROAD,
  SIDES,
  SIGNAL,
  cross,
  dirOf,
  laneSegment,
  queueSlot,
  roadKey,
  routeLine,
  yaw,
} from "./world";

const tmp = new THREE.Object3D();
const COBALT = "#2442FF";
const ORANGE = "#FF6A1A";
const GREEN = "#12A150";

// ----- picking ----------------------------------------------------------------------------------

export function Pickers({ sim }: { sim: StateJson }) {
  const tool = useExp((s) => s.tool);
  const setHover = useExp((s) => s.setHover);
  const crossRef = useRef<THREE.InstancedMesh>(null);
  const roadRef = useRef<THREE.InstancedMesh>(null);
  const roads = useMemo(() => {
    const seen = new Map<string, { a: Pos; b: Pos }>();
    for (const s of sim.streets) {
      const k = roadKey(s.from, s.to);
      if (!seen.has(k)) seen.set(k, { a: s.from, b: s.to });
    }
    return [...seen.values()];
  }, [sim.width, sim.height]); // eslint-disable-line react-hooks/exhaustive-deps
  const nodes = useMemo(() => sim.crossroads.map((c) => [c.x, c.y] as Pos), [sim.width, sim.height]); // eslint-disable-line react-hooks/exhaustive-deps

  useLayoutEffect(() => {
    nodes.forEach((p, i) => {
      tmp.position.set(p[0] * CELL, 0.2, p[1] * CELL);
      tmp.rotation.set(0, 0, 0);
      tmp.scale.set(ROAD + 1.2, 0.4, ROAD + 1.2);
      tmp.updateMatrix();
      crossRef.current!.setMatrixAt(i, tmp.matrix);
    });
    roads.forEach((r, i) => {
      const a = cross(r.a);
      const b = cross(r.b);
      tmp.position.set((a.x + b.x) / 2, 0.15, (a.z + b.z) / 2);
      tmp.rotation.set(0, a.x === b.x ? Math.PI / 2 : 0, 0);
      tmp.scale.set(CELL - ROAD - 1.2, 0.3, ROAD);
      tmp.updateMatrix();
      roadRef.current!.setMatrixAt(i, tmp.matrix);
    });
    for (const m of [crossRef.current!, roadRef.current!]) {
      m.instanceMatrix.needsUpdate = true;
      m.computeBoundingSphere();
    }
  }, [nodes, roads]);

  const crossActive = tool === "select" || tool === "add" || tool === "path";
  const roadActive = tool === "select" || tool === "close";
  const invisible = <meshBasicMaterial transparent opacity={0} depthWrite={false} colorWrite={false} />;

  return (
    <group>
      <instancedMesh
        key={`c${nodes.length}`}
        ref={crossRef}
        args={[undefined, undefined, nodes.length]}
        visible={crossActive}
        onPointerMove={(e: ThreeEvent<PointerEvent>) => {
          if (!crossActive || e.instanceId === undefined) return;
          e.stopPropagation();
          const p = nodes[e.instanceId];
          setHover({ x: e.nativeEvent.clientX, y: e.nativeEvent.clientY, kind: "crossroad", id: `${p[0]},${p[1]}` });
        }}
        onPointerOut={() => setHover(null)}
        onClick={(e: ThreeEvent<MouseEvent>) => {
          if (!crossActive || e.instanceId === undefined || e.delta > 6) return;
          e.stopPropagation();
          clickCrossroad(nodes[e.instanceId]);
        }}
      >
        <boxGeometry args={[1, 1, 1]} />
        {invisible}
      </instancedMesh>
      <instancedMesh
        key={`r${roads.length}`}
        ref={roadRef}
        args={[undefined, undefined, roads.length]}
        visible={roadActive}
        onPointerMove={(e: ThreeEvent<PointerEvent>) => {
          if (!roadActive || e.instanceId === undefined) return;
          e.stopPropagation();
          const r = roads[e.instanceId];
          setHover({ x: e.nativeEvent.clientX, y: e.nativeEvent.clientY, kind: "road", id: `${r.a[0]},${r.a[1]}|${r.b[0]},${r.b[1]}` });
        }}
        onPointerOut={() => setHover(null)}
        onClick={(e: ThreeEvent<MouseEvent>) => {
          if (!roadActive || e.instanceId === undefined || e.delta > 6) return;
          e.stopPropagation();
          const r = roads[e.instanceId];
          void clickRoad(r.a, r.b);
        }}
      >
        <boxGeometry args={[1, 1, 1]} />
        {invisible}
      </instancedMesh>
    </group>
  );
}

// ----- small shapes ------------------------------------------------------------------------------

function Ring({ x, z, r = 1.9, color = COBALT, pulse = false, width = 0.18 }: { x: number; z: number; r?: number; color?: string; pulse?: boolean; width?: number }) {
  const ref = useRef<THREE.Mesh>(null);
  useFrame(({ clock }) => {
    if (!ref.current || !pulse) return;
    const s = 1 + 0.08 * Math.sin(clock.elapsedTime * 4);
    ref.current.scale.set(s, s, s);
  });
  return (
    <mesh ref={ref} position={[x, 0.05, z]} rotation-x={-Math.PI / 2}>
      <ringGeometry args={[r - width, r, 48]} />
      <meshBasicMaterial color={color} transparent opacity={0.9} toneMapped={false} />
    </mesh>
  );
}

export function Pin({ pos, color = COBALT, label }: { pos: Pos; color?: string; label?: string }) {
  const ref = useRef<THREE.Group>(null);
  const c = cross(pos);
  useFrame(({ clock }) => {
    if (ref.current) ref.current.position.y = 1.6 + Math.sin(clock.elapsedTime * 2.4) * 0.12;
  });
  return (
    <group position={[c.x, 0, c.z]}>
      <group ref={ref}>
        <mesh position={[0, 0.5, 0]} castShadow>
          <sphereGeometry args={[0.42, 20, 16]} />
          <meshStandardMaterial color={color} roughness={0.35} />
        </mesh>
        <mesh position={[0, 0.02, 0]} rotation-x={Math.PI}>
          <coneGeometry args={[0.3, 0.75, 16]} />
          <meshStandardMaterial color={color} roughness={0.35} />
        </mesh>
        <mesh position={[0, 0.5, 0.0]}>
          <sphereGeometry args={[0.16, 12, 10]} />
          <meshBasicMaterial color="#FFFFFF" />
        </mesh>
        {label && (
          <Html position={[0, 1.35, 0]} center zIndexRange={[20, 0]} pointerEvents="none">
            <div className="pin-label">{label}</div>
          </Html>
        )}
      </group>
      <Ring x={0} z={0} r={0.9} width={0.12} color={color} pulse />
    </group>
  );
}

/** A route along the lanes, with flowing dashes. */
function Route({ path, color = COBALT, width = 4, dashed = true, opacity = 1, y = 0.08 }: { path: Pos[]; color?: string; width?: number; dashed?: boolean; opacity?: number; y?: number }) {
  const ref = useRef<any>(null); // eslint-disable-line @typescript-eslint/no-explicit-any
  const points = useMemo(() => routeLine(path, y), [path, y]);
  useFrame((_, dt) => {
    if (ref.current?.material && dashed) ref.current.material.dashOffset -= dt * 1.6;
  });
  if (points.length < 2) return null;
  return (
    <Line
      ref={ref}
      points={points}
      color={color}
      lineWidth={width}
      dashed={dashed}
      dashSize={0.9}
      gapSize={0.45}
      transparent
      opacity={opacity}
      toneMapped={false}
    />
  );
}

// ----- selection & hover ----------------------------------------------------------------------------

export function remainingPath(v: VehicleJson): Pos[] {
  const loc = v.location;
  const anchor: Pos[] = loc.kind === "light" ? [loc.at] : loc.kind === "street" ? [loc.from, loc.to] : [];
  const out: Pos[] = [...anchor];
  for (const p of v.plannedPath) if (!out.length || !samePos(out[out.length - 1], p)) out.push(p);
  return out;
}

function FollowRing({ name, color, label }: { name: string; color: string; label?: string }) {
  const ref = useRef<THREE.Group>(null);
  useFrame(({ clock }) => {
    const p = poses.get(name);
    const g = ref.current;
    if (!g) return;
    g.visible = !!p?.visible;
    if (!p) return;
    g.position.set(p.x, 0, p.z);
    const s = 1 + 0.1 * Math.sin(clock.elapsedTime * 5);
    g.children[0].scale.set(s, s, s);
  });
  return (
    <group ref={ref}>
      <mesh position={[0, 0.06, 0]} rotation-x={-Math.PI / 2}>
        <ringGeometry args={[0.78, 0.95, 40]} />
        <meshBasicMaterial color={color} toneMapped={false} />
      </mesh>
      <Html position={[0, 1.25, 0]} center zIndexRange={[30, 0]} pointerEvents="none">
        <div className="car-tag" style={{ borderColor: color }}>
          <span style={{ background: color }} />
          {label ?? name}
        </div>
      </Html>
    </group>
  );
}

/** Shared live city: vehicles that someone just added pulse for a few seconds, with their name. */
export function FreshVehicles({ sim }: { sim: StateJson }) {
  const fresh = useLive((s) => s.fresh);
  const world = useApp((s) => s.world);
  const selected = useApp((s) => (s.selection?.type === "vehicle" ? s.selection.name : null));
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    if (!fresh.length) return;
    const id = window.setInterval(() => setNow(Date.now()), 500);
    return () => window.clearInterval(id);
  }, [fresh.length]);
  if (world !== "live") return null;
  const moving = new Set(sim.vehicles.filter((v) => !v.arrived).map((v) => v.name));
  return (
    <group>
      {fresh
        .filter((f) => f.until > now && moving.has(f.name) && f.name !== selected)
        .map((f) => (
          <FollowRing key={`fresh-${f.name}`} name={f.name} color={f.mine ? COBALT : GREEN} label={f.who ? `${f.name} · ${f.who}` : f.name} />
        ))}
    </group>
  );
}

export function Selection({ sim }: { sim: StateJson }) {
  const selection = useApp((s) => s.selection);
  const hover = useExp((s) => s.hover);
  const tool = useExp((s) => s.tool);
  const out: React.ReactNode[] = [];
  if (hover?.kind === "crossroad" && tool !== "close") {
    const [x, y] = hover.id.split(",").map(Number);
    out.push(<Ring key="hc" x={x * CELL} z={y * CELL} r={2.3} width={0.14} color={tool === "select" ? "#0B1020" : COBALT} />);
  }
  if (hover?.kind === "road") {
    const [a, b] = hover.id.split("|").map((p) => p.split(",").map(Number) as Pos);
    out.push(<RoadOutline key="hr" a={a} b={b} color={tool === "close" ? ORANGE : "#0B1020"} />);
  }
  if (selection?.type === "crossroad") {
    const c = cross(selection.pos);
    out.push(<Ring key="sc" x={c.x} z={c.z} r={2.6} color={COBALT} pulse />);
  }
  if (selection?.type === "road") out.push(<RoadOutline key="sr" a={selection.a} b={selection.b} color={COBALT} />);
  if (selection?.type === "vehicle") {
    const v = sim.vehicles.find((x) => x.name === selection.name);
    if (v) {
      const color = v.priority ? ORANGE : COBALT;
      out.push(<FollowRing key="sv" name={v.name} color={color} />);
      if (v.route.length > 1) out.push(<Route key="done" path={v.route} color="#0B1020" width={2.5} dashed={false} opacity={0.35} y={0.07} />);
      if (!v.arrived) {
        out.push(<Route key="plan" path={remainingPath(v)} color={color} width={5} />);
        out.push(<Pin key="dest" pos={v.destination} color={color} />);
      }
    }
  }
  return <group>{out}</group>;
}

function RoadOutline({ a, b, color }: { a: Pos; b: Pos; color: string }) {
  const ca = cross(a);
  const cb = cross(b);
  const horizontal = ca.z === cb.z;
  const len = CELL - ROAD - 0.4;
  const x = (ca.x + cb.x) / 2;
  const z = (ca.z + cb.z) / 2;
  const pts: [number, number, number][] = horizontal
    ? [[x - len / 2, 0.06, z - HALF], [x + len / 2, 0.06, z - HALF], [x + len / 2, 0.06, z + HALF], [x - len / 2, 0.06, z + HALF], [x - len / 2, 0.06, z - HALF]]
    : [[x - HALF, 0.06, z - len / 2], [x + HALF, 0.06, z - len / 2], [x + HALF, 0.06, z + len / 2], [x - HALF, 0.06, z + len / 2], [x - HALF, 0.06, z - len / 2]];
  return <Line points={pts} color={color} lineWidth={3} toneMapped={false} />;
}

// ----- add-vehicle preview ---------------------------------------------------------------------------

export function AddPreview() {
  const tool = useExp((s) => s.tool);
  const draft = useApp((s) => s.addDraft);
  const preview = useApp((s) => s.preview);
  if (tool !== "add") return null;
  const color = draft.priority ? ORANGE : COBALT;
  return (
    <group>
      {draft.start && <Pin pos={draft.start} color="#0B1020" label="A" />}
      {draft.destination && <Pin pos={draft.destination} color={color} label="B" />}
      {preview && preview.path.length > 1 && <Route path={preview.path} color={color} width={5} />}
      {preview?.entrySide && (() => {
        const s = queueSlot(preview.start, preview.entrySide, 0);
        return <Ring x={s.p.x} z={s.p.z} r={0.75} width={0.14} color={color} pulse />;
      })()}
    </group>
  );
}

// ----- roadworks ---------------------------------------------------------------------------------------

function stripeTexture() {
  const c = document.createElement("canvas");
  c.width = 64;
  c.height = 16;
  const g = c.getContext("2d")!;
  g.fillStyle = "#FFFFFF";
  g.fillRect(0, 0, 64, 16);
  g.fillStyle = ORANGE;
  for (let x = -16; x < 64; x += 16) {
    g.beginPath();
    g.moveTo(x, 16);
    g.lineTo(x + 8, 0);
    g.lineTo(x + 16, 0);
    g.lineTo(x + 8, 16);
    g.fill();
  }
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}
let stripes: THREE.CanvasTexture | null = null;

function Barrier({ a, b }: { a: Pos; b: Pos }) {
  const group = useRef<THREE.Group>(null);
  const born = useRef(performance.now());
  stripes ??= stripeTexture();
  useFrame(() => {
    const t = Math.min(1, (performance.now() - born.current) / 600);
    if (group.current) group.current.scale.y = 1 - Math.pow(1 - t, 3);
  });
  const ca = cross(a);
  const cb = cross(b);
  const d = dirOf(a, b);
  const rot = yaw(d) + Math.PI / 2;
  const ends = [
    { x: ca.x + d.x * (HALF + 1.6), z: ca.z + d.z * (HALF + 1.6) },
    { x: cb.x - d.x * (HALF + 1.6), z: cb.z - d.z * (HALF + 1.6) },
  ];
  const mid = { x: (ca.x + cb.x) / 2, z: (ca.z + cb.z) / 2 };
  const len = CELL - ROAD - 3.6;
  const cones = [-2, -1, 0, 1, 2].map((k) => ({ x: mid.x + d.x * k * (len / 5), z: mid.z + d.z * k * (len / 5) }));
  return (
    <group ref={group}>
      <mesh position={[mid.x, 0.03, mid.z]} rotation={[-Math.PI / 2, 0, yaw(d)]}>
        <planeGeometry args={[len + 2.4, ROAD - 0.3]} />
        <meshBasicMaterial color={ORANGE} transparent opacity={0.16} toneMapped={false} />
      </mesh>
      {ends.map((e, i) => (
        <group key={i} position={[e.x, 0, e.z]} rotation-y={rot}>
          <mesh position={[0, 0.55, 0]} castShadow>
            <boxGeometry args={[ROAD - 0.2, 0.26, 0.08]} />
            <meshStandardMaterial map={stripes} roughness={0.6} />
          </mesh>
          {[-1, 1].map((s) => (
            <mesh key={s} position={[s * (HALF - 0.25), 0.3, 0]} castShadow>
              <boxGeometry args={[0.08, 0.6, 0.08]} />
              <meshStandardMaterial color="#0B1020" />
            </mesh>
          ))}
        </group>
      ))}
      {cones.map((c, i) => (
        <mesh key={i} position={[c.x, 0.22, c.z]} castShadow>
          <coneGeometry args={[0.16, 0.44, 12]} />
          <meshStandardMaterial color={ORANGE} roughness={0.5} />
        </mesh>
      ))}
    </group>
  );
}

export function ClosedRoads({ sim }: { sim: StateJson }) {
  const closed = useMemo(() => {
    const seen = new Map<string, { a: Pos; b: Pos }>();
    for (const s of sim.streets) if (s.closed) seen.set(roadKey(s.from, s.to), { a: s.from, b: s.to });
    return [...seen.entries()];
  }, [sim.streets]);
  return (
    <group>
      {closed.map(([k, r]) => (
        <Barrier key={k} a={r.a} b={r.b} />
      ))}
    </group>
  );
}

// ----- queue overflow badges ------------------------------------------------------------------------

export function QueueBadges({ sim }: { sim: StateJson }) {
  const items: { key: string; x: number; z: number; n: number }[] = [];
  for (const c of sim.crossroads)
    for (const side of SIDES) {
      const q = c.lights[side].queue.length;
      if (q > QUEUE_SLOTS) {
        const { p } = queueSlot([c.x, c.y], side, QUEUE_SLOTS - 1);
        items.push({ key: `${c.x},${c.y},${side}`, x: p.x, z: p.z, n: q - QUEUE_SLOTS });
      }
    }
  return (
    <group>
      {items.map((it) => (
        <Html key={it.key} position={[it.x, 0.9, it.z]} center zIndexRange={[15, 0]} pointerEvents="none">
          <div className="queue-badge">+{it.n}</div>
        </Html>
      ))}
    </group>
  );
}

// ----- heatmap layer -----------------------------------------------------------------------------------

/** Colour for a number of vehicles (0, 1, 2, 3, 4+). */
import { HEAT, heatIndex } from "./perf";
export { HEAT, heatIndex };

export function HeatLayer({ sim }: { sim: StateJson }) {
  const laneRef = useRef<THREE.InstancedMesh>(null);
  const colRef = useRef<THREE.InstancedMesh>(null);
  const lights = useMemo(() => {
    const out: { at: Pos; side: (typeof SIDES)[number]; n: number; full: boolean }[] = [];
    for (const c of sim.crossroads)
      for (const side of SIDES) {
        const l = c.lights[side];
        out.push({ at: [c.x, c.y], side, n: l.queue.length, full: l.queue.length >= l.queueCapacity });
      }
    return out;
  }, [sim]);
  useLayoutEffect(() => {
    const lanes = laneRef.current;
    const cols = colRef.current;
    if (!lanes || !cols) return;
    const color = new THREE.Color();
    sim.streets.forEach((s, i) => {
      const { a, b, d } = laneSegment(s.from, s.to);
      tmp.position.set((a.x + b.x) / 2, 0.045, (a.z + b.z) / 2);
      tmp.rotation.set(0, yaw(d), 0);
      tmp.scale.set(Math.hypot(b.x - a.x, b.z - a.z) + 0.6, 1, LANE * 1.55);
      tmp.updateMatrix();
      lanes.setMatrixAt(i, tmp.matrix);
      lanes.setColorAt(i, color.set(s.closed ? "#0B1020" : s.load >= s.capacity ? SIGNAL.Red : HEAT[heatIndex(s.load)]));
    });
    lights.forEach((l, i) => {
      const { p } = queueSlot(l.at, l.side, 0);
      const h = l.n ? 0.25 + Math.min(l.n, 14) * 0.32 : 0;
      tmp.position.set(p.x, h / 2 + 0.05, p.z);
      tmp.rotation.set(0, 0, 0);
      tmp.scale.set(1, Math.max(h, 0.001), 1);
      tmp.updateMatrix();
      cols.setMatrixAt(i, tmp.matrix);
      cols.setColorAt(i, color.set(l.full ? SIGNAL.Red : HEAT[heatIndex(Math.ceil(l.n / 2))]));
    });
    for (const m of [lanes, cols]) {
      m.instanceMatrix.needsUpdate = true;
      if (m.instanceColor) m.instanceColor.needsUpdate = true;
      m.computeBoundingSphere();
    }
  }, [sim, lights]);
  return (
    <group>
      <instancedMesh key={`hl${sim.streets.length}`} ref={laneRef} args={[undefined, undefined, sim.streets.length]}>
        <boxGeometry args={[1, 0.03, 1]} />
        <meshBasicMaterial toneMapped={false} />
      </instancedMesh>
      <instancedMesh key={`hc${lights.length}`} ref={colRef} args={[undefined, undefined, lights.length]} castShadow>
        <cylinderGeometry args={[0.32, 0.32, 1, 14]} />
        <meshStandardMaterial roughness={0.5} />
      </instancedMesh>
    </group>
  );
}

// ----- navigation layer: every planned route ---------------------------------------------------------

export function RoutesLayer({ sim }: { sim: StateJson }) {
  const changed = useExp((s) => s.routesChanged);
  const active = sim.vehicles.filter((v) => !v.arrived && v.plannedPath.length).slice(0, 160);
  const destinations = new Map<string, { pos: Pos; n: number; priority: boolean }>();
  for (const v of active) {
    const k = `${v.destination[0]},${v.destination[1]}`;
    const cur = destinations.get(k);
    destinations.set(k, { pos: v.destination, n: (cur?.n ?? 0) + 1, priority: (cur?.priority ?? false) || v.priority });
  }
  return (
    <group>
      {active.map((v) => (
        <Route
          key={v.name}
          path={remainingPath(v)}
          color={v.priority ? ORANGE : changed.has(v.name) ? "#0B1020" : COBALT}
          width={v.priority || changed.has(v.name) ? 3.6 : 2}
          opacity={v.priority || changed.has(v.name) ? 1 : 0.55}
          dashed={v.priority || changed.has(v.name)}
          y={0.06 + (v.priority ? 0.02 : 0)}
        />
      ))}
      {[...destinations.values()].map((d) => {
        const c = cross(d.pos);
        return (
          <group key={`${d.pos}`}>
            <Ring x={c.x} z={c.z} r={1.1} width={0.22} color={d.priority ? ORANGE : COBALT} />
            <Html position={[c.x, 0.4, c.z]} center zIndexRange={[12, 0]} pointerEvents="none">
              <div className="dest-badge">{d.n}</div>
            </Html>
          </group>
        );
      })}
    </group>
  );
}

// ----- Dijkstra: the original algorithm's recorded execution ---------------------------------------

export function DijkstraLayer({ result }: { result: PathResult | null }) {
  const step = useExp((s) => s.dijkstraStep);
  const draft = useApp((s) => s.pathDraft);
  const discRef = useRef<THREE.InstancedMesh>(null);
  const trace = result?.trace ?? [];
  const shown = trace.slice(0, step);
  const settled = new Map<string, { pos: Pos; distance: number; order: number }>();
  const frontier = new Map<string, { pos: Pos; distance: number }>();
  let current: Pos | null = null;
  let lastRelax: { from: Pos; to: Pos } | null = null;
  for (const t of shown) {
    const k = `${t.pos[0]},${t.pos[1]}`;
    if (t.op === "settle") {
      settled.set(k, { pos: t.pos, distance: t.distance, order: settled.size + 1 });
      frontier.delete(k);
      current = t.pos;
    } else if (t.op === "relax") {
      if (!settled.has(k)) frontier.set(k, { pos: t.pos, distance: t.distance });
      if (current) lastRelax = { from: current, to: t.pos };
    }
  }
  const done = result && step >= trace.length;
  const list = [...settled.values()];
  const maxD = Math.max(1, ...list.map((s) => s.distance));
  useLayoutEffect(() => {
    const m = discRef.current;
    if (!m) return;
    const color = new THREE.Color();
    list.forEach((s, i) => {
      const c = cross(s.pos);
      tmp.position.set(c.x, 0.06, c.z);
      tmp.rotation.set(0, 0, 0);
      tmp.scale.set(1, 1, 1);
      tmp.updateMatrix();
      m.setMatrixAt(i, tmp.matrix);
      color.set("#7D8DFF").lerp(new THREE.Color("#0B1020"), s.distance / maxD * 0.65);
      m.setColorAt(i, color);
    });
    m.count = list.length;
    m.instanceMatrix.needsUpdate = true;
    if (m.instanceColor) m.instanceColor.needsUpdate = true;
  });
  const labels = list.length <= 120;
  return (
    <group>
      <instancedMesh ref={discRef} args={[undefined, undefined, 400]} frustumCulled={false}>
        <cylinderGeometry args={[1.05, 1.05, 0.06, 28]} />
        <meshBasicMaterial transparent opacity={0.85} toneMapped={false} />
      </instancedMesh>
      {[...frontier.values()].map((f) => {
        const c = cross(f.pos);
        return <Ring key={`f${f.pos}`} x={c.x} z={c.z} r={1.15} width={0.16} color="#7D8DFF" />;
      })}
      {labels &&
        list.map((s) => {
          const c = cross(s.pos);
          return (
            <Html key={`l${s.pos}`} position={[c.x, 0.3, c.z]} center zIndexRange={[12, 0]} pointerEvents="none">
              <div className="dj-label">{s.distance}</div>
            </Html>
          );
        })}
      {lastRelax && !done && (
        <Line
          points={[
            [cross(lastRelax.from).x, 0.3, cross(lastRelax.from).z],
            [cross(lastRelax.to).x, 0.3, cross(lastRelax.to).z],
          ]}
          color={ORANGE}
          lineWidth={5}
          toneMapped={false}
        />
      )}
      {done && result?.found && <Route path={result.path} color={COBALT} width={7} />}
      {draft.from && <Pin pos={draft.from} color="#0B1020" label="A" />}
      {draft.to && <Pin pos={draft.to} color={COBALT} label="B" />}
    </group>
  );
}

export { LANE };
