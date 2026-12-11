// Shapes returned by the FastAPI backend (web/backend/app/simulation.py).

export type Lang = "en" | "ar";
export type Pos = [number, number];
export type SideName = "North" | "East" | "South" | "West";
export type LightStateName = "Green" | "Yellow" | "Red";

export interface LightJson {
  state: LightStateName;
  minute: number;
  duration: number;
  flow: number;
  releaseLimit: number;
  queueCapacity: number;
  queue: string[];
}

export interface CrossroadJson {
  x: number;
  y: number;
  waiting: number;
  lights: Record<SideName, LightJson>;
}

export interface StreetJson {
  from: Pos;
  to: Pos;
  travelTime: number;
  capacity: number;
  load: number;
  closed: boolean;
  vehicles: [string, number][]; // [name, minutesLeft], front first
}

export type VehicleLocation =
  | { kind: "light"; at: Pos; side: SideName; index: number; queueLength: number }
  | {
      kind: "street";
      from: Pos;
      to: Pos;
      minutesLeft: number;
      travelTime: number;
      index: number;
      load: number;
    }
  | { kind: "arrived"; at: Pos }
  | { kind: "unknown"; at: Pos };

export interface VehicleJson {
  name: string;
  priority: boolean;
  start: Pos;
  destination: Pos;
  arrived: boolean;
  route: Pos[];
  plannedPath: Pos[];
  nextStop: Pos | null;
  travelTime: number;
  drivingTime: number;
  waitingTime: number;
  statusKey: string;
  status: string;
  noRoute: boolean;
  location: VehicleLocation;
  estimatedMinutes: number | null;
}

export interface PhaseJson {
  state: LightStateName;
  minute: number;
  duration: number;
  text: string;
}

export type EventKind =
  | "arrived"
  | "priority"
  | "status"
  | "route"
  | "no_route"
  | "vehicle_added"
  | "road_closed"
  | "road_opened"
  | "street_set"
  | "light_set"
  | "city"
  | "run_done"
  | "run_stopped"
  | "info";

export interface EventJson {
  id: number;
  minute: number;
  kind: EventKind;
  vehicle: string | null;
  text: string;
}

export interface Settings {
  travel_time: number;
  street_capacity: number;
  flow: number;
  queue_capacity: number;
}

export interface StateJson {
  id: string;
  version: number;
  lang: Lang;
  minute: number;
  width: number;
  height: number;
  settings: Settings;
  phase: { northSouth: PhaseJson; eastWest: PhaseJson };
  crossroads: CrossroadJson[];
  streets: StreetJson[];
  vehicles: VehicleJson[];
  summary: {
    total: number;
    active: number;
    arrived: number;
    priority: number;
    closedRoads: number;
    averageTravelTime: number | null;
  };
  events: EventJson[];
  lastEventId: number;
  // Present on some responses only:
  run?: { allArrived: boolean; stillDriving: number; limit: number; text: string };
  changes?: string[];
  output?: string;
}

export interface Limits {
  grid_max: number;
  minutes_max: number;
  run_limit_default: number;
  run_limit_max: number;
  travel_time_max: number;
  capacity_max: number;
  flow_max: number;
  queue_capacity_max: number;
}

export interface ScenarioCatalogItem {
  name: ScenarioName;
  title: string;
  steps: string[];
  web: boolean;
  size: [number, number];
}

export type ScenarioName = "directions" | "ambulance" | "rush_hour" | "road_closure" | "emergency" | "city_rush";

export interface MetaJson {
  limits: Limits;
  defaults: { travel_time: number; street_capacity: number; flow: number; queue_capacity: number };
  maxNameLength: number;
  light: { green: number; yellow: number; red: number };
  sides: SideName[];
  help: string;
  commandHelp: string;
  commandIntro: string;
  scenarios: ScenarioCatalogItem[];
}

export interface RoutePreview {
  start: Pos;
  destination: Pos;
  same: boolean;
  path: Pos[];
  minutes: number | null;
  streets: number;
  entrySide: SideName | null;
  entrySideText: string | null;
  queue: { count: number; capacity: number; full: boolean; state: LightStateName } | null;
}

export interface PathResult {
  start: Pos;
  destination: Pos;
  found: boolean;
  path: Pos[];
  minutes: number | null;
  steps: { from: Pos; to: Pos; travelTime: number; direction: SideName }[];
  route: string | null;
  text: string;
  /** The original algorithm's own priority-queue operations, in order (see backend). */
  trace: { op: "settle" | "relax" | "skip"; distance: number; pos: Pos }[];
}

export interface HistoryPoint {
  minute: number;
  total: number;
  active: number;
  arrived: number;
  moving: number;
  waiting: number;
  queued: number;
  onStreets: number;
}

export interface ScenarioJson {
  id: string;
  name: ScenarioName;
  title: string;
  web: boolean;
  total: number;
  done: number;
  finished: boolean;
  steps: { number: number; text: string; output: string | null }[];
  note: string;
}

export interface ScenarioPayload {
  scenario: ScenarioJson;
  state: StateJson;
}
