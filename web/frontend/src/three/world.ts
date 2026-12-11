// World layout of the 3D city. Units: 10 between neighbouring crossroads.
// Axes follow the engine in every language: +x = East, +z = South, (0,0) at the north-west.
import type { Pos, SideName, StreetJson, VehicleJson } from "../api/types";

export const CELL = 10;
export const ROAD = 2.6; // full road width (two lanes)
export const LANE = ROAD / 4; // lane centre offset from the road centre line
export const HALF = ROAD / 2;
export const STOP = HALF + 0.95; // distance of the stop line from the crossroad centre
export const SLOT0 = STOP + 0.55; // first queue slot
export const SLOT = 1.12; // queue spacing
export const QUEUE_SLOTS = 6; // visible queue length per light in 3D
export const BLOCK = CELL - ROAD; // a block between roads (sidewalk included)
export const SIDEWALK = 0.7;
export const CURB = 0.16; // block plate height
export const CAR_Y = 0.02;

export type V2 = { x: number; z: number };

export const SIDE: Record<SideName, V2> = {
  North: { x: 0, z: -1 },
  East: { x: 1, z: 0 },
  South: { x: 0, z: 1 },
  West: { x: -1, z: 0 },
};
export const SIDES: SideName[] = ["North", "East", "South", "West"];

export const cross = (p: Pos): V2 => ({ x: p[0] * CELL, z: p[1] * CELL });
export const rightOf = (d: V2): V2 => ({ x: -d.z, z: d.x });
export const addv = (a: V2, b: V2, k = 1): V2 => ({ x: a.x + b.x * k, z: a.z + b.z * k });
export const dirOf = (a: Pos, b: Pos): V2 => ({ x: Math.sign(b[0] - a[0]), z: Math.sign(b[1] - a[1]) });
/** Rotation about +y that turns a mesh facing +x towards direction d. */
export const yaw = (d: V2) => Math.atan2(-d.z, d.x);

export function bounds(width: number, height: number) {
  const cx = ((width - 1) * CELL) / 2;
  const cz = ((height - 1) * CELL) / 2;
  const radius = (Math.max(width, height) * CELL) / 2 + CELL * 0.6;
  return { cx, cz, radius, w: (width + 1) * CELL, h: (height + 1) * CELL };
}

/** Drivable part of a one-way street: from leaving `from` to the first queue slot of `to`. */
export function laneSegment(from: Pos, to: Pos) {
  const d = dirOf(from, to);
  const r = rightOf(d);
  const a = addv(addv(cross(from), d, STOP + 0.3), r, LANE);
  const b = addv(addv(cross(to), d, -SLOT0), r, LANE);
  return { a, b, d };
}

/** Where the index-th vehicle of the queue at light `side` of crossroad `at` stands. */
export function queueSlot(at: Pos, side: SideName, index: number) {
  const out = SIDE[side];
  const travel = { x: -out.x, z: -out.z };
  const r = rightOf(travel);
  const slot = Math.min(index, QUEUE_SLOTS - 1);
  return { p: addv(addv(cross(at), out, SLOT0 + slot * SLOT), r, LANE), d: travel };
}

/** Centre of the stop line of a light and the direction traffic drives towards it. */
export function stopLine(at: Pos, side: SideName) {
  const out = SIDE[side];
  const travel = { x: -out.x, z: -out.z };
  const r = rightOf(travel);
  return { p: addv(addv(cross(at), out, STOP), r, LANE), d: travel };
}

/** Signal pole on the kerb at the right of the approach lane. */
export function signalPole(at: Pos, side: SideName) {
  const out = SIDE[side];
  const travel = { x: -out.x, z: -out.z };
  const r = rightOf(travel);
  return { p: addv(addv(cross(at), out, STOP + 0.15), r, HALF + 0.35), d: travel };
}

export interface Pose {
  x: number;
  z: number;
  rot: number;
  hidden: boolean;
}

export const streetKey = (a: Pos, b: Pos) => `${a[0]},${a[1]}>${b[0]},${b[1]}`;
export const roadKey = (a: Pos, b: Pos) => {
  const [p, q] = a[0] < b[0] || (a[0] === b[0] && a[1] < b[1]) ? [a, b] : [b, a];
  return `${p[0]},${p[1]}|${q[0]},${q[1]}`;
};

/**
 * Pose of a vehicle derived ONLY from the engine state:
 *  at a light  -> its queue slot (index from the engine's queue order);
 *  on a street -> progress (travelTime - minutesLeft) / travelTime along its lane;
 *  arrived     -> hidden.
 */
