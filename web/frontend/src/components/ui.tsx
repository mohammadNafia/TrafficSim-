import {
  forwardRef,
  useEffect,
  useId,
  useRef,
  useState,
  type ButtonHTMLAttributes,
  type InputHTMLAttributes,
  type ReactNode,
} from "react";
import { AnimatePresence, motion } from "motion/react";
import { AlertTriangle, CheckCircle2, Info, X } from "lucide-react";
import { useApp } from "../store";

const cx = (...parts: (string | false | null | undefined)[]) => parts.filter(Boolean).join(" ");
export { cx };

type Variant = "primary" | "secondary" | "ghost" | "danger" | "cobalt";
type Size = "sm" | "md";

const VARIANTS: Record<Variant, string> = {
  primary: "bg-ink text-white hover:bg-navy-3 disabled:bg-ink-3",
  cobalt: "bg-cobalt text-white hover:bg-cobalt-600 disabled:bg-cobalt-soft",
  secondary:
    "bg-surface text-ink ring-1 ring-inset ring-line-strong hover:bg-subtle disabled:text-ink-3",
  ghost: "text-ink-2 hover:bg-subtle hover:text-ink disabled:text-ink-3",
  danger: "bg-stop text-white hover:brightness-95 disabled:opacity-50",
};

export const Button = forwardRef<
  HTMLButtonElement,
  ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant; size?: Size; icon?: ReactNode }
>(function Button({ variant = "secondary", size = "md", icon, className, children, ...rest }, ref) {
  return (
    <button
      ref={ref}
      {...rest}
      className={cx(
        "inline-flex select-none items-center justify-center gap-1.5 whitespace-nowrap rounded-full font-medium transition-[background-color,color,box-shadow,transform] duration-150 active:scale-[0.98]",
        size === "sm" ? "h-8 px-3 text-[13px]" : "h-9 px-4 text-[13.5px]",
        VARIANTS[variant],
        className,
      )}
    >
      {icon}
      {children}
    </button>
  );
});

export function IconButton({
  label,
  children,
  className,
  active,
  tone = "light",
  ...rest
}: ButtonHTMLAttributes<HTMLButtonElement> & { label: string; active?: boolean; tone?: "light" | "dark" }) {
  return (
    <Tooltip text={label}>
      <button
        aria-label={label}
        aria-pressed={active}
        {...rest}
        className={cx(
          "inline-flex size-8 items-center justify-center rounded-full transition-colors duration-150",
          tone === "light"
            ? active
              ? "bg-ink text-white"
              : "text-ink-2 hover:bg-subtle hover:text-ink"
            : active
              ? "bg-white text-ink"
              : "text-white/70 hover:bg-white/10 hover:text-white",
          "disabled:opacity-40",
          className,
        )}
      >
        {children}
      </button>
    </Tooltip>
  );
}

export function Tooltip({ text, children, side = "top" }: { text: string; children: ReactNode; side?: "top" | "bottom" }) {
  const [open, setOpen] = useState(false);
  const timer = useRef<number | undefined>(undefined);
  const show = () => {
    window.clearTimeout(timer.current);
    timer.current = window.setTimeout(() => setOpen(true), 350);
  };
  const hide = () => {
    window.clearTimeout(timer.current);
    setOpen(false);
  };
  useEffect(() => () => window.clearTimeout(timer.current), []);
  return (
    <span className="relative inline-flex" onMouseEnter={show} onMouseLeave={hide} onFocus={show} onBlur={hide}>
      {children}
      <AnimatePresence>
        {open && (
          <motion.span
            role="tooltip"
            initial={{ opacity: 0, y: side === "top" ? 4 : -4 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.14 }}
            className={cx(
              "pointer-events-none absolute left-1/2 z-50 -translate-x-1/2 whitespace-nowrap rounded-md bg-ink px-2 py-1 text-[12px] font-medium text-white shadow-lens",
              side === "top" ? "bottom-full mb-2" : "top-full mt-2",
            )}
          >
            {text}
          </motion.span>
        )}
      </AnimatePresence>
    </span>
  );
}

export function Field({
  label,
  hint,
  children,
  htmlFor,
}: {
  label: ReactNode;
  hint?: ReactNode;
  children: ReactNode;
  htmlFor?: string;
}) {
  return (
    <div className="flex flex-col gap-1.5">
      <label htmlFor={htmlFor} className="text-[12.5px] font-medium text-ink-2">
        {label}
      </label>
      {children}
      {hint && <p className="text-[12px] leading-snug text-ink-3">{hint}</p>}
    </div>
  );
}

const inputClass =
  "h-9 w-full rounded-[10px] bg-subtle px-3 text-[14px] text-ink ring-1 ring-inset ring-transparent outline-none transition-shadow placeholder:text-ink-3 hover:ring-line-strong focus:bg-surface focus:ring-2 focus:ring-cobalt aria-[invalid=true]:ring-stop";

export const TextInput = forwardRef<HTMLInputElement, InputHTMLAttributes<HTMLInputElement>>(
  function TextInput({ className, ...rest }, ref) {
    return <input ref={ref} {...rest} className={cx(inputClass, className)} />;
  },
);

