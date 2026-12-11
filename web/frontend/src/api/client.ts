import type {
  HistoryPoint,
  Lang,
  MetaJson,
  PathResult,
  Pos,
  RoutePreview,
  ScenarioName,
  ScenarioPayload,
  SideName,
  StateJson,
} from "./types";

export class ApiError extends Error {
  status: number;
  code: string;
  constructor(status: number, code: string, message: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

async function request<T>(method: string, path: string, lang: Lang, body?: unknown): Promise<T> {
  const sep = path.includes("?") ? "&" : "?";
  let response: Response;
  try {
    response = await fetch(`/api${path}${sep}lang=${lang}`, {
      method,
      headers: body === undefined ? undefined : { "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, "network", "");
  }
  if (!response.ok) {
    let code = "error";
    let message = response.statusText;
    try {
      const data = await response.json();
      code = data?.detail?.code ?? code;
      message = data?.detail?.message ?? message;
    } catch {
      /* not JSON */
    }
    throw new ApiError(response.status, code, message);
  }
  return response.json() as Promise<T>;
}

export interface NewCityBody {
  width: number;
  height: number;
  travelTime?: number;
  streetCapacity?: number;
  flow?: number;
  queueCapacity?: number;
}

export const api = {
  meta: (lang: Lang) => request<MetaJson>("GET", "/meta", lang),
  createSession: (lang: Lang, body?: NewCityBody, preset: "empty" | "showcase" = "empty") =>
    request<StateJson>("POST", `/sessions?preset=${preset}`, lang, body),
  showcase: (lang: Lang, sid: string) => request<StateJson>("POST", `/sessions/${sid}/showcase`, lang),
  spawn: (lang: Lang, sid: string, count: number, priorityShare = 0.06) =>
    request<StateJson & { added: string[] }>("POST", `/sessions/${sid}/spawn`, lang, { count, priorityShare }),
  state: (lang: Lang, sid: string) => request<StateJson>("GET", `/sessions/${sid}`, lang),
  newCity: (lang: Lang, sid: string, body: NewCityBody) =>
    request<StateJson>("POST", `/sessions/${sid}/city`, lang, body),
  reset: (lang: Lang, sid: string) => request<StateJson>("POST", `/sessions/${sid}/reset`, lang),
  addVehicle: (
    lang: Lang,
    sid: string,
    body: { name: string; start: Pos; destination: Pos; priority: boolean },
  ) => request<StateJson>("POST", `/sessions/${sid}/vehicles`, lang, body),
  routePreview: (lang: Lang, sid: string, start: Pos, dest: Pos) =>
    request<RoutePreview>(
      "GET",
      `/sessions/${sid}/route-preview?sx=${start[0]}&sy=${start[1]}&dx=${dest[0]}&dy=${dest[1]}`,
      lang,
    ),
  tick: (lang: Lang, sid: string, minutes = 1) =>
    request<StateJson>("POST", `/sessions/${sid}/tick`, lang, { minutes }),
  run: (lang: Lang, sid: string, limit?: number) =>
    request<StateJson>("POST", `/sessions/${sid}/run`, lang, { limit }),
  roadworks: (lang: Lang, sid: string, a: Pos, b: Pos, closed: boolean) =>
    request<StateJson>("POST", `/sessions/${sid}/roadworks`, lang, { a, b, closed }),
  street: (lang: Lang, sid: string, a: Pos, b: Pos, travelTime: number, capacity?: number) =>
    request<StateJson>("POST", `/sessions/${sid}/streets`, lang, { a, b, travelTime, capacity }),
  light: (
    lang: Lang,
    sid: string,
    position: Pos,
    side: SideName,
    flow: number,
    queueCapacity?: number,
  ) => request<StateJson>("POST", `/sessions/${sid}/lights`, lang, { position, side, flow, queueCapacity }),
  path: (lang: Lang, sid: string, start: Pos, dest: Pos) =>
    request<PathResult>(
      "GET",
      `/sessions/${sid}/path?sx=${start[0]}&sy=${start[1]}&dx=${dest[0]}&dy=${dest[1]}`,
      lang,
    ),
  history: (lang: Lang, sid: string) =>
    request<{ history: HistoryPoint[] }>("GET", `/sessions/${sid}/history`, lang),
  console: (lang: Lang, sid: string, line: string) =>
    request<StateJson>("POST", `/sessions/${sid}/console`, lang, { line }),
  startScenario: (lang: Lang, sid: string, name: ScenarioName) =>
    request<ScenarioPayload>("POST", `/sessions/${sid}/scenarios`, lang, { name }),
  scenario: (lang: Lang, sid: string, rid: string) =>
    request<ScenarioPayload>("GET", `/sessions/${sid}/scenarios/${rid}`, lang),
  nextScenarioStep: (lang: Lang, sid: string, rid: string) =>
    request<ScenarioPayload>("POST", `/sessions/${sid}/scenarios/${rid}/next`, lang),
};
