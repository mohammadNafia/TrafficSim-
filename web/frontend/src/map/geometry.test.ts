import { describe, expect, it } from "vitest";
import type { VehicleJson } from "../api/types";
import { CELL, MARGIN, center, extent, laneSegment, placeVehicle, queueSlot, rightOf, roadKey, VISIBLE_SLOTS } from "./geometry";
import { STRINGS } from "../i18n/strings";

const vehicle = (location: VehicleJson["location"]) => ({ name: "Car1", location }) as unknown as VehicleJson;

describe("map geometry", () => {
  it("keeps (0,0) at the top-left with x East and y South", () => {
    expect(center([0, 0])).toEqual({ x: MARGIN, y: MARGIN });
    expect(center([2, 1])).toEqual({ x: MARGIN + 2 * CELL, y: MARGIN + CELL });
    expect(extent(20, 20)).toEqual({ w: MARGIN * 2 + 19 * CELL, h: MARGIN * 2 + 19 * CELL });
  });

  it("drives on the right-hand side", () => {
    expect(rightOf({ x: 1, y: 0 })).toEqual({ x: -0, y: 1 }); // heading East, right is South
    const { a } = laneSegment([0, 0], [1, 0]);
    expect(a.y).toBeGreaterThan(MARGIN);
  });

  it("places a street vehicle by the engine's remaining minutes only", () => {
    const loc = { kind: "street", from: [0, 0], to: [1, 0], minutesLeft: 2, travelTime: 4, index: 0, load: 1 } as const;
    const half = placeVehicle(vehicle(loc as never), new Map());
    const { a, b } = laneSegment([0, 0], [1, 0]);
    expect(half.x).toBeCloseTo((a.x + b.x) / 2);
    const done = placeVehicle(vehicle({ ...loc, minutesLeft: 0 } as never), new Map());
    expect(done.x).toBeCloseTo(b.x);
  });

  it("puts queued vehicles in slots and hides the overflow", () => {
    const first = placeVehicle(vehicle({ kind: "light", at: [1, 1], side: "North", index: 0, queueLength: 5 }), new Map());
    expect(first.hidden).toBe(false);
    expect({ x: first.x, y: first.y }).toEqual(queueSlot([1, 1], "North", 0).p);
    const overflow = placeVehicle(vehicle({ kind: "light", at: [1, 1], side: "North", index: VISIBLE_SLOTS, queueLength: 5 }), new Map());
    expect(overflow.hidden).toBe(true);
    expect(placeVehicle(vehicle({ kind: "arrived", at: [2, 2] }), new Map()).hidden).toBe(true);
  });

  it("uses one key for both directions of a road", () => {
    expect(roadKey([1, 1], [2, 1])).toBe(roadKey([2, 1], [1, 1]));
  });
});

describe("translations", () => {
  it("has every English key in Arabic and no empty strings", () => {
    const en = Object.keys(STRINGS.en).sort();
    const ar = Object.keys(STRINGS.ar).sort();
    expect(ar).toEqual(en);
    for (const value of Object.values(STRINGS.ar)) expect(String(value).trim()).not.toBe("");
  });
});
