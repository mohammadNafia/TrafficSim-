import { useEffect, useRef, useState } from "react";
import { CornerDownLeft, Eraser } from "lucide-react";
import { api } from "../api/client";
import { useApp } from "../store";
import { PageTitle } from "../components/ui";

const EXAMPLES = [
  "add-vehicle Car1 0 0 2 2",
  "add-vehicle Amb 2 0 0 2 priority",
  "tick 3",
  "status",
  "roadworks 0 1 0 2 on",
  "path 0 0 2 2",
  "set-street 0 0 1 0 10",
  "set-light 1 1 north 4 20",
  "run",
  "stats",
  "help",
];

interface Line {
  id: number;
  input: string;
  output: string;
}

let lineId = 1;

export function ConsoleView() {
  const t = useApp((s) => s.t);
  const lang = useApp((s) => s.lang);
  const sid = useApp((s) => s.sid);
  const meta = useApp((s) => s.meta);
  const [lines, setLines] = useState<Line[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const historyRef = useRef<string[]>([]);
  const cursor = useRef(-1);
  const scroller = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    scroller.current?.scrollTo({ top: scroller.current.scrollHeight, behavior: "smooth" });
  }, [lines]);

  const run = async (line: string) => {
    if (!sid || busy) return;
    setBusy(true);
    try {
      const result = await api.console(lang, sid, line);
      useApp.setState({ sim: result });
      setLines((l) => [...l.slice(-200), { id: lineId++, input: line, output: result.output ?? "" }]);
      if (line.trim()) historyRef.current = [...historyRef.current.filter((h) => h !== line), line];
      cursor.current = -1;
      setInput("");
    } catch (e) {
      setLines((l) => [...l, { id: lineId++, input: line, output: (e as Error).message || t("common.offline") }]);
    } finally {
      setBusy(false);
      inputRef.current?.focus();
    }
  };

  return (
    <div className="flex h-full min-h-0 flex-col gap-4">
      <PageTitle eyebrow={t("page.console.eyebrow")} before={t("page.console.title")} accent={t("page.console.accent")} />
      <p className="max-w-[720px] text-[13.5px] text-ink-2">{t("con.note")}</p>
      <div className="flex min-h-0 flex-1 flex-col gap-4 xl:flex-row">
        <div className="flex min-h-[420px] flex-1 flex-col overflow-hidden rounded-[20px] bg-navy text-white shadow-pop" dir="ltr">
          <div className="flex items-center justify-between border-b border-white/10 px-4 py-2.5">
            <div className="flex items-center gap-1.5">
              <span className="size-2.5 rounded-full bg-white/15" />
              <span className="size-2.5 rounded-full bg-white/15" />
              <span className="size-2.5 rounded-full bg-white/15" />
              <span className="ms-3 font-mono text-[11.5px] text-white/45">python main.py --commands</span>
            </div>
            <button onClick={() => setLines([])} className="inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[12px] text-white/60 hover:bg-white/10 hover:text-white">
              <Eraser className="size-3.5" />
              {t("con.clear")}
            </button>
          </div>
          <div ref={scroller} className="scroll-thin min-h-0 flex-1 overflow-y-auto px-4 py-3 font-mono text-[12.5px] leading-relaxed" onClick={() => inputRef.current?.focus()}>
            <p className="whitespace-pre-wrap text-white/55" dir="auto">
              {meta?.commandIntro}
            </p>
            {lines.map((l) => (
              <div key={l.id} className="mt-2">
                <div className="text-white">
                  <span className="text-cobalt-soft">&gt;</span> {l.input}
                </div>
                {l.output && (
                  <pre className="whitespace-pre-wrap text-white/75" dir="auto">
                    {l.output.replace(/\n$/, "")}
                  </pre>
                )}
              </div>
            ))}
          </div>
          <form
            className="flex items-center gap-2 border-t border-white/10 px-3 py-2.5"
            onSubmit={(e) => {
              e.preventDefault();
              void run(input);
            }}
          >
            <span className="ps-1 font-mono text-[13px] text-cobalt-soft">&gt;</span>
            <input
              ref={inputRef}
              autoFocus
              value={input}
              disabled={busy}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                const h = historyRef.current;
                if (e.key === "ArrowUp" && h.length) {
                  e.preventDefault();
                  cursor.current = cursor.current < 0 ? h.length - 1 : Math.max(0, cursor.current - 1);
                  setInput(h[cursor.current]);
                } else if (e.key === "ArrowDown" && cursor.current >= 0) {
                  e.preventDefault();
                  cursor.current = cursor.current + 1;
                  if (cursor.current >= h.length) {
                    cursor.current = -1;
                    setInput("");
                  } else setInput(h[cursor.current]);
                }
              }}
              placeholder={t("con.placeholder")}
              aria-label={t("con.placeholder")}
              spellCheck={false}
              autoComplete="off"
              className="h-9 flex-1 bg-transparent font-mono text-[13px] text-white outline-none placeholder:text-white/30"
            />
            <button type="submit" disabled={busy} className="inline-flex h-8 items-center gap-1.5 rounded-full bg-cobalt px-3 text-[12.5px] font-medium hover:bg-cobalt-600 disabled:opacity-50">
              {t("con.run")}
              <CornerDownLeft className="size-3.5" />
            </button>
          </form>
        </div>
        <aside className="flex w-full shrink-0 flex-col gap-4 xl:w-[380px]">
          <div className="card p-4">
            <div className="eyebrow mb-2">{t("con.examples")}</div>
            <div className="flex flex-wrap gap-1.5" dir="ltr">
              {EXAMPLES.map((ex) => (
                <button key={ex} onClick={() => void run(ex)} disabled={busy} className="rounded-full bg-subtle px-2.5 py-1 font-mono text-[11.5px] text-ink-2 ring-1 ring-inset ring-line hover:bg-cobalt-tint hover:text-cobalt">
                  {ex}
                </button>
              ))}
            </div>
          </div>
          <div className="card scroll-thin min-h-0 flex-1 overflow-auto p-4">
            <div className="eyebrow mb-2">help</div>
            <pre className={`${lang === "ar" ? "whitespace-pre-wrap" : "whitespace-pre"} font-mono text-[10.5px] leading-relaxed text-ink-2`} dir="auto">
              {meta?.commandHelp}
            </pre>
          </div>
        </aside>
      </div>
    </div>
  );
}
