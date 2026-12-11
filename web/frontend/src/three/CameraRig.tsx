// Camera: presets (perspective / isometric / top-down), cinematic intro, focus, follow, route framing.
import { CameraControls } from "@react-three/drei";
import { useFrame, useThree } from "@react-three/fiber";
import { useEffect, useRef } from "react";
import * as THREE from "three";
import { useReducedMotion } from "motion/react";
import { useExp, type CamView } from "../exp/store";
import { poses } from "./Vehicles";
import { CELL, bounds } from "./world";

const DEG = Math.PI / 180;
const VIEWS: Record<CamView, { az: number; polar: number; fov: number; k: number }> = {
  perspective: { az: 28 * DEG, polar: 54 * DEG, fov: 34, k: 1.0 },
  iso: { az: 45 * DEG, polar: 54.7 * DEG, fov: 11, k: 0.95 },
  top: { az: 0, polar: 0.001, fov: 30, k: 0.92 },
};

export function CameraRig({ width, height }: { width: number; height: number }) {
  const ref = useRef<CameraControls>(null);
  const camera = useThree((s) => s.camera) as THREE.PerspectiveCamera;
  const size = useThree((s) => s.size);
  const cmd = useExp((s) => s.camCmd);
  const follow = useExp((s) => s.follow);
  const intro = useExp((s) => s.intro);
  const presenting = useExp((s) => s.presentation.active);
  const reduced = useReducedMotion();
  const targetFov = useRef(VIEWS.perspective.fov);
  const userActive = useRef(false);
  const b = bounds(width, height);

  const distanceFor = (radius: number, fov: number) => {
    const aspect = Math.max(0.5, size.width / Math.max(1, size.height));
    const vfov = fov * DEG;
    const fit = radius / Math.sin(Math.min(vfov, 2 * Math.atan(Math.tan(vfov / 2) * aspect)) / 2);
    return fit * 0.95;
  };

  const applyView = (view: CamView, animate = true, center = { x: b.cx, z: b.cz }, radius = b.radius) => {
    const c = ref.current;
    if (!c) return;
    const v = VIEWS[view];
    targetFov.current = v.fov;
    const dist = distanceFor(radius * v.k, v.fov);
    const pos = new THREE.Vector3().setFromSphericalCoords(dist, v.polar, v.az).add(new THREE.Vector3(center.x, 0, center.z));
    void c.setLookAt(pos.x, pos.y, pos.z, center.x, 0, center.z, animate && !reduced);
  };

  const lookFromCurrent = (x: number, z: number, distance: number) => {
    const c = ref.current;
    if (!c) return;
    const target = new THREE.Vector3();
    c.getTarget(target);
    const dir = camera.position.clone().sub(target).normalize();
    if (dir.y < 0.35) dir.y = 0.6; // never skim the ground
    dir.normalize();
    const pos = new THREE.Vector3(x, 0, z).addScaledVector(dir, distance);
    void c.setLookAt(pos.x, pos.y, pos.z, x, 0, z, !reduced);
  };

  // Initial framing and re-framing when the grid size changes.
  useEffect(() => {
    const c = ref.current;
    if (!c) return;
    if (intro && !reduced) {
      // start low and wide, then glide in (see the cinematic command)
      targetFov.current = 40;
      const far = new THREE.Vector3().setFromSphericalCoords(b.radius * 3.4, 74 * DEG, -40 * DEG).add(new THREE.Vector3(b.cx, 0, b.cz));
      void c.setLookAt(far.x, far.y, far.z, b.cx, 0, b.cz, false);
      setTimeout(() => applyCinematic(), 60);
    } else applyView(useExp.getState().camView, false);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [width, height]);

  const applyCinematic = () => {
    const c = ref.current;
    if (!c) return;
    c.smoothTime = 1.25;
    const v = VIEWS.perspective;
    targetFov.current = v.fov;
    const dist = distanceFor(b.radius * 0.92, v.fov);
    const pos = new THREE.Vector3().setFromSphericalCoords(dist, 50 * DEG, 18 * DEG).add(new THREE.Vector3(b.cx, 0, b.cz));
    void c.setLookAt(pos.x, pos.y, pos.z, b.cx, 0, b.cz, !reduced).then(() => {
      if (ref.current) ref.current.smoothTime = 0.32;
    });
  };

  useEffect(() => {
    if (!cmd) return;
    const c = ref.current;
    if (!c) return;
    switch (cmd.kind) {
      case "view":
        applyView(cmd.view);
        break;
      case "fit":
        applyView(useExp.getState().camView);
        break;
      case "cinematic":
        applyCinematic();
        break;
      case "focus":
        lookFromCurrent(cmd.pos[0], cmd.pos[2], cmd.distance ?? 18);
        break;
      case "zoom":
        void c.dolly(c.distance * (1 - 1 / cmd.factor), !reduced);
        break;
      case "fitPoints": {
        if (!cmd.points.length) break;
        const xs = cmd.points.map((p) => p[0] * CELL);
        const zs = cmd.points.map((p) => p[1] * CELL);
        const cx = (Math.min(...xs) + Math.max(...xs)) / 2;
        const cz = (Math.min(...zs) + Math.max(...zs)) / 2;
        const r = Math.max(Math.max(...xs) - Math.min(...xs), Math.max(...zs) - Math.min(...zs)) / 2 + CELL * 0.8;
        const v = VIEWS[useExp.getState().camView];
        targetFov.current = v.fov;
        lookFromCurrent(cx, cz, distanceFor(r * 1.3, v.fov));
        break;
      }
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [cmd]);

  useFrame((_, dt) => {
    const c = ref.current;
    if (!c) return;
    // smooth field-of-view changes between presets
    if (Math.abs(camera.fov - targetFov.current) > 0.01) {
      camera.fov += (targetFov.current - camera.fov) * (reduced ? 1 : Math.min(1, dt * 4));
      camera.updateProjectionMatrix();
    }
    if (follow) {
      const p = poses.get(follow);
      if (p) void c.moveTo(p.x, 0, p.z, !reduced);
    }
    // a slow orbit while the intro or a presentation overview plays (stops when the user drags)
    if ((intro || (presenting && !follow && useExp.getState().camView !== "top")) && !userActive.current && !reduced) c.azimuthAngle += dt * (intro ? 0.05 : 0.025);
  });

  return (
    <CameraControls
      ref={ref}
      makeDefault
      smoothTime={0.32}
      draggingSmoothTime={0.12}
      minDistance={5}
      maxDistance={b.radius * 8}
      maxPolarAngle={84 * DEG}
      dollyToCursor
      onControlStart={() => {
        userActive.current = true;
        if (useExp.getState().follow) useExp.getState().setFollow(null);
      }}
      onControlEnd={() => {
        setTimeout(() => (userActive.current = false), 4000);
      }}
    />
  );
}