export function placeVehicle(v: VehicleJson, streets: Map<string, StreetJson>): Pose {
  const loc = v.location;
  if (loc.kind === "light") {
    const { p, d } = queueSlot(loc.at, loc.side, loc.index);
    return { x: p.x, z: p.z, rot: yaw(d), hidden: loc.index >= QUEUE_SLOTS };
  }
  if (loc.kind === "street") {
    const { a, b, d } = laneSegment(loc.from, loc.to);
    const t = loc.travelTime > 0 ? (loc.travelTime - loc.minutesLeft) / loc.travelTime : 1;
    const street = streets.get(streetKey(loc.from, loc.to));
    let behind = 0;
    if (street) for (let i = 0; i < loc.index; i++) if (street.vehicles[i]?.[1] === loc.minutesLeft) behind++;
    const length = Math.hypot(b.x - a.x, b.z - a.z);
    const along = Math.max(0, Math.min(length, t * length - behind * SLOT));
    return { x: a.x + d.x * along, z: a.z + d.z * along, rot: yaw(d), hidden: false };
  }
  const c = cross(loc.at);
  return { x: c.x, z: c.z, rot: 0, hidden: true };
}

/** Points along the lanes for a route through crossroads (for drawing routes). */
export function routeLine(path: Pos[], y = 0.06): [number, number, number][] {
  if (path.length < 2) return path.map((p) => [cross(p).x, y, cross(p).z]);
  const pts: [number, number, number][] = [];
  for (let i = 0; i < path.length - 1; i++) {
    const d = dirOf(path[i], path[i + 1]);
    const r = rightOf(d);
    const a = addv(cross(path[i]), r, LANE * 0.9);
    const b = addv(cross(path[i + 1]), r, LANE * 0.9);
    if (i === 0) pts.push([a.x, y, a.z]);
    else {
      // corner: blend the previous lane offset with this one
      const prev = pts[pts.length - 1];
      pts[pts.length - 1] = [(prev[0] + a.x) / 2, y, (prev[2] + a.z) / 2];
    }
    pts.push([b.x, y, b.z]);
  }
  return pts;
}

// ----- palette (art direction: a white architectural model; colour = information) --------------
export interface Palette {
  bg: string;
  floor: string;
  plinth: string;
  plinthSide: string;
  road: string;
  marking: string;
  sidewalk: string;
  lawn: string;
  building: string[];
  roof: string;
  tree: string[];
  trunk: string;
  car: string;
  carCabin: string;
  priority: string;
  noRoute: string;
  pole: string;
  dim: string;
  hemi: [string, string, number];
  sun: [string, number];
  ambient: number;
  window: string;
}

export const PALETTES: Record<"day" | "night", Palette> = {
  day: {
    bg: "#E7EAF0",
    floor: "#E7EAF0",
    plinth: "#D9DEE6",
    plinthSide: "#C9CFD9",
    road: "#D3D8E1",
    marking: "#FFFFFF",
    sidewalk: "#F4F5F8",
    lawn: "#DDEBD9",
    building: ["#FFFFFF", "#F6F7FA", "#EEF1F6", "#FBFBFD"],
    roof: "#E2E6ED",
    tree: ["#9CCB9C", "#86BC8F", "#B2D6A5"],
    trunk: "#C5B49C",
    car: "#2442FF",
    carCabin: "#DCE2FF",
    priority: "#FF6A1A",
    noRoute: "#8A93A6",
    pole: "#5A6275",
    dim: "#C2C8D3",
    hemi: ["#FFFFFF", "#C8D0DD", 1.15],
    sun: ["#FFFFFF", 2.1],
    ambient: 0.35,
    window: "#000000",
  },
  night: {
    bg: "#090E1B",
    floor: "#090E1B",
    plinth: "#1C2438",
    plinthSide: "#0F1524",
    road: "#2A3348",
    marking: "#5E6A86",
    sidewalk: "#323C55",
    lawn: "#1D2B2C",
    building: ["#2A3349", "#252E43", "#2F3850", "#283147"],
    roof: "#353F59",
    tree: ["#2F4D45", "#284439", "#36574A"],
    trunk: "#3B3A3E",
    car: "#7A90FF",
    carCabin: "#C7D0FF",
    priority: "#FF7A2E",
    noRoute: "#6B7488",
    pole: "#8C96AD",
    dim: "#323B52",
    hemi: ["#8EA2D6", "#141A2B", 0.8],
    sun: ["#B9C7FF", 0.8],
    ambient: 0.32,
    window: "#FFC979",
  },
};

export const SIGNAL = { Green: "#12A150", Yellow: "#F0A500", Red: "#E5484D" } as const;

