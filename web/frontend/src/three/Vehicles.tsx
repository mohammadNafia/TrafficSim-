// Vehicles as instanced meshes. Each one eases from its previous engine pose to its new
// engine pose — the animation only interpolates real states, it never invents movement.
import { useFrame, type ThreeEvent } from "@react-three/fiber";
import { useEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import type { StateJson } from "../api/types";
import { useExp } from "../exp/store";
import { useApp } from "../store";
import { PALETTES, placeVehicle, streetKey, type Pose } from "./world";

/** Current on-screen pose of every vehicle (read by overlays and the follow camera). */
export const poses = new Map<string, { x: number; z: number; rot: number; visible: boolean }>();

interface Anim {
  from: Pose;
  to: Pose;
  t0: number;
  dur: number;
  priority: boolean;
  noRoute: boolean;
  born: number;
}

const tmp = new THREE.Object3D();
const col = new THREE.Color();
const ease = (t: number) => (t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2);
const lerpAngle = (a: number, b: number, t: number) => {
  let d = ((b - a + Math.PI) % (Math.PI * 2)) - Math.PI;
  if (d < -Math.PI) d += Math.PI * 2;
  return a + d * t;
};

export function Vehicles({ sim, theme, duration }: { sim: StateJson; theme: "day" | "night"; duration: number }) {
  const pal = PALETTES[theme];
  const anims = useRef(new Map<string, Anim>());
  const names = useRef<string[]>([]);
  const capacity = Math.max(64, 2 ** Math.ceil(Math.log2(Math.max(1, sim.vehicles.length))));
  const bodyRef = useRef<THREE.InstancedMesh>(null);
  const cabinRef = useRef<THREE.InstancedMesh>(null);
  const beaconRef = useRef<THREE.InstancedMesh>(null);
  const lightRef = useRef<THREE.InstancedMesh>(null);
  const select = useApp((s) => s.select);
  const setHover = useExp((s) => s.setHover);
  const tool = useExp((s) => s.tool);

  // New engine state -> new animation targets.
  useEffect(() => {
    const now = performance.now() / 1000;
    const streets = new Map(sim.streets.map((s) => [streetKey(s.from, s.to), s]));
    const seen = new Set<string>();
    for (const v of sim.vehicles) {
      seen.add(v.name);
      const target = placeVehicle(v, streets);
      const prev = anims.current.get(v.name);
      if (!prev) {
        anims.current.set(v.name, {
          from: target,
          to: target,
          t0: now,
          dur: 0.001,
          priority: v.priority,
          noRoute: v.noRoute,
          born: v.arrived ? -10 : now,
        });
        continue;
      }
      const cur = currentPose(prev, now);
      anims.current.set(v.name, { ...prev, from: cur, to: target, t0: now, dur: Math.max(0.001, duration), noRoute: v.noRoute });
    }
    for (const name of [...anims.current.keys()]) if (!seen.has(name)) anims.current.delete(name);
    names.current = sim.vehicles.map((v) => v.name);
  }, [sim, duration]);

  useFrame(() => {
    const body = bodyRef.current;
    const cabin = cabinRef.current;
    const beacon = beaconRef.current;
    const lights = lightRef.current;
    if (!body || !cabin || !beacon || !lights) return;
    const now = performance.now() / 1000;
    const list = names.current;
    for (let i = 0; i < capacity; i++) {
      const a = i < list.length ? anims.current.get(list[i]) : undefined;
      if (!a) {
        tmp.scale.setScalar(0);
        tmp.updateMatrix();
        body.setMatrixAt(i, tmp.matrix);
        cabin.setMatrixAt(i, tmp.matrix);
        beacon.setMatrixAt(i, tmp.matrix);
        lights.setMatrixAt(i, tmp.matrix);
        continue;
      }
      const p = currentPose(a, now);
      const t = Math.min(1, (now - a.t0) / a.dur);
      // appear with a small pop; disappear (arrived, overflow) by shrinking
      const pop = Math.min(1, (now - a.born) / 0.35);
      const shown = a.to.hidden ? 1 - ease(t) : a.from.hidden ? ease(t) : 1;
      const s = Math.max(0, shown * (0.6 + 0.4 * ease(pop)));
      poses.set(list[i], { x: p.x, z: p.z, rot: p.rot, visible: s > 0.05 });
      const len = a.priority ? 1.22 : 1;
      tmp.position.set(p.x, 0.2, p.z);
      tmp.rotation.set(0, p.rot, 0);
      tmp.scale.set(s * len, s, s);
      tmp.updateMatrix();
      body.setMatrixAt(i, tmp.matrix);
      body.setColorAt(i, col.set(a.priority ? pal.priority : a.noRoute ? pal.noRoute : pal.car));
      tmp.position.set(p.x - Math.cos(p.rot) * 0.06, 0.42, p.z + Math.sin(p.rot) * 0.06);
      tmp.scale.set(s * (a.priority ? 1.3 : 1), s, s);
      tmp.updateMatrix();
      cabin.setMatrixAt(i, tmp.matrix);
      tmp.position.set(p.x + Math.cos(p.rot) * 0.05, 0.56, p.z - Math.sin(p.rot) * 0.05);
      tmp.scale.setScalar(a.priority ? s : 0);
      tmp.updateMatrix();
      beacon.setMatrixAt(i, tmp.matrix);
      // beacon blinks (non-colour cue for priority as well)
      beacon.setColorAt(i, col.set(Math.floor(now * 3 + i) % 2 ? "#FFFFFF" : pal.priority));
      tmp.position.set(p.x + Math.cos(p.rot) * 0.5, 0.2, p.z - Math.sin(p.rot) * 0.5);
      tmp.scale.setScalar(theme === "night" ? s : 0);
      tmp.updateMatrix();
      lights.setMatrixAt(i, tmp.matrix);
    }
    for (const m of [body, cabin, beacon, lights]) {
      m.instanceMatrix.needsUpdate = true;
      if (m.instanceColor) m.instanceColor.needsUpdate = true;
    }
    body.count = cabin.count = beacon.count = lights.count = Math.min(capacity, Math.max(list.length, 1));
  });

  const pick = (e: ThreeEvent<PointerEvent | MouseEvent>) => (e.instanceId !== undefined ? names.current[e.instanceId] : undefined);
  const handlers = useMemo(
    () => ({
      onPointerMove: (e: ThreeEvent<PointerEvent>) => {
        const name = pick(e);
        if (!name) return;
        e.stopPropagation();
        setHover({ x: e.nativeEvent.clientX, y: e.nativeEvent.clientY, kind: "vehicle", id: name });
      },
      onPointerOut: () => setHover(null),
      onClick: (e: ThreeEvent<MouseEvent>) => {
        const name = pick(e);
        if (!name || e.delta > 6 || tool !== "select") return;
        e.stopPropagation();
        select({ type: "vehicle", name });
      },
    }),
    [select, setHover, tool],
  );

  return (
    <group>
      <instancedMesh key={`b${capacity}`} ref={bodyRef} args={[undefined, undefined, capacity]} castShadow {...handlers} frustumCulled={false}>
        <boxGeometry args={[0.98, 0.3, 0.52]} />
        <meshStandardMaterial roughness={0.45} metalness={0.05} />
      </instancedMesh>
      <instancedMesh key={`c${capacity}`} ref={cabinRef} args={[undefined, undefined, capacity]} castShadow frustumCulled={false}>
        <boxGeometry args={[0.5, 0.2, 0.44]} />
        <meshStandardMaterial color={pal.carCabin} roughness={0.3} />
      </instancedMesh>
      <instancedMesh key={`p${capacity}`} ref={beaconRef} args={[undefined, undefined, capacity]} frustumCulled={false}>
        <boxGeometry args={[0.12, 0.08, 0.36]} />
        <meshBasicMaterial toneMapped={false} />
      </instancedMesh>
      <instancedMesh key={`h${capacity}`} ref={lightRef} args={[undefined, undefined, capacity]} frustumCulled={false}>
        <boxGeometry args={[0.04, 0.08, 0.4]} />
        <meshBasicMaterial color="#FFF3C4" toneMapped={false} />
      </instancedMesh>
    </group>
  );
}

function currentPose(a: Anim, now: number): Pose {
  const t = ease(Math.min(1, (now - a.t0) / a.dur));
  // While hidden at either end, keep the visible end's position (no sliding to nowhere).
  const from = a.from.hidden && !a.to.hidden ? a.to : a.from;
  const to = a.to.hidden && !a.from.hidden ? { ...a.to, x: a.from.x, z: a.from.z, rot: a.from.rot } : a.to;
  return {
    x: from.x + (to.x - from.x) * t,
    z: from.z + (to.z - from.z) * t,
    rot: lerpAngle(from.rot, to.rot, t),
    hidden: t >= 1 ? a.to.hidden : false,
  };
}