/** Whole-number input that keeps the typed text and reports a clamped number or null. */
export function NumberInput({
  value,
  onChange,
  min,
  max,
  id,
  className,
  ariaLabel,
}: {
  value: number;
  onChange: (n: number) => void;
  min: number;
  max: number;
  id?: string;
  className?: string;
  ariaLabel?: string;
}) {
  const [text, setText] = useState(String(value));
  useEffect(() => setText(String(value)), [value]);
  const parsed = Number(text);
  const invalid = text.trim() === "" || !Number.isInteger(parsed) || parsed < min || parsed > max;
  return (
    <div className={cx("relative", className)}>
      <input
        id={id}
        aria-label={ariaLabel}
        inputMode="numeric"
        type="number"
        min={min}
        max={max}
        value={text}
        aria-invalid={invalid}
        onChange={(e) => {
          setText(e.target.value);
          const n = Number(e.target.value);
          if (e.target.value.trim() !== "" && Number.isInteger(n) && n >= min && n <= max) onChange(n);
        }}
        onBlur={() => setText(String(value))}
        className={cx(inputClass, "num pe-14")}
        dir="ltr"
      />
      <span className="caption pointer-events-none absolute end-3 top-1/2 -translate-y-1/2" dir="ltr">
        {min}–{max}
      </span>
    </div>
  );
}

export function Segmented<T extends string>({
  value,
  options,
  onChange,
  size = "md",
  label,
}: {
  value: T;
  options: { value: T; label: ReactNode; icon?: ReactNode }[];
  onChange: (v: T) => void;
  size?: "sm" | "md";
  label?: string;
}) {
  const id = useId();
  return (
    <div role="tablist" aria-label={label} className="relative inline-flex rounded-full bg-subtle p-0.5 ring-1 ring-inset ring-line">
      {options.map((o) => {
        const active = o.value === value;
        return (
          <button
            key={o.value}
            role="tab"
            aria-selected={active}
            onClick={() => onChange(o.value)}
            className={cx(
              "relative z-10 inline-flex items-center gap-1.5 rounded-full font-medium transition-colors duration-150",
              size === "sm" ? "h-7 px-2.5 text-[12.5px]" : "h-8 px-3.5 text-[13px]",
              active ? "text-ink" : "text-ink-2 hover:text-ink",
            )}
          >
            {active && (
              <motion.span
                layoutId={`seg-${id}`}
                className="absolute inset-0 -z-10 rounded-full bg-surface shadow-[0_1px_2px_rgb(11_16_32/0.08),0_0_0_1px_rgb(11_16_32/0.04)]"
                transition={{ type: "spring", stiffness: 500, damping: 40 }}
              />
            )}
            {o.icon}
            {o.label}
          </button>
        );
      })}
    </div>
  );
}

export function Eyebrow({ children, className }: { children: ReactNode; className?: string }) {
  return <div className={cx("eyebrow", className)}>{children}</div>;
}

export function PageTitle({
  eyebrow,
  before,
  accent,
  after,
  right,
}: {
  eyebrow: ReactNode;
  before: ReactNode;
  accent: ReactNode;
  after?: ReactNode;
  right?: ReactNode;
}) {
  return (
    <div className="flex flex-wrap items-end justify-between gap-4">
      <div>
        <Eyebrow>{eyebrow}</Eyebrow>
        <h1 className="mt-2 text-[30px] font-medium leading-[1.05] tracking-[-0.03em] text-ink md:text-[34px]">
          {before} <span className="accent">{accent}</span>
          {after && <> {after}</>}
        </h1>
      </div>
      {right}
    </div>
  );
}

