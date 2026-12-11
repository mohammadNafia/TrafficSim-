// Frame-rate probe shared by the 3D scene and the settings sheet (kept tiny so the
// settings sheet does not pull three.js into the main bundle).
// `state` is the live renderer state, kept for profiling from the browser console.
export const perf: { fps: number; state: unknown } = { fps: 0, state: null };
if (typeof window !== "undefined") (window as unknown as { __trafficPerf: typeof perf }).__trafficPerf = perf;

// Heat colours by vehicles per lane: 0, 1, 2, 3, 4+.
export const HEAT = ["#C9D1E3", "#7D8DFF", "#2442FF", "#F0A500", "#FF6A1A"] as const;
export const heatIndex = (n: number) => Math.min(4, n);
