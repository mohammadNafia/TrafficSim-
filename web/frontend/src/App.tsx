import { lazy, Suspense, useEffect, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import { BarChart3, BookOpen, Clapperboard, LayoutGrid, Menu, Route, SquareTerminal, WifiOff, X } from "lucide-react";
import { useApp, type View } from "./store";
import { usePlayback, useShortcuts } from "./components/Playback";
import { Button, ConfirmDialog, Toasts, cx } from "./components/ui";
import { WorkspaceView } from "./views/WorkspaceView";
import { PathView } from "./views/PathView";
import { ScenariosView } from "./views/ScenariosView";
import { ConsoleView } from "./views/ConsoleView";
import { GuideView } from "./views/GuideView";
import type { StringKey } from "./i18n/strings";

// Recharts is large; load the analytics page only when it is opened.
const AnalyticsView = lazy(() => import("./views/AnalyticsView").then((m) => ({ default: m.AnalyticsView })));

const NAV: { section: StringKey; items: { view: View; label: StringKey; icon: typeof LayoutGrid }[] }[] = [
  {
    section: "nav.section.simulate",
    items: [
      { view: "workspace", label: "nav.workspace", icon: LayoutGrid },
      { view: "scenarios", label: "nav.scenarios", icon: Clapperboard },
    ],
  },
  {
    section: "nav.section.understand",
    items: [
      { view: "path", label: "nav.path", icon: Route },
      { view: "analytics", label: "nav.analytics", icon: BarChart3 },
      { view: "guide", label: "nav.guide", icon: BookOpen },
    ],
  },
  { section: "nav.section.advanced", items: [{ view: "console", label: "nav.console", icon: SquareTerminal }] },
];

function Logo() {
  return (
    <svg viewBox="0 0 32 32" className="size-7" aria-hidden>
      <rect width="32" height="32" rx="9" fill="#0B1020" />
      <path d="M8 11h16M8 21h16M11 8v16M21 8v16" stroke="#5a6275" strokeWidth="2" />
      <circle cx="21" cy="11" r="3" fill="#2442FF" />
      <circle cx="11" cy="21" r="3" fill="#FF6A1A" />
    </svg>
  );
}

function LanguageSwitch() {
  const lang = useApp((s) => s.lang);
  const setLang = useApp((s) => s.setLang);
  const t = useApp((s) => s.t);
  return (
    <div className="flex items-center justify-between gap-2">
      <span className="text-[12px] text-ink-3">{t("nav.language")}</span>
      <div className="inline-flex rounded-full bg-subtle p-0.5 ring-1 ring-inset ring-line" role="radiogroup" aria-label={t("nav.language")}>
        {(["en", "ar"] as const).map((l) => (
          <button
            key={l}
            role="radio"
            aria-checked={lang === l}
            onClick={() => void setLang(l)}
            lang={l}
            className={cx("h-7 rounded-full px-3 text-[12.5px] font-medium transition-colors", lang === l ? "bg-surface text-ink shadow-[0_1px_2px_rgb(11_16_32/0.1)]" : "text-ink-2 hover:text-ink")}
            style={{ fontFamily: l === "ar" ? "IBM Plex Sans Arabic" : "Instrument Sans" }}
          >
            {l === "en" ? "English" : "العربية"}
          </button>
        ))}
      </div>
    </div>
  );
}

function Sidebar({ onNavigate }: { onNavigate?: () => void }) {
  const t = useApp((s) => s.t);
  const view = useApp((s) => s.view);
  const setView = useApp((s) => s.setView);
  const sim = useApp((s) => s.sim);
  const playing = useApp((s) => s.playing);
  return (
    <nav className="flex h-full flex-col gap-6 px-3 py-5" aria-label="Main">
      <div className="flex items-center gap-2.5 px-2">
        <Logo />
        <div className="leading-tight">
          <div className="text-[15px] font-semibold tracking-[-0.02em]">{t("app.name")}</div>
          <div className="text-[11.5px] text-ink-3">{t("app.tagline")}</div>
        </div>
      </div>
      <div className="flex flex-col gap-5">
        {NAV.map((group) => (
          <div key={group.section}>
            <div className="eyebrow mb-1.5 px-3 !text-ink-3">{t(group.section)}</div>
            <ul className="space-y-0.5">
              {group.items.map(({ view: v, label, icon: Icon }) => {
                const active = view === v;
                return (
                  <li key={v}>
                    <button
                      onClick={() => {
                        setView(v);
                        onNavigate?.();
                      }}
                      aria-current={active ? "page" : undefined}
                      className={cx(
                        "relative flex h-9 w-full items-center gap-2.5 rounded-[10px] px-3 text-[13.5px] transition-colors",
                        active ? "bg-surface font-medium text-ink shadow-[0_1px_2px_rgb(11_16_32/0.06)]" : "text-ink-2 hover:bg-surface/60 hover:text-ink",
                      )}
                    >
                      <Icon className={cx("size-4", active ? "text-cobalt" : "text-ink-3")} />
                      {t(label)}
                      {v === "workspace" && playing && (
                        <span className="ms-auto flex size-1.5">
                          <span className="absolute inline-flex size-1.5 animate-ping rounded-full bg-go opacity-70" />
                          <span className="relative inline-flex size-1.5 rounded-full bg-go" />
                        </span>
                      )}
                    </button>
                  </li>
                );
              })}
            </ul>
          </div>
        ))}
      </div>
      <div className="mt-auto space-y-3 rounded-[14px] bg-surface/70 p-3 ring-1 ring-line">
        <LanguageSwitch />
        {sim && (
          <div className="flex items-center justify-between text-[12px]">
            <span className="text-ink-3">{t("nav.session")}</span>
            <span className="text-ink-2">
              <span className="num" dir="ltr">{sim.width}×{sim.height}</span> · {t("kpi.minute")} <span className="num">{sim.minute}</span>
            </span>
          </div>
        )}
      </div>
    </nav>
  );
}

export default function App() {
  const status = useApp((s) => s.status);
  const boot = useApp((s) => s.boot);
  const lang = useApp((s) => s.lang);
  const view = useApp((s) => s.view);
  const sim = useApp((s) => s.sim);
  const t = useApp((s) => s.t);
  const [drawer, setDrawer] = useState(false);

  usePlayback();
  useShortcuts();

  useEffect(() => {
    void boot();
  }, [boot]);

  useEffect(() => {
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
    document.title = `${t("app.name")} — ${t("app.tagline")}`;
  }, [lang, t]);

  return (
    <div className="flex h-dvh overflow-hidden">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:start-3 focus:top-3 focus:z-50 focus:rounded-full focus:bg-ink focus:px-3 focus:py-1.5 focus:text-white">
        Skip to content
      </a>
      <aside className="hidden w-[244px] shrink-0 lg:block">
        <Sidebar />
      </aside>

      <AnimatePresence>
        {drawer && (
          <motion.div className="fixed inset-0 z-[60] lg:hidden" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
            <div className="absolute inset-0 bg-ink/30" onClick={() => setDrawer(false)} />
            <motion.div
              className="absolute inset-y-0 start-0 w-[280px] bg-canvas shadow-pop"
              initial={{ x: lang === "ar" ? 280 : -280 }}
              animate={{ x: 0 }}
              exit={{ x: lang === "ar" ? 280 : -280 }}
              transition={{ type: "spring", stiffness: 380, damping: 38 }}
            >
              <button onClick={() => setDrawer(false)} aria-label={t("common.close")} className="absolute end-3 top-4 flex size-8 items-center justify-center rounded-full hover:bg-surface">
                <X className="size-4" />
              </button>
              <Sidebar onNavigate={() => setDrawer(false)} />
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center justify-between border-b border-line px-4 py-3 lg:hidden">
          <div className="flex items-center gap-2">
            <Logo />
            <span className="text-[15px] font-semibold">{t("app.name")}</span>
          </div>
          <button onClick={() => setDrawer(true)} aria-label={t("nav.collapse")} className="flex size-9 items-center justify-center rounded-full hover:bg-surface">
            <Menu className="size-5" />
          </button>
        </header>
        <main id="main" className="scroll-thin min-h-0 flex-1 overflow-y-auto p-4 md:p-6 lg:ps-2">
          {status === "loading" && <LoadingState />}
          {status === "offline" && (
            <div className="flex h-full items-center justify-center">
              <div className="card max-w-[440px] p-8 text-center">
                <div className="mx-auto mb-4 flex size-12 items-center justify-center rounded-full bg-stop-tint text-stop">
                  <WifiOff className="size-5" />
                </div>
                <p className="text-[14px] leading-relaxed text-ink-2">{t("common.offline")}</p>
                <Button variant="primary" className="mt-5" onClick={() => void boot()}>
                  {t("common.retry")}
                </Button>
              </div>
            </div>
          )}
          {status === "ready" && sim && (
            <motion.div key={view} className="h-full" initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.25, ease: [0.22, 1, 0.36, 1] }}>
              {view === "workspace" && <WorkspaceView sim={sim} />}
              {view === "path" && <PathView sim={sim} />}
              {view === "scenarios" && <ScenariosView />}
              {view === "analytics" && (
                <Suspense fallback={<div className="card h-[340px] animate-pulse" />}>
                  <AnalyticsView sim={sim} />
                </Suspense>
              )}
              {view === "console" && <ConsoleView />}
              {view === "guide" && <GuideView />}
            </motion.div>
          )}
        </main>
      </div>
      <Toasts />
      <ConfirmDialog />
    </div>
  );
}

function LoadingState() {
  const t = useApp((s) => s.t);
  return (
    <div className="flex h-full flex-col gap-4" aria-busy="true" aria-label={t("common.loading")}>
      <div className="h-10 w-64 animate-pulse rounded-[10px] bg-surface/70" />
      <div className="h-[72px] animate-pulse rounded-[20px] bg-surface/70" />
      <div className="flex min-h-0 flex-1 gap-4">
        <div className="flex-1 animate-pulse rounded-[20px] bg-surface/70" />
        <div className="hidden w-[372px] animate-pulse rounded-[20px] bg-surface/70 xl:block" />
      </div>
      <p className="sr-only">{t("common.loading")}</p>
    </div>
  );
}
