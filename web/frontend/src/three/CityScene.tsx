import { PerformanceMonitor } from "@react-three/drei";
import { Canvas, useFrame } from "@react-three/fiber";
import { Suspense, useEffect, useRef, useState } from "react";
import * as THREE from "three";
import type { PathResult, StateJson } from "../api/types";
import { useExp } from "../exp/store";
import { CameraRig } from "./CameraRig";
import { AddPreview, ClosedRoads, DijkstraLayer, FreshVehicles, HeatLayer, Pickers, QueueBadges, RoutesLayer, Selection } from "./Overlays";
import { Signals } from "./Signals";
import { StaticCity } from "./StaticCity";
import { Vehicles } from "./Vehicles";
import { PALETTES, bounds } from "./world";

/** Frames per second, sampled for the optional on-screen meter and for profiling. */
import { perf } from "./perf";
export { perf };
function FpsProbe() {
  const acc = { t: 0, n: 0 };
  useFrame((state, dt) => {
    perf.state = state;
    acc.t += dt;
    acc.n += 1;
    if (acc.t >= 0.5) {
      perf.fps = Math.round(acc.n / acc.t);
      acc.t = 0;
      acc.n = 0;
    }
  });
  return null;
}

export function CityScene({ sim, duration, pathResult }: { sim: StateJson; duration: number; pathResult: PathResult | null }) {
  const theme = useExp((s) => s.theme);
  const quality = useExp((s) => s.quality);
  const layer = useExp((s) => s.layer);
  const pal = PALETTES[theme];
  const [dpr, setDpr] = useState(quality === "high" ? 1.75 : 1.25);
  const b = bounds(sim.width, sim.height);
  const shadowSize = Math.max(b.w, b.h) * 0.75;

  return (
    <Canvas
      shadows
      dpr={[1, dpr]}
      camera={{ fov: 34, near: 0.5, far: 4000, position: [b.cx + 60, 80, b.cz + 90] }}
      gl={{ antialias: true, powerPreference: "high-performance" }}
      onPointerMissed={() => useExp.getState().setHover(null)}
      aria-label="3D city"
    >
      <PerformanceMonitor onDecline={() => setDpr(1)} onIncline={() => setDpr(quality === "high" ? 1.75 : 1.25)} />
      <FpsProbe />
      <color attach="background" args={[pal.bg]} />
      <fog attach="fog" args={[pal.bg, b.radius * 3.2, b.radius * 9]} />
      <hemisphereLight args={[pal.hemi[0], pal.hemi[1], pal.hemi[2]]} />
      <ambientLight intensity={pal.ambient} />
      <Sun cx={b.cx} cz={b.cz} radius={b.radius} color={pal.sun[0]} intensity={pal.sun[1]} size={shadowSize} high={quality === "high"} />
      <Suspense fallback={null}>
        <StaticCity width={sim.width} height={sim.height} theme={theme} />
        <Signals sim={sim} theme={theme} />
        <Vehicles sim={sim} theme={theme} duration={duration} />
        <ClosedRoads sim={sim} />
        <Pickers sim={sim} />
        <Selection sim={sim} />
        <FreshVehicles sim={sim} />
        <AddPreview />
        {layer === "city" && <QueueBadges sim={sim} />}
        {layer === "heat" && <HeatLayer sim={sim} />}
        {layer === "routes" && <RoutesLayer sim={sim} />}
        {layer === "dijkstra" && <DijkstraLayer result={pathResult} />}
      </Suspense>
      <CameraRig width={sim.width} height={sim.height} />
    </Canvas>
  );
}

function Sun({ cx, cz, radius, color, intensity, size, high }: { cx: number; cz: number; radius: number; color: string; intensity: number; size: number; high: boolean }) {
  const ref = useRef<THREE.DirectionalLight>(null);
  useEffect(() => {
    const light = ref.current;
    if (!light) return;
    light.target.position.set(cx, 0, cz);
    light.target.updateMatrixWorld();
    light.parent?.add(light.target);
  }, [cx, cz]);
  const map = high ? 2048 : 1024;
  return (
    <directionalLight
      ref={ref}
      position={[cx - radius * 0.9, radius * 1.6, cz - radius * 0.5]}
      intensity={intensity}
      color={color}
      castShadow
      shadow-mapSize={[map, map]}
      shadow-camera-left={-size}
      shadow-camera-right={size}
      shadow-camera-top={size}
      shadow-camera-bottom={-size}
      shadow-camera-near={1}
      shadow-camera-far={radius * 6}
      shadow-bias={-0.0004}
      shadow-normalBias={0.04}
    />
  );
}
