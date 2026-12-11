// Shared click handling for the 3D city, the graph layer and the lite 2D map, so every view
// behaves the same: what a click does depends only on the active tool.
import type { Pos, StateJson } from "../api/types";
import { useApp } from "../store";
import { sfx } from "./sound";
import { useExp } from "./store";


/** True while the stage shows something other than the live world (scenario or replay). */
export function stageReadOnly() {
  const e = useExp.getState();
  return !!e.scenario || !!e.replay;
}

export function clickCrossroad(pos: Pos) {
  const app = useApp.getState();
  const { tool } = useExp.getState();
  if (tool === "select" || stageReadOnly()) {
    app.select({ type: "crossroad", pos });
    sfx.tap();
    return;
  }
  if (tool === "add") {
    let pick = app.pick;
    if (pick !== "start" && pick !== "destination") {
      // After a full pick, a new click starts a new trip.
      app.updateAddDraft({ start: null, destination: null });
      pick = "start";
    }
    app.setPick(pick);
    app.pickCrossroad(pos);
    sfx.step();
    return;
  }
  if (tool === "path") {
    let pick = app.pick;
    if (pick !== "from" && pick !== "to") {
      app.setPathDraft({ from: null, to: null });
      useApp.setState({ pathResult: null });
      pick = "from";
    }
    app.setPick(pick);
    app.pickCrossroad(pos);
    useExp.getState().setDijkstra(0, true);
    sfx.step();
  }
}

export async function clickRoad(a: Pos, b: Pos) {
  const app = useApp.getState();
  const { tool } = useExp.getState();
  if (tool === "close" && !stageReadOnly()) {
    const street = app.sim?.streets.find((s) => s.from[0] === a[0] && s.from[1] === a[1] && s.to[0] === b[0] && s.to[1] === b[1]);
    const closing = !street?.closed;
    const before = app.sim;
    const ok = await app.setRoadworks(a, b, closing);
    if (ok) {
      (closing ? sfx.close : sfx.open)();
      markRerouted(before);
      useExp.getState().camera({ kind: "fitPoints", points: [a, b] });
    }
    return;
  }
  app.select({ type: "road", a, b });
  sfx.tap();
}

/** Remember which vehicles got a different plan from the latest engine update. */
export function markRerouted(before: StateJson | null, after: StateJson | null = useApp.getState().sim) {
  if (!before || !after) return;
  const plan = new Map(before.vehicles.map((v) => [v.name, JSON.stringify(v.plannedPath)]));
  const changed = new Set<string>();
  for (const v of after.vehicles) {
    if (v.arrived) continue;
    const old = plan.get(v.name);
    if (old !== undefined && old !== JSON.stringify(v.plannedPath)) changed.add(v.name);
  }
  useExp.getState().setRoutesChanged(changed);
}

export function clickVehicle(name: string) {
  useApp.getState().select({ type: "vehicle", name });
  sfx.tap();
}
