// The city's fabric: plinth, blocks, markings, buildings and trees. Decoration only —
// none of it is read by the simulation. Everything is instanced (a few draw calls in total).
import { useFrame } from "@react-three/fiber";
import { memo, useLayoutEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import { useExp } from "../exp/store";
import { BLOCK, CELL, CURB, HALF, PALETTES, ROAD, SIDEWALK, bounds, generateCity, type Palette } from "./world";

const tmp = new THREE.Object3D();
const color = new THREE.Color();

function useInstances(
  ref: React.RefObject<THREE.InstancedMesh | null>,
  count: number,
  write: (i: number, o: THREE.Object3D) => string | void,
  deps: unknown[],
) {
  useLayoutEffect(() => {
    const mesh = ref.current;
    if (!mesh) return;
    for (let i = 0; i < count; i++) {
      tmp.position.set(0, 0, 0);
      tmp.rotation.set(0, 0, 0);
      tmp.scale.set(1, 1, 1);
      const c = write(i, tmp);
      tmp.updateMatrix();
      mesh.setMatrixAt(i, tmp.matrix);
      if (c) mesh.setColorAt(i, color.set(c));
    }
    mesh.instanceMatrix.needsUpdate = true;
    if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
    mesh.computeBoundingSphere();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
}

/** Night-time window texture (emissive). */
function windowTexture() {
  const c = document.createElement("canvas");
  c.width = 64;
  c.height = 128;
  const g = c.getContext("2d")!;
  g.fillStyle = "#000";
  g.fillRect(0, 0, 64, 128);
  for (let y = 0; y < 8; y++)
    for (let x = 0; x < 4; x++) {
      const on = Math.random() < 0.45;
      g.fillStyle = on ? `rgba(255,${190 + Math.floor(Math.random() * 40)},120,${0.55 + Math.random() * 0.45})` : "#000";
      g.fillRect(6 + x * 14, 6 + y * 15, 8, 8);
    }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export const StaticCity = memo(function StaticCity({ width, height, theme }: { width: number; height: number; theme: "day" | "night" }) {
  const pal = PALETTES[theme];
  const city = useMemo(() => generateCity(width, height), [width, height]);
  const b = bounds(width, height);
  return (
    <group>
      <Ground width={width} height={height} pal={pal} />
      <Markings width={width} height={height} pal={pal} />
      <Blocks blocks={city.blocks} pal={pal} />
      <Skyline city={city} pal={pal} theme={theme} />
      {/* soft floor beneath the model */}
      <mesh rotation-x={-Math.PI / 2} position={[b.cx, -1.21, b.cz]} receiveShadow>
        <planeGeometry args={[b.w * 6, b.h * 6]} />
        <meshStandardMaterial color={pal.floor} roughness={1} />
      </mesh>
    </group>
  );
});

function Ground({ width, height, pal }: { width: number; height: number; pal: Palette }) {
  const b = bounds(width, height);
  return (
    <group>
      {/* the model's base: its top surface is the asphalt; blocks sit on it */}
      <mesh position={[b.cx, -0.6, b.cz]} receiveShadow>
        <boxGeometry args={[b.w, 1.2, b.h]} />
        <meshStandardMaterial color={pal.road} roughness={0.95} />
      </mesh>
      <mesh position={[b.cx, -1.0, b.cz]}>
        <boxGeometry args={[b.w + 0.5, 0.42, b.h + 0.5]} />
        <meshStandardMaterial color={pal.plinthSide} roughness={1} />
      </mesh>
    </group>
  );
}

function Markings({ width, height, pal }: { width: number; height: number; pal: Palette }) {
  const dashes = useMemo(() => {
    const out: { x: number; z: number; along: "x" | "z" }[] = [];
    const extentX = [-CELL, (width - 1) * CELL + CELL];
    const extentZ = [-CELL, (height - 1) * CELL + CELL];
    const nearCross = (v: number) => {
      const k = Math.round(v / CELL);
      return Math.abs(v - k * CELL) < HALF + 1.4;
    };
    for (let j = 0; j < height; j++)
      for (let x = extentX[0] + 0.8; x < extentX[1]; x += 1.7) if (!nearCross(x)) out.push({ x, z: j * CELL, along: "x" });
    for (let i = 0; i < width; i++)
      for (let z = extentZ[0] + 0.8; z < extentZ[1]; z += 1.7) if (!nearCross(z)) out.push({ x: i * CELL, z, along: "z" });
    return out;
  }, [width, height]);
  const zebra = useMemo(() => {
    const out: { x: number; z: number; along: "x" | "z" }[] = [];
    for (let i = 0; i < width; i++)
      for (let j = 0; j < height; j++)
        for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]] as const)
          for (let k = 0; k < 5; k++) {
            const off = -HALF + 0.3 + k * ((ROAD - 0.6) / 4);
            const dist = HALF + 0.5;
            out.push(
              dx !== 0
                ? { x: i * CELL + dx * dist, z: j * CELL + off, along: "x" }
                : { x: i * CELL + off, z: j * CELL + dz * dist, along: "z" },
            );
          }
    return out;
  }, [width, height]);
  const dashRef = useRef<THREE.InstancedMesh>(null);
  const zebraRef = useRef<THREE.InstancedMesh>(null);
  useInstances(dashRef, dashes.length, (i, o) => {
    const d = dashes[i];
    o.position.set(d.x, 0.012, d.z);
    o.scale.set(d.along === "x" ? 0.8 : 0.1, 1, d.along === "x" ? 0.1 : 0.8);
  }, [dashes]);
  useInstances(zebraRef, zebra.length, (i, o) => {
    const d = zebra[i];
    o.position.set(d.x, 0.012, d.z);
    o.scale.set(d.along === "x" ? 0.62 : 0.2, 1, d.along === "x" ? 0.2 : 0.62);
  }, [zebra]);
  return (
    <group>
      <instancedMesh key={`d${dashes.length}`} ref={dashRef} args={[undefined, undefined, dashes.length]} receiveShadow>
        <boxGeometry args={[1, 0.02, 1]} />
        <meshStandardMaterial color={pal.marking} roughness={0.8} />
      </instancedMesh>
      <instancedMesh key={`z${zebra.length}`} ref={zebraRef} args={[undefined, undefined, zebra.length]} receiveShadow>
        <boxGeometry args={[1, 0.02, 1]} />
        <meshStandardMaterial color={pal.marking} roughness={0.8} transparent opacity={0.85} />
      </instancedMesh>
    </group>
  );
}

function Blocks({ blocks, pal }: { blocks: ReturnType<typeof generateCity>["blocks"]; pal: Palette }) {
  const ref = useRef<THREE.InstancedMesh>(null);
  const lawnRef = useRef<THREE.InstancedMesh>(null);
  const parks = blocks.filter((b) => b.park);
  useInstances(ref, blocks.length, (i, o) => {
    const b = blocks[i];
    o.position.set(b.x, CURB / 2, b.z);
    o.scale.set(BLOCK, CURB, BLOCK);
  }, [blocks]);
  useInstances(lawnRef, parks.length, (i, o) => {
    const b = parks[i];
    o.position.set(b.x, CURB + 0.01, b.z);
    o.scale.set(BLOCK - SIDEWALK * 2, 0.04, BLOCK - SIDEWALK * 2);
  }, [blocks]);
  return (
    <group>
      <instancedMesh key={`b${blocks.length}`} ref={ref} args={[undefined, undefined, blocks.length]} receiveShadow castShadow>
        <boxGeometry args={[1, 1, 1]} />
        <meshStandardMaterial color={pal.sidewalk} roughness={0.9} />
      </instancedMesh>
      <instancedMesh key={`l${parks.length}`} ref={lawnRef} args={[undefined, undefined, Math.max(1, parks.length)]} receiveShadow>
        <boxGeometry args={[1, 1, 1]} />
        <meshStandardMaterial color={pal.lawn} roughness={1} />
      </instancedMesh>
    </group>
  );
}

/** Buildings, rooftops and trees. They flatten into footprints in the analytical layers. */
function Skyline({ city, pal, theme }: { city: ReturnType<typeof generateCity>; pal: Palette; theme: "day" | "night" }) {
  const group = useRef<THREE.Group>(null);
  const layer = useExp((s) => s.layer);
  const target = layer === "city" ? 1 : layer === "heat" ? 0.28 : 0.06;
  useFrame((_, dt) => {
    const g = group.current;
    if (!g) return;
    g.scale.y += (target - g.scale.y) * Math.min(1, dt * 5);
    g.visible = g.scale.y > 0.02 || target > 0.02;
  });
  const bRef = useRef<THREE.InstancedMesh>(null);
  const rRef = useRef<THREE.InstancedMesh>(null);
  const crownRef = useRef<THREE.InstancedMesh>(null);
  const trunkRef = useRef<THREE.InstancedMesh>(null);
  const { buildings, roofs, trees } = city;
  useInstances(bRef, buildings.length, (i, o) => {
    const b = buildings[i];
    o.position.set(b.x, CURB + b.h / 2, b.z);
    o.scale.set(b.w, b.h, b.d);
    return pal.building[b.tone];
  }, [buildings, pal]);
  useInstances(rRef, roofs.length, (i, o) => {
    const r = roofs[i];
    const h = r.tone < 0 ? 0.32 : 0.09;
    o.position.set(r.x, CURB + r.h + h / 2, r.z);
    o.scale.set(r.w, h, r.d);
    return r.tone < 0 ? pal.building[1] : pal.roof;
  }, [roofs, pal]);
  useInstances(crownRef, trees.length, (i, o) => {
    const t = trees[i];
    o.position.set(t.x, CURB + 0.55 + 0.45 * t.s, t.z);
    o.scale.setScalar(t.s);
    return pal.tree[t.tone];
  }, [trees, pal]);
  useInstances(trunkRef, trees.length, (i, o) => {
    const t = trees[i];
    o.position.set(t.x, CURB + 0.3 * t.s, t.z);
    o.scale.set(t.s, t.s, t.s);
  }, [trees]);
  const windows = useMemo(() => (theme === "night" ? windowTexture() : null), [theme]);
  return (
    <group ref={group}>
      <instancedMesh key={`bb${buildings.length}`} ref={bRef} args={[undefined, undefined, buildings.length]} castShadow receiveShadow>
        <boxGeometry args={[1, 1, 1]} />
        <meshStandardMaterial
          roughness={0.85}
          emissive={theme === "night" ? "#ffffff" : "#000000"}
          emissiveMap={windows}
          emissiveIntensity={theme === "night" ? 0.9 : 0}
        />
      </instancedMesh>
      <instancedMesh key={`rr${roofs.length}`} ref={rRef} args={[undefined, undefined, roofs.length]} castShadow receiveShadow>
        <boxGeometry args={[1, 1, 1]} />
        <meshStandardMaterial roughness={0.9} />
      </instancedMesh>
      <instancedMesh key={`tc${trees.length}`} ref={crownRef} args={[undefined, undefined, Math.max(1, trees.length)]} castShadow>
        <icosahedronGeometry args={[0.42, 1]} />
        <meshStandardMaterial roughness={1} flatShading />
      </instancedMesh>
      <instancedMesh key={`tt${trees.length}`} ref={trunkRef} args={[undefined, undefined, Math.max(1, trees.length)]}>
        <cylinderGeometry args={[0.05, 0.07, 0.6, 6]} />
        <meshStandardMaterial color={pal.trunk} roughness={1} />
      </instancedMesh>
    </group>
  );
}
