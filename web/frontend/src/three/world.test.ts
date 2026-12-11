import { describe, expect, it } from "vitest";
import type { StreetJson, VehicleJson } from "../api/types";
import { CELL, HALF, cross, generateCity, placeVehicle, queueSlot } from "./world";
import { EXP_STRINGS } from "../i18n/exp";

const vehicle = (location: VehicleJson["location"]) => ({ name: "Car1", location }) as unknown as VehicleJson;

describe("3D city geometry", () => {
  it("keeps the engine axes: x East, y South, (0,0) at the north-west", () => {
    expect(cross([0, 0])).toEqual({ x: 0, z: 0 });
    expect(cross([2, 1])).toEqual({ x: 2 * CELL, z: CELL });
  });

  it("decoration is deterministic and never stands on a road", () => {
    const a = generateCity(6, 5);
    const b = generateCity(6, 5);
    expect(a.buildings).toEqual(b.buildings);
    const onRoad = (v: number) => {
      const k = Math.round(v / CELL);
      return Math.abs(v - k * CELL) < HALF;
    };
    for (const box of a.buildings) {
      // the footprint must stay inside one block, clear of every road band
      for (const [dx, dz] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) {
        const x = box.x + (dx * box.w) / 2;
        const z = box.z + (dz * box.d) / 2;
        expect(onRoad(x) && onRoad(z)).toBe(false);
      }
      expect(onRoad(box.x)).toBe(false);
      expect(onRoad(box.z)).toBe(false);
    }
  });

  it("places vehicles exactly where the engine says", () => {
    const streets = new Map<string, StreetJson>();
    const waiting = placeVehicle(vehicle({ kind: "light", at: [1, 1], side: "West", index: 0, queueLength: 1 }), streets);
    const slot = queueSlot([1, 1], "West", 0);
    expect(waiting.x).toBeCloseTo(slot.p.x);
    expect(waiting.z).toBeCloseTo(slot.p.z);
    expect(waiting.x).toBeLessThan(CELL); // west of the crossroad it waits at
    const half = placeVehicle(vehicle({ kind: "street", from: [0, 0], to: [1, 0], minutesLeft: 1, travelTime: 2, index: 0, load: 1 }), streets);
    expect(half.x).toBeGreaterThan(0);
    expect(half.x).toBeLessThan(CELL);
    expect(half.z).toBeGreaterThan(0); // heading East, it drives on the right (south) lane
    const arrived = placeVehicle(vehicle({ kind: "arrived", at: [2, 2] }), streets);
    expect(arrived.hidden).toBe(true);
  });
});

describe("experience texts", () => {
  it("has the same keys in English and Arabic, none empty", () => {
    expect(Object.keys(EXP_STRINGS.ar).sort()).toEqual(Object.keys(EXP_STRINGS.en).sort());
    for (const lang of ["en", "ar"] as const) for (const v of Object.values(EXP_STRINGS[lang])) expect(v.trim().length).toBeGreaterThan(0);
  });

  it("keeps the same placeholders in both languages", () => {
    const holes = (s: string) => (s.match(/\{\w+\}/g) ?? []).sort().join();
    for (const k of Object.keys(EXP_STRINGS.en) as (keyof typeof EXP_STRINGS.en)[]) expect(holes(EXP_STRINGS.ar[k])).toBe(holes(EXP_STRINGS.en[k]));
  });
});
