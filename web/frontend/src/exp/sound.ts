// Optional interface sounds, synthesised with WebAudio (no audio files). Muted by default;
// nothing plays unless the visitor turns sound on in Settings.
import { useExp } from "./store";

let ctx: AudioContext | null = null;

function audio() {
  if (!useExp.getState().sound) return null;
  try {
    ctx ??= new AudioContext();
    if (ctx.state === "suspended") void ctx.resume();
    return ctx;
  } catch {
    return null;
  }
}

function tone(freq: number, start: number, dur: number, gain = 0.05, type: OscillatorType = "sine") {
  const a = audio();
  if (!a) return;
  const t0 = a.currentTime + start;
  const osc = a.createOscillator();
  const g = a.createGain();
  osc.type = type;
  osc.frequency.setValueAtTime(freq, t0);
  g.gain.setValueAtTime(0, t0);
  g.gain.linearRampToValueAtTime(gain, t0 + 0.012);
  g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
  osc.connect(g).connect(a.destination);
  osc.start(t0);
  osc.stop(t0 + dur + 0.05);
}

export const sfx = {
  tap: () => tone(880, 0, 0.08, 0.025, "triangle"),
  add: () => {
    tone(660, 0, 0.12, 0.04);
    tone(990, 0.07, 0.16, 0.035);
  },
  close: () => {
    tone(330, 0, 0.18, 0.05, "square");
    tone(247, 0.1, 0.22, 0.04, "square");
  },
  open: () => {
    tone(392, 0, 0.12, 0.04);
    tone(523, 0.08, 0.16, 0.04);
  },
  arrive: () => tone(1175, 0, 0.18, 0.02),
  siren: () => {
    tone(740, 0, 0.18, 0.025, "triangle");
    tone(988, 0.2, 0.18, 0.025, "triangle");
  },
  step: () => tone(520, 0, 0.06, 0.02, "triangle"),
};
