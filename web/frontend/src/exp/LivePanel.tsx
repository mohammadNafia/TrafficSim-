// Collaboration interface for the shared live city: presence, activity, quick add, host tools.
import { useEffect, useMemo, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import { Ambulance, Car, Check, Copy, Crown, Lock, QrCode, Radio, RotateCcw, Users, X } from "lucide-react";
import QRCode from "qrcode";
import { create } from "zustand";
import type { Pos, StateJson } from "../api/types";
import { cx } from "../components/ui";
import { fmtPos, liveAct, useApp } from "../store";
import { useT, type AnyKey } from "../i18n/exp";
import { live, savedNickname, useLive, type FeedItem, type LiveStatus } from "../live/client";
import { panel } from "./Hud";
import { sfx } from "./sound";
import { useExp } from "./store";

export const useLiveUi = create<{ open: boolean; invite: boolean }>(() => ({ open: false, invite: false }));

type T = ReturnType<typeof useT>;

const STATUS_DOT: Record<LiveStatus, string> = {
  online: "bg-go",
  connecting: "bg-caution",
  reconnecting: "bg-caution",
  offline: "bg-stop",
  idle: "bg-ink-3",
};

export function joinUrl() {
  return `${location.origin}/?join`;
}

const p = (v: unknown) => (Array.isArray(v) ? fmtPos(v as Pos) : String(v ?? ""));

/** One line of collaborative activity, in the viewer's language. */
export function feedText(item: FeedItem, t: T, youId?: string) {
  const who = item.who ? (item.who.id === youId ? t("x.live.mine") : item.who.name) : t("x.live.someone");
  const v = item.values;
  const lang = useApp.getState().lang;
  if (item.text) return item.text[lang];
  switch (item.key) {
    case "add_vehicle":
      return t(v.priority ? "x.feed.addPriority" : "x.feed.add", { who, name: String(v.name) });
    case "roadworks":
      return v.closed
        ? t("x.feed.close", { who, a: p(v.a), b: p(v.b), n: Number(v.rerouted ?? 0) })
        : t("x.feed.open", { who, a: p(v.a), b: p(v.b) });
    case "playback":
      return v.playing ? t("x.feed.play", { who, speed: Number(v.speed) }) : t("x.feed.pause", { who });
    case "reset":
      return t("x.feed.reset", { who });
    case "new_city":
      return t("x.feed.newCity", { who, w: Number(v.width), h: Number(v.height) });
    case "ambient":
      return t(v.on ? "x.feed.ambientOn" : "x.feed.ambientOff", { who });
    case "street":
      return t("x.feed.street", { who, a: p(v.a), b: p(v.b) });
    case "light":
      return t("x.feed.light", { who, p: p(v.position) });
    case "reopen_all":
      return t("x.feed.reopenAll", { who, n: Number(v.n) });
    default:
      return item.key;
  }
}

/** A random trip that is long enough to be worth watching (same rule as the server's ambient traffic). */
function randomTrip(sim: StateJson): [Pos, Pos] {
  const min = Math.max(2, Math.floor((sim.width + sim.height) / 3));
  for (let i = 0; i < 60; i++) {
    const a: Pos = [Math.floor(Math.random() * sim.width), Math.floor(Math.random() * sim.height)];
    const b: Pos = [Math.floor(Math.random() * sim.width), Math.floor(Math.random() * sim.height)];
    if (Math.abs(a[0] - b[0]) + Math.abs(a[1] - b[1]) >= min) return [a, b];
  }
  return [[0, 0], [sim.width - 1, sim.height - 1]];
}

export async function quickSend(priority: boolean) {
  const sim = useLive.getState().state;
  if (!sim) return;
  const [start, destination] = randomTrip(sim);
  const result = await liveAct("add_vehicle", { start, destination, priority });
  if (result?.name) {
    sfx.add();
    const name = String(result.name);
    useApp.getState().select({ type: "vehicle", name });
    useExp.getState().setFollow(name);
  }
}

// ----- top-bar pill ---------------------------------------------------------------------------------

export function LivePill() {
  const t = useT();
  const world = useApp((s) => s.world);
  const status = useLive((s) => s.status);
  const online = useLive((s) => s.room?.online ?? 0);
  const open = useLiveUi((s) => s.open);
  if (world === "demo") return null;
  if (world === "user")
    return (
      <button
        onClick={() => void useApp.getState().switchWorld("live")}
        className="ms-1 inline-flex h-8 items-center gap-1.5 rounded-full bg-cobalt px-3 text-[12px] font-medium text-white hover:bg-cobalt-600"
      >
        <Radio className="size-3.5" />
        <span className="hidden sm:inline">{t("x.live.toLive")}</span>
      </button>
    );
  return (
    <button
      onClick={() => useLiveUi.setState({ open: !open })}
      aria-expanded={open}
      aria-label={t("x.live.title")}
      className={cx(
        "ms-1 inline-flex h-8 items-center gap-2 rounded-full px-2.5 text-[12px] font-medium ring-1 transition-colors",
        open ? "bg-ink text-white ring-ink" : "bg-cobalt-tint text-cobalt ring-cobalt/20 hover:bg-cobalt/15",
      )}
    >
      <span className="relative flex size-2">
        {status === "online" && <span className="absolute inline-flex size-2 animate-ping rounded-full bg-go opacity-60" />}
        <span className={cx("relative inline-flex size-2 rounded-full", STATUS_DOT[status])} />
      </span>
      {status === "online" ? (
        <>
          <Users className="size-3.5" />
          <span className="num">{online}</span>
        </>
      ) : (
        <span>{t(`x.live.status.${status}` as AnyKey)}</span>
      )}
    </button>
  );
}

// ----- drawer ------------------------------------------------------------------------------------------

function ago(at: number, lang: string) {
  const s = Math.max(0, Math.round(Date.now() / 1000 - at));
  const fmt = new Intl.RelativeTimeFormat(lang, { numeric: "auto", style: "narrow" });
  if (s < 60) return fmt.format(-s, "second");
  return fmt.format(-Math.round(s / 60), "minute");
}

export function LiveDrawer() {
  const t = useT();
  const lang = useApp((s) => s.lang);
  const world = useApp((s) => s.world);
  const open = useLiveUi((s) => s.open);
  const { status, you, room, people, feed, latency, keyRejected } = useLive();
  const [name, setName] = useState(savedNickname());
  const [, force] = useState(0);
  useEffect(() => {
    if (!open) return;
    const id = window.setInterval(() => force((x) => x + 1), 5000);
    return () => window.clearInterval(id);
  }, [open]);
  useEffect(() => {
    if (you?.name && !savedNickname()) setName("");
  }, [you?.name]);
  const host = you?.role === "host";
  const show = open && world === "live";

  return (
    <AnimatePresence>
      {show && (
        <motion.aside
          key="live"
          initial={{ opacity: 0, y: -8 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -8 }}
          transition={{ duration: 0.2 }}
          className={cx(panel, "pointer-events-auto absolute start-3 top-[68px] z-40 flex max-h-[calc(100dvh-170px)] w-[min(360px,calc(100vw-24px))] flex-col overflow-hidden md:start-4 md:top-[72px]")}
          aria-label={t("x.live.title")}
        >
          <div className="flex items-start justify-between gap-3 border-b border-line px-4 py-3">
            <div className="min-w-0">
              <div className="eyebrow flex items-center gap-1.5">
                <span className={cx("inline-flex size-1.5 rounded-full", STATUS_DOT[status])} />
                {t(`x.live.status.${status}` as AnyKey)}
                {latency !== null && status === "online" && <span className="num text-ink-3">· {t("x.live.latency", { ms: latency })}</span>}
              </div>
              <div className="mt-0.5 truncate text-[15px] font-semibold tracking-[-0.01em]">{room?.name ?? t("x.live.title")}</div>
              <div className="text-[12px] text-ink-3">
                {t("x.live.online", { n: room?.online ?? 0 })} · {t("x.minute")} <span className="num">{room?.minute ?? 0}</span>
              </div>
            </div>
            <button onClick={() => useLiveUi.setState({ open: false })} className="rounded-full p-1.5 text-ink-3 hover:bg-subtle hover:text-ink" aria-label="Close">
              <X className="size-4" />
            </button>
          </div>

          <div className="no-scrollbar flex-1 overflow-y-auto px-4 py-3">
            <p className="text-[12px] leading-relaxed text-ink-2">{t("x.live.explain")}</p>
            {keyRejected && <p className="mt-2 rounded-lg bg-caution-tint px-2.5 py-1.5 text-[12px] text-ink">{t("x.live.notHostKey")}</p>}

            {/* quick add */}
            <div className="mt-3 grid grid-cols-2 gap-2">
              <button onClick={() => void quickSend(false)} disabled={status !== "online"} className="flex h-11 items-center justify-center gap-2 rounded-[12px] bg-cobalt text-[13.5px] font-medium text-white hover:bg-cobalt-600 disabled:opacity-40">
                <Car className="size-4" /> {t("x.live.quickCar")}
              </button>
              <button onClick={() => void quickSend(true)} disabled={status !== "online"} className="flex h-11 items-center justify-center gap-2 rounded-[12px] bg-orange-tint text-[13.5px] font-medium text-orange ring-1 ring-orange/25 hover:bg-orange/15 disabled:opacity-40">
                <Ambulance className="size-4" /> {t("x.live.quickAmb")}
              </button>
            </div>
            <p className="mt-1.5 text-[11.5px] text-ink-3">{t("x.live.quickHint")}</p>
            <button onClick={() => { useExp.getState().setTool("add"); useLiveUi.setState({ open: false }); }} className="mt-1 text-[12px] font-medium text-cobalt hover:underline">
              {t("x.live.pick")} →
            </button>

            {/* name */}
            <form
              className="mt-4"
              onSubmit={(e) => {
                e.preventDefault();
                if (name.trim()) live.setName(name.trim());
              }}
            >
              <label className="text-[12px] font-medium text-ink-2" htmlFor="live-name">
                {t("x.live.nickname")}
              </label>
              <div className="mt-1 flex gap-2">
                <input id="live-name" value={name} maxLength={18} placeholder={you?.name ?? ""} onChange={(e) => setName(e.target.value)} className="h-9 min-w-0 flex-1 rounded-[10px] bg-subtle px-3 text-[13px] outline-none ring-1 ring-line focus:ring-cobalt" />
                <button className="h-9 rounded-[10px] bg-ink px-3 text-[12.5px] font-medium text-white">{t("x.live.save")}</button>
              </div>
            </form>

            {/* people */}
            <div className="mt-4">
              <div className="eyebrow">{t("x.live.people")}</div>
              <ul className="mt-1.5 flex flex-wrap gap-1.5">
                {people.slice(0, 14).map((person) => (
                  <li key={person.id} className={cx("inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[12px]", person.id === you?.id ? "bg-cobalt-tint text-cobalt" : "bg-subtle text-ink-2")}>
                    {person.role === "host" && <Crown className="size-3 text-caution" />}
                    {person.name}
                    {person.id === you?.id && <span className="text-[10.5px] opacity-70">({t("x.live.you")})</span>}
                  </li>
                ))}
                {people.length > 14 && <li className="rounded-full bg-subtle px-2 py-0.5 text-[12px] text-ink-3">+{people.length - 14}</li>}
              </ul>
            </div>

            {/* activity */}
            <div className="mt-4">
              <div className="eyebrow">{t("x.live.activity")}</div>
              {feed.length === 0 ? (
                <p className="mt-1.5 text-[12px] text-ink-3">{t("x.live.noActivity")}</p>
              ) : (
                <ol className="mt-1.5 space-y-1">
                  {[...feed].reverse().slice(0, 10).map((item) => (
                    <li key={item.id} className="flex items-baseline justify-between gap-3 text-[12.5px]">
                      <button
                        className="min-w-0 truncate text-start text-ink-2 hover:text-ink"
                        onClick={() => item.vehicle && useApp.getState().select({ type: "vehicle", name: item.vehicle })}
                      >
                        {feedText(item, t, you?.id)}
                      </button>
                      <span className="shrink-0 text-[11px] text-ink-3">{ago(item.at, lang)}</span>
                    </li>
                  ))}
                </ol>
              )}
            </div>

            {room && <p className="mt-4 text-[11px] leading-relaxed text-ink-3">{t("x.live.limits", { g: room.limits.guestActive, c: room.limits.guestClosed, a: room.limits.activeMax })}</p>}

            {host && <HostTools />}
          </div>

          <div className="flex gap-2 border-t border-line px-4 py-3">
            <button onClick={() => useLiveUi.setState({ invite: true })} className="flex h-9 flex-1 items-center justify-center gap-1.5 rounded-[10px] bg-subtle text-[12.5px] font-medium text-ink hover:bg-line">
              <QrCode className="size-4" /> {t("x.live.invite")}
            </button>
            <button onClick={() => { useLiveUi.setState({ open: false }); void useApp.getState().switchWorld("user"); }} className="flex h-9 flex-1 items-center justify-center gap-1.5 rounded-[10px] bg-subtle text-[12.5px] font-medium text-ink hover:bg-line">
              <Lock className="size-3.5" /> {t("x.live.toSandbox")}
            </button>
          </div>
        </motion.aside>
      )}
    </AnimatePresence>
  );
}

function HostTools() {
  const t = useT();
  const room = useLive((s) => s.room);
  const ask = useApp((s) => s.ask);
  if (!room) return null;
  const chip = "inline-flex h-8 items-center gap-1.5 rounded-full px-3 text-[12px] font-medium ring-1 ring-line hover:bg-subtle";
  return (
    <div className="mt-4 rounded-[14px] bg-caution-tint/60 p-3 ring-1 ring-caution/25">
      <div className="eyebrow flex items-center gap-1.5">
        <Crown className="size-3.5 text-caution" /> {t("x.live.hostPanel")}
      </div>
      <div className="mt-2 flex flex-wrap gap-1.5">
        <button className={chip} onClick={() => void liveAct("ambient", { on: !room.ambient })}>
          {room.ambient && <Check className="size-3.5" />} {t("x.live.ambient")}
        </button>
        <button className={chip} onClick={() => void liveAct("reopen_all")}>
          {t("x.live.reopenAll")}
        </button>
        <button
          className={cx(chip, "text-stop")}
          onClick={() =>
            ask({
              title: t("x.live.renew"),
              body: t("x.live.renewBody"),
              confirmLabel: t("x.live.renew"),
              danger: true,
              onConfirm: async () => {
                await liveAct("reset");
              },
            })
          }
        >
          <RotateCcw className="size-3.5" /> {t("x.live.renew")}
        </button>
      </div>
    </div>
  );
}

// ----- notices for other people's actions -----------------------------------------------------------------

export function LiveNotices() {
  const t = useT();
  const world = useApp((s) => s.world);
  const you = useLive((s) => s.you);
  const [items, setItems] = useState<FeedItem[]>([]);
  useEffect(() => {
    const onFeed = (e: Event) => {
      const item = (e as CustomEvent<FeedItem>).detail;
      if (item.who?.id === useLive.getState().you?.id) return; // you already got a toast
      if (item.kind === "road") return; // road changes already appear as event stories
      if (item.kind === "vehicle") sfx.add();
      setItems((list) => [...list.slice(-2), item]);
      window.setTimeout(() => setItems((list) => list.filter((x) => x.id !== item.id)), 4200);
    };
    window.addEventListener("live:feed", onFeed);
    return () => window.removeEventListener("live:feed", onFeed);
  }, []);
  if (world !== "live") return null;
  return (
    <div className="pointer-events-none flex flex-col items-center gap-1.5" aria-live="polite">
      <AnimatePresence>
        {items.map((item) => (
          <motion.button
            key={item.id}
            layout
            initial={{ opacity: 0, y: -10, scale: 0.96 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: -6 }}
            onClick={() => item.vehicle && useApp.getState().select({ type: "vehicle", name: item.vehicle })}
            className={cx(panel, "pointer-events-auto flex items-center gap-2 rounded-full py-1.5 ps-1.5 pe-3.5 text-[13px]")}
          >
            <span className={cx("flex size-6 items-center justify-center rounded-full text-white", item.values.priority ? "bg-orange" : item.kind === "vehicle" ? "bg-cobalt" : "bg-ink")}>
              {item.kind === "vehicle" ? item.values.priority ? <Ambulance className="size-3.5" /> : <Car className="size-3.5" /> : <Crown className="size-3.5" />}
            </span>
            {feedText(item, t, you?.id)}
          </motion.button>
        ))}
      </AnimatePresence>
    </div>
  );
}

// ----- invite ----------------------------------------------------------------------------------------------

export function InviteSheet() {
  const t = useT();
  const open = useLiveUi((s) => s.invite);
  const [svg, setSvg] = useState("");
  const [copied, setCopied] = useState(false);
  const url = useMemo(() => joinUrl(), []);
  useEffect(() => {
    if (!open) return;
    void QRCode.toString(url, { type: "svg", margin: 2, errorCorrectionLevel: "M", color: { dark: "#0B1020", light: "#FFFFFF" } }).then(setSvg);
  }, [open, url]);
  return (
    <AnimatePresence>
      {open && (
        <motion.div className="fixed inset-0 z-[60] flex items-center justify-center bg-ink/40 p-4" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} onClick={() => useLiveUi.setState({ invite: false })}>
          <motion.div
            role="dialog"
            aria-modal
            aria-label={t("x.live.invite")}
            initial={{ scale: 0.96, y: 8 }}
            animate={{ scale: 1, y: 0 }}
            exit={{ scale: 0.96, y: 8 }}
            onClick={(e) => e.stopPropagation()}
            className="card w-[min(420px,100%)] p-6 text-center"
          >
            <div className="eyebrow">{t("x.live.invite")}</div>
            <h2 className="mt-1 text-[22px] font-semibold tracking-[-0.02em]">{t("x.live.scan")}</h2>
            <div className="mx-auto mt-4 w-[min(300px,80vw)] [&>svg]:h-auto [&>svg]:w-full" dangerouslySetInnerHTML={{ __html: svg }} />
            <p className="num mt-3 break-all text-[13px] text-ink-2" dir="ltr">{url}</p>
            <div className="mt-4 flex justify-center gap-2">
              <button
                onClick={async () => {
                  await navigator.clipboard?.writeText(url).catch(() => undefined);
                  setCopied(true);
                  window.setTimeout(() => setCopied(false), 1600);
                }}
                className="inline-flex h-10 items-center gap-1.5 rounded-full bg-ink px-4 text-[13.5px] font-medium text-white"
              >
                {copied ? <Check className="size-4" /> : <Copy className="size-4" />} {copied ? t("x.live.copied") : t("x.live.copy")}
              </button>
              <button onClick={() => useLiveUi.setState({ invite: false })} className="inline-flex h-10 items-center rounded-full bg-subtle px-4 text-[13.5px] font-medium">
                <X className="size-4" />
              </button>
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
