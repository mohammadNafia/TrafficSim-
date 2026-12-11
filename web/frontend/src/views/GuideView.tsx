import type { LightStateName } from "../api/types";
import { useApp } from "../store";
import { Kbd, PageTitle } from "../components/ui";
import { cx } from "../components/ui";

const NEXT: Record<LightStateName, LightStateName> = { Green: "Yellow", Yellow: "Red", Red: "Green" };
const BG = { Green: "bg-go", Yellow: "bg-caution", Red: "bg-stop" } as const;

/** Same rule as TrafficLight.tick(): documentation only, the engine runs the real lights. */
function cycle(start: LightStateName, already: number, durations: Record<LightStateName, number>, minutes: number) {
  let state = start;
  let inState = already;
  const out: LightStateName[] = [];
  for (let i = 0; i < minutes; i++) {
    inState += 1;
    if (inState > durations[state]) {
      state = NEXT[state];
      inState = 1;
    }
    out.push(state);
  }
  return out;
}

export function GuideView() {
  const t = useApp((s) => s.t);
  const meta = useApp((s) => s.meta);
  const d = { Green: meta?.light.green ?? 3, Yellow: meta?.light.yellow ?? 1, Red: meta?.light.red ?? 5 };
  const total = d.Green + d.Yellow + d.Red + 1;
  const ns = cycle("Green", 0, d, total);
  const ew = cycle("Red", 1, d, total);
  const [title, ...body] = (meta?.help ?? "").split("\n");

  return (
    <div className="flex flex-col gap-4">
      <PageTitle eyebrow={t("page.guide.eyebrow")} before={t("page.guide.title")} accent={t("page.guide.accent")} />
      <div className="grid gap-4 xl:grid-cols-[1fr_380px]">
        <div className="flex flex-col gap-4">
          <section className="card p-5">
            <div className="eyebrow mb-3">{t("insp.lights")}</div>
            <div className="scroll-thin overflow-x-auto" dir="ltr">
              <table className="w-full min-w-[520px] border-separate border-spacing-1">
                <thead>
                  <tr>
                    <th className="w-[140px]" />
                    {ns.map((_, i) => (
                      <th key={i} className="num text-center text-[11px] font-normal text-ink-3">
                        {i + 1}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {[
                    [t("phase.ns"), ns],
                    [t("phase.ew"), ew],
                  ].map(([label, states]) => (
                    <tr key={label as string}>
                      <td className="pe-2 text-[12.5px] text-ink-2" dir="auto">
                        {label as string}
                      </td>
                      {(states as LightStateName[]).map((s, i) => (
                        <td key={i}>
                          <div className={cx("h-7 rounded-[6px]", BG[s], i === total - 1 && "opacity-50")} title={t(`light.${s}` as const)} />
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="caption mt-3">
              {t("light.Green")} {d.Green} · {t("light.Yellow")} {d.Yellow} · {t("light.Red")} {d.Red} — {t("kpi.minute")} 1–{total}
            </p>
          </section>

          <section className="card p-6">
            <div className="eyebrow mb-1">{t("guide.fromEngine")}</div>
            <h2 className="mb-4 text-[20px] font-medium tracking-[-0.02em]">{title}</h2>
            <div className="max-w-[760px] whitespace-pre-wrap text-[14px] leading-[1.75] text-ink-2">{body.join("\n").trim()}</div>
          </section>
        </div>
        <aside className="flex flex-col gap-4">
          <section className="card p-5">
            <div className="eyebrow mb-3">{t("guide.shortcuts")}</div>
            <ul className="space-y-2.5 text-[13px]">
              {[
                [<Kbd key="s">Space</Kbd>, t("guide.k.play")],
                [<Kbd key="r">→</Kbd>, t("guide.k.step")],
                [<Kbd key="f">F</Kbd>, t("guide.k.fit")],
                [
                  <span key="z" className="flex gap-1">
                    <Kbd>+</Kbd>
                    <Kbd>−</Kbd>
                  </span>,
                  t("guide.k.zoom"),
                ],
                [<Kbd key="e">Esc</Kbd>, t("guide.k.esc")],
              ].map(([k, label], i) => (
                <li key={i} className="flex items-center justify-between gap-3">
                  <span className="text-ink-2">{label}</span>
                  {k}
                </li>
              ))}
            </ul>
          </section>
          <section className="rounded-[20px] bg-navy p-5 text-white">
            <div className="mb-2 font-mono text-[11px] uppercase tracking-[0.04em] text-cobalt-soft">{t("path.howTitle")}</div>
            <ol className="space-y-2.5">
              {(["path.how1", "path.how2", "path.how3", "path.how4"] as const).map((k, i) => (
                <li key={k} className="flex gap-3 text-[13px] leading-relaxed text-white/75">
                  <span className="num text-white/40">0{i + 1}</span>
                  {t(k)}
                </li>
              ))}
            </ol>
          </section>
        </aside>
      </div>
    </div>
  );
}