// ----- procedural blocks (decoration only: never used by the simulation) -----------------------
export function rng(seed: number) {
  let a = seed >>> 0;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export interface Box {
  x: number;
  z: number;
  w: number;
  d: number;
  h: number;
  tone: number;
}
export interface Tree {
  x: number;
  z: number;
  s: number;
  tone: number;
}
export interface Block {
  x: number;
  z: number;
  outer: boolean;
  park: boolean;
}

/** Blocks between the roads, including one ring around the grid so the city never ends abruptly. */
export function generateCity(width: number, height: number) {
  const blocks: Block[] = [];
  const buildings: Box[] = [];
  const roofs: Box[] = [];
  const trees: Tree[] = [];
  const { cx, cz } = bounds(width, height);
  const maxD = Math.hypot(cx + CELL, cz + CELL);
  for (let bx = -1; bx < width; bx++) {
    for (let bz = -1; bz < height; bz++) {
      const x = (bx + 0.5) * CELL;
      const z = (bz + 0.5) * CELL;
      const outer = bx < 0 || bz < 0 || bx >= width - 1 || bz >= height - 1;
      const r = rng((bx + 101) * 73856093 ^ (bz + 211) * 19349663);
      const f = 1 - Math.min(1, Math.hypot(x - cx, z - cz) / maxD);
      const park = r() < (outer ? 0.22 : 0.13);
      blocks.push({ x, z, outer, park });
      const lot = BLOCK / 2 - SIDEWALK; // half size of the buildable lot
      const scale = outer ? 0.55 : 1;
      const tall = () => (1.1 + r() * 1.8 + f * f * (outer ? 2.5 : 8.5)) * scale;
      const put = (ox: number, oz: number, w: number, d: number, h: number) => {
        const tone = Math.floor(r() * 4);
        buildings.push({ x: x + ox, z: z + oz, w, d, h, tone });
        roofs.push({ x: x + ox, z: z + oz, w: w * 0.84, d: d * 0.84, h, tone });
        if (h > 2.5 && r() < 0.55) {
          const u = 0.5 + r() * 0.6;
          roofs.push({ x: x + ox + (r() - 0.5) * w * 0.3, z: z + oz + (r() - 0.5) * d * 0.3, w: u, d: u * 0.8, h: h + 0.12, tone: -1 });
        }
      };
      if (park) {
        const n = 6 + Math.floor(r() * 6);
        for (let i = 0; i < n; i++)
          trees.push({ x: x + (r() - 0.5) * lot * 1.7, z: z + (r() - 0.5) * lot * 1.7, s: 0.8 + r() * 0.6, tone: Math.floor(r() * 3) });
      } else {
        const kind = r();
        const g = 0.35; // gap between buildings
        if (kind < 0.28) {
          const s = lot * (1.2 + r() * 0.5);
          put(0, 0, s, s, tall() * 1.15);
        } else if (kind < 0.62) {
          const s = lot - g / 2;
          for (const [ox, oz] of [[-1, -1], [1, -1], [-1, 1], [1, 1]] as const)
            put((ox * s) / 2 + (ox * g) / 4, (oz * s) / 2 + (oz * g) / 4, s * 0.92, s * 0.92, tall() * (0.55 + r() * 0.5));
        } else if (kind < 0.82) {
          const s = lot - g / 2;
          const horizontal = r() < 0.5;
          for (const o of [-1, 1])
            horizontal
              ? put(0, (o * s) / 2, lot * 1.9, s * 0.9, tall() * 0.7)
              : put((o * s) / 2, 0, s * 0.9, lot * 1.9, tall() * 0.7);
        } else {
          const s = lot - g / 2;
          put(-s / 2, 0, s * 0.92, lot * 1.9, tall() * 0.9);
          put(s / 2, -s / 2, s * 0.92, s * 0.92, tall() * 0.6);
          trees.push({ x: x + s / 2, z: z + s / 2, s: 1.1, tone: 1 });
        }
      }
      // street trees along the sidewalk, away from the corners
      const edge = BLOCK / 2 - SIDEWALK / 2;
      for (const side of [0, 1, 2, 3]) {
        for (let k = -1; k <= 1; k++) {
          if (r() < (outer ? 0.4 : 0.55)) continue;
          const along = k * 2.2;
          const px = side < 2 ? along : side === 2 ? -edge : edge;
          const pz = side < 2 ? (side === 0 ? -edge : edge) : along;
          trees.push({ x: x + px, z: z + pz, s: 0.62 + r() * 0.2, tone: Math.floor(r() * 3) });
        }
      }
    }
  }
  return { blocks, buildings, roofs, trees };
}
