// Traffic lights: a pole with a three-lamp head per light (position of the lit lamp encodes the
// state, not only its colour) and a stop line on the road in the light's colour.
import { useFrame } from "@react-three/fiber";
import { useLayoutEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import type { LightStateName, StateJson } from "../api/types";
import { PALETTES, SIDES, SIGNAL, HALF, signalPole, stopLine, yaw } from "./world";

const tmp = new THREE.Object3D();
const c1 = new THREE.Color();
const c2 = new THREE.Color();
const LAMPS: LightStateName[] = ["Red", "Yellow", "Green"];

export function Signals({ sim, theme }: { sim: StateJson; theme: "day" | "night" }) {
  const pal = PALETTES[theme];
  const lights = useMemo(() => {
    const out: { x: number; y: number; side: (typeof SIDES)[number] }[] = [];
    for (const c of sim.crossroads) for (const side of SIDES) out.push({ x: c.x, y: c.y, side });
    return out;
  }, [sim.width, sim.height]); // eslint-disable-line react-hooks/exhaustive-deps

  const poleRef = useRef<THREE.InstancedMesh>(null);
  const headRef = useRef<THREE.InstancedMesh>(null);
  const lampRef = useRef<THREE.InstancedMesh>(null);
  const barRef = useRef<THREE.InstancedMesh>(null);
  const n = lights.length;

  useLayoutEffect(() => {
    lights.forEach((l, i) => {
      const { p, d } = signalPole([l.x, l.y], l.side);
      const rot = yaw(d);
      tmp.rotation.set(0, rot, 0);
      tmp.scale.set(1, 1, 1);
      tmp.position.set(p.x, 0.75, p.z);
      tmp.updateMatrix();
      poleRef.current!.setMatrixAt(i, tmp.matrix);
      tmp.position.set(p.x, 1.42, p.z);
      tmp.updateMatrix();
      headRef.current!.setMatrixAt(i, tmp.matrix);
      // lamps face the oncoming traffic (towards -d)
      LAMPS.forEach((_, k) => {
        tmp.position.set(p.x - d.x * 0.1, 1.62 - k * 0.2, p.z - d.z * 0.1);
        tmp.updateMatrix();
        lampRef.current!.setMatrixAt(i * 3 + k, tmp.matrix);
      });
      const s = stopLine([l.x, l.y], l.side);
      tmp.position.set(s.p.x, 0.02, s.p.z);
      tmp.rotation.set(0, rot, 0);
      tmp.scale.set(0.22, 1, HALF - 0.15);
      tmp.updateMatrix();
      barRef.current!.setMatrixAt(i, tmp.matrix);
    });
    for (const r of [poleRef, headRef, lampRef, barRef]) {
      r.current!.instanceMatrix.needsUpdate = true;
      r.current!.computeBoundingSphere();
    }
  }, [lights]);

  // Target colours from the engine state; eased towards them every frame.
  const targets = useMemo(() => {
    const lamp = new Float32Array(n * 9);
    const bar = new Float32Array(n * 3);
    const dim = new THREE.Color(pal.dim);
    const at = new Map(sim.crossroads.map((c) => [`${c.x},${c.y}`, c]));
    lights.forEach((l, i) => {
      const state = at.get(`${l.x},${l.y}`)?.lights[l.side].state ?? "Red";
      LAMPS.forEach((name, k) => {
        (name === state ? c1.set(SIGNAL[name]) : c1.copy(dim)).toArray(lamp, (i * 3 + k) * 3);
      });
      c1.set(SIGNAL[state]).toArray(bar, i * 3);
    });
    return { lamp, bar };
  }, [sim, lights, n, pal.dim]);

  const current = useRef<{ lamp: Float32Array; bar: Float32Array } | null>(null);
  useFrame((_, dt) => {
    if (!lampRef.current || !barRef.current) return;
    if (!current.current || current.current.lamp.length !== targets.lamp.length) {
      current.current = { lamp: targets.lamp.slice(), bar: targets.bar.slice() };
    }
    const k = Math.min(1, dt * 9);
    let moving = false;
    const step = (cur: Float32Array, tgt: Float32Array, mesh: THREE.InstancedMesh) => {
      for (let i = 0; i < cur.length; i++) {
        const delta = tgt[i] - cur[i];
        if (Math.abs(delta) > 0.002) moving = true;
        cur[i] += delta * k;
      }
      for (let i = 0; i < cur.length / 3; i++) mesh.setColorAt(i, c2.fromArray(cur, i * 3));
      if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
    };
    if (moving || !lampRef.current.instanceColor) {
      step(current.current.lamp, targets.lamp, lampRef.current);
      step(current.current.bar, targets.bar, barRef.current);
    } else {
      // check once whether targets changed
      for (let i = 0; i < targets.lamp.length; i++)
        if (Math.abs(targets.lamp[i] - current.current.lamp[i]) > 0.002) {
          moving = true;
          break;
        }
      if (moving) {
        step(current.current.lamp, targets.lamp, lampRef.current);
        step(current.current.bar, targets.bar, barRef.current);
      }
    }
  });

  return (
    <group>
      <instancedMesh key={`p${n}`} ref={poleRef} args={[undefined, undefined, n]} castShadow>
        <cylinderGeometry args={[0.045, 0.06, 1.5, 6]} />
        <meshStandardMaterial color={pal.pole} roughness={0.6} />
      </instancedMesh>
      <instancedMesh key={`h${n}`} ref={headRef} args={[undefined, undefined, n]} castShadow>
        <boxGeometry args={[0.16, 0.66, 0.24]} />
        <meshStandardMaterial color="#1A1F2E" roughness={0.5} />
      </instancedMesh>
      <instancedMesh key={`l${n}`} ref={lampRef} args={[undefined, undefined, n * 3]}>
        <sphereGeometry args={[0.075, 10, 8]} />
        <meshBasicMaterial toneMapped={false} />
      </instancedMesh>
      <instancedMesh key={`b${n}`} ref={barRef} args={[undefined, undefined, n]}>
        <boxGeometry args={[1, 0.03, 1]} />
        <meshBasicMaterial toneMapped={false} />
      </instancedMesh>
    </group>
  );
}
