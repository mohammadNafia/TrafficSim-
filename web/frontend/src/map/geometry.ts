// Pure layout math for the city map. Screen coordinates: x grows East (right),
// y grows South (down) — the same axes as the engine, in every language.
import type { Pos, SideName, StreetJson, VehicleJson } from "../api/types";

export const CELL = 120; // distance between neighbouring crossroads
export const ROAD = 30; // road width (two lanes)
export const LANE = ROAD / 4; // lane centre offset from the road centre line
export const MARGIN = 92; // space around the grid (edge approaches + labels)
export const STUB = 52; // length of the approach drawn beyond the outer crossroads
export const CAR_L = 11;
export const CAR_W = 6.4;
export const SLOT = 12.5; // queue spacing
export const VISIBLE_SLOTS = 3;

export type Vec = { x: number; y: number };

export const SIDE_VEC: Record<SideName, Vec> = {
  North: { x: 0, y: -1 },
  East: { x: 1, y: 0 },
  South: { x: 0, y: 1 },
  West: { x: -1, y: 0 },
};

export const SIDES: SideName[] = ["North", "East", "South", "West"];

export function center(p: Pos): Vec {
  return { x: MARGIN + p[0] * CELL, y: MARGIN + p[1] * CELL };
}

export function extent(width: number, height: number) {
  return { w: MARGIN * 2 + (width - 1) * CELL, h: MARGIN * 2 + (height - 1) * CELL };
}

/** Right-hand side of a travel direction (vehicles drive on the right). */
export function rightOf(d: Vec): Vec {
  return { x: -d.y, y: d.x };
}

export function dirBetween(a: Pos, b: Pos): Vec {
  return { x: Math.sign(b[0] - a[0]), y: Math.sign(b[1] - a[1]) };
}

export const add = (a: Vec, b: Vec, k = 1): Vec => ({ x: a.x + b.x * k, y: a.y + b.y * k });

export function angleOf(d: Vec) {
  return (Math.atan2(d.y, d.x) * 180) / Math.PI;
}

/** Start and end points of the drivable part of a one-way street (between stop lines). */
export function laneSegment(from: Pos, to: Pos) {
  const d = dirBetween(from, to);
  const r = rightOf(d);
  const a = add(add(center(from), d, ROAD / 2 + 6), r, LANE);
  const b = add(add(center(to), d, -(ROAD / 2 + 6)), r, LANE);
  return { a, b, d };
}

/** Where a vehicle waiting in the queue of `side` at crossroad `at` stands. */
export function queueSlot(at: Pos, side: SideName, index: number) {
  const out = SIDE_VEC[side]; // from the crossroad towards the side
  const travel = { x: -out.x, y: -out.y }; // vehicles drive towards the crossroad
  const r = rightOf(travel);
  const slot = Math.min(index, VISIBLE_SLOTS - 1);
  const p = add(add(center(at), out, ROAD / 2 + 8 + slot * SLOT), r, LANE);
  return { p, d: travel };
}

/** Stop bar of a light: across the approach lane, coloured by the light's state. */
export function stopBar(at: Pos, side: SideName) {
  const out = SIDE_VEC[side];
  const travel = { x: -out.x, y: -out.y };
  const r = rightOf(travel);
  const a = add(add(center(at), out, ROAD / 2 + 2.5), r, 1.8);
  const b = add(a, r, ROAD / 2 - 3.6);
  return { a, b };
}

/** Signal head position for a light: on the kerb, just before the stop line. */
export function signalPos(at: Pos, side: SideName) {
  const out = SIDE_VEC[side];
  const travel = { x: -out.x, y: -out.y };
  const r = rightOf(travel);
  return add(add(center(at), out, ROAD / 2 + 4), r, ROAD / 2 + 5);
}

export interface Placed {
  x: number;
  y: number;
  angle: number;
  hidden?: boolean;
}

/**
 * Position of a vehicle derived ONLY from the engine state:
 *  - at a light: its queue slot (front of the queue nearest to the crossroad);
 *  - on a street: progress = (travelTime - minutesLeft) / travelTime along its lane;
 *    vehicles sharing the same progress are spaced back by their order on the street.
 */
export function placeVehicle(v: VehicleJson, streetIndex: Map<string, StreetJson>): Placed {
  const loc = v.location;
  if (loc.kind === "light") {
    const { p, d } = queueSlot(loc.at, loc.side, loc.index);
    return { x: p.x, y: p.y, angle: angleOf(d), hidden: loc.index >= VISIBLE_SLOTS };
  }
  if (loc.kind === "street") {
    const { a, b, d } = laneSegment(loc.from, loc.to);
    const t = loc.travelTime > 0 ? (loc.travelTime - loc.minutesLeft) / loc.travelTime : 1;
    const street = streetIndex.get(streetKey(loc.from, loc.to));
    // Vehicles ahead of this one with the same minutesLeft push it back a little.
    let behind = 0;
    if (street) {
      for (let i = 0; i < loc.index; i++) if (street.vehicles[i][1] === loc.minutesLeft) behind++;
    }
    const length = Math.hypot(b.x - a.x, b.y - a.y);
    const along = Math.max(0, Math.min(length, t * length - behind * SLOT));
    return { x: a.x + d.x * along, y: a.y + d.y * along, angle: angleOf(d) };
  }
  const c = center(loc.at);
  return { x: c.x, y: c.y, angle: 0, hidden: true };
}

export const streetKey = (a: Pos, b: Pos) => `${a[0]},${a[1]}>${b[0]},${b[1]}`;
export const roadKey = (a: Pos, b: Pos) => {
  const [p, q] = a[0] < b[0] || (a[0] === b[0] && a[1] < b[1]) ? [a, b] : [b, a];
  return `${p[0]},${p[1]}|${q[0]},${q[1]}`;
};

/** Points along the centre of the lanes for a list of crossroads (route drawing). */
export function routePoints(path: Pos[]): Vec[] {
  return path.map(center);
}

/** Interpolated colour for street load (0..1): cobalt-soft -> cobalt -> orange. */
export function loadColor(ratio: number) {
  const stops = [
    [0, [125, 141, 255]],
    [0.5, [36, 66, 255]],
    [1, [255, 106, 26]],
  ] as const;
  const r = Math.max(0, Math.min(1, ratio));
  for (let i = 1; i < stops.length; i++) {
    const [t1, c1] = stops[i];
    const [t0, c0] = stops[i - 1];
    if (r <= t1) {
      const k = (r - t0) / (t1 - t0);
      const c = c0.map((v, j) => Math.round(v + (c1[j] - v) * k));
      return `rgb(${c[0]} ${c[1]} ${c[2]})`;
    }
  }
  return "rgb(255 106 26)";
}