export function EmptyState({ icon, title, body, action }: { icon: ReactNode; title: ReactNode; body: ReactNode; action?: ReactNode }) {
  return (
    <div className="flex flex-col items-center px-6 py-10 text-center">
      <div className="mb-3 flex size-11 items-center justify-center rounded-full bg-subtle text-ink-2">{icon}</div>
      <div className="text-[15px] font-medium text-ink">{title}</div>
      <p className="mt-1 max-w-[260px] text-[13px] text-ink-2">{body}</p>
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function KeyValue({ k, v, mono = true }: { k: ReactNode; v: ReactNode; mono?: boolean }) {
  return (
    <div className="flex items-baseline justify-between gap-3 py-1">
      <span className="text-[12.5px] text-ink-2">{k}</span>
      <span className={cx("text-[13px] text-ink", mono && "num")}>{v}</span>
    </div>
  );
}

export function Kbd({ children }: { children: ReactNode }) {
  return (
    <kbd className="num inline-flex h-5 min-w-5 items-center justify-center rounded-[5px] bg-surface px-1.5 text-[11px] text-ink-2 ring-1 ring-inset ring-line-strong">
      {children}
    </kbd>
  );
}

export function Toasts() {
  const toasts = useApp((s) => s.toasts);
  const dismiss = useApp((s) => s.dismissToast);
  const t = useApp((s) => s.t);
  return (
    <div aria-live="polite" className="pointer-events-none fixed bottom-5 end-5 z-[70] flex w-[min(380px,calc(100vw-2.5rem))] flex-col gap-2">
      <AnimatePresence initial={false}>
        {toasts.map((toast) => (
          <motion.div
            key={toast.id}
            layout
            initial={{ opacity: 0, y: 12, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, scale: 0.98, transition: { duration: 0.15 } }}
            transition={{ type: "spring", stiffness: 420, damping: 34 }}
            className="pointer-events-auto flex gap-3 rounded-[14px] bg-surface p-3.5 shadow-pop ring-1 ring-line"
          >
            <span className="mt-0.5 shrink-0">
              {toast.tone === "error" ? (
                <AlertTriangle className="size-4 text-stop" />
              ) : toast.tone === "success" ? (
                <CheckCircle2 className="size-4 text-go" />
              ) : (
                <Info className="size-4 text-cobalt" />
              )}
            </span>
            <div className="min-w-0 flex-1">
              <p className="text-[13.5px] leading-snug text-ink">{toast.text}</p>
              {toast.detail && (
                <ul className="mt-1.5 space-y-0.5">
                  {toast.detail.slice(0, 5).map((d, i) => (
                    <li key={i} className="text-[12.5px] leading-snug text-ink-2">
                      {d}
                    </li>
                  ))}
                </ul>
              )}
            </div>
            <button
              onClick={() => dismiss(toast.id)}
              aria-label={t("common.close")}
              className="-m-1 flex size-6 shrink-0 items-center justify-center rounded-full text-ink-3 hover:bg-subtle hover:text-ink"
            >
              <X className="size-3.5" />
            </button>
          </motion.div>
        ))}
      </AnimatePresence>
    </div>
  );
}

export function ConfirmDialog() {
  const confirm = useApp((s) => s.confirm);
  const ask = useApp((s) => s.ask);
  const t = useApp((s) => s.t);
  const [working, setWorking] = useState(false);
  const confirmRef = useRef<HTMLButtonElement>(null);
  const cancelRef = useRef<HTMLButtonElement>(null);
  const titleId = useId();

  useEffect(() => {
    if (!confirm) return;
    const previous = document.activeElement as HTMLElement | null;
    window.setTimeout(() => cancelRef.current?.focus(), 30);
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") ask(null);
      if (e.key === "Tab") {
        const items = [cancelRef.current, confirmRef.current].filter(Boolean) as HTMLElement[];
        const i = items.indexOf(document.activeElement as HTMLElement);
        e.preventDefault();
        items[(i + (e.shiftKey ? items.length - 1 : 1)) % items.length]?.focus();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => {
      window.removeEventListener("keydown", onKey);
      previous?.focus?.();
    };
  }, [confirm, ask]);

  return (
    <AnimatePresence>
      {confirm && (
        <motion.div
          className="fixed inset-0 z-[80] flex items-center justify-center bg-ink/30 p-4 backdrop-blur-[2px]"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          onMouseDown={(e) => e.target === e.currentTarget && ask(null)}
        >
          <motion.div
            role="alertdialog"
            aria-modal="true"
            aria-labelledby={titleId}
            initial={{ opacity: 0, y: 10, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 6, scale: 0.98 }}
            transition={{ type: "spring", stiffness: 420, damping: 34 }}
            className="w-full max-w-[420px] rounded-[20px] bg-surface p-6 shadow-pop"
          >
            <h2 id={titleId} className="text-[18px] font-medium tracking-[-0.02em]">
              {confirm.title}
            </h2>
            <p className="mt-2 text-[13.5px] leading-relaxed text-ink-2">{confirm.body}</p>
            <div className="mt-6 flex justify-end gap-2">
              <Button ref={cancelRef} variant="secondary" onClick={() => ask(null)}>
                {t("common.cancel")}
              </Button>
              <Button
                ref={confirmRef}
                variant={confirm.danger ? "danger" : "primary"}
                disabled={working}
                onClick={async () => {
                  setWorking(true);
                  try {
                    await confirm.onConfirm();
                  } finally {
                    setWorking(false);
                    ask(null);
                  }
                }}
              >
                {confirm.confirmLabel}
              </Button>
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}

export function SectionTitle({ children, right }: { children: ReactNode; right?: ReactNode }) {
  return (
    <div className="mb-2 flex items-center justify-between gap-2">
      <h3 className="text-[13px] font-medium text-ink">{children}</h3>
      {right}
    </div>
  );
}

export function Pill({ children, tone = "neutral" }: { children: ReactNode; tone?: "neutral" | "cobalt" | "orange" | "go" | "stop" | "caution" }) {
  const tones = {
    neutral: "bg-subtle text-ink-2",
    cobalt: "bg-cobalt-tint text-cobalt",
    orange: "bg-orange-tint text-orange",
    go: "bg-go-tint text-go",
    stop: "bg-stop-tint text-stop",
    caution: "bg-caution-tint text-[#9a6a00]",
  };
  return (
    <span className={cx("inline-flex h-5 items-center gap-1 rounded-full px-2 text-[11.5px] font-medium", tones[tone])}>
      {children}
    </span>
  );
}
