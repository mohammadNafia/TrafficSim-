import { Component, type ReactNode } from "react";

/** Last-resort fallback: instead of a blank page, explain and offer a reload. */
export class RootBoundary extends Component<{ children: ReactNode }, { error: Error | null }> {
  state = { error: null as Error | null };
  static getDerivedStateFromError(error: Error) {
    return { error };
  }
  componentDidCatch(error: Error) {
    console.error("TrafficSim UI error", error);
  }
  render() {
    const { error } = this.state;
    if (!error) return this.props.children;
    return (
      <div className="flex h-dvh items-center justify-center p-6">
        <div className="card max-w-[520px] p-8">
          <p className="text-[15px] font-medium">Something in the interface failed.</p>
          <p className="mt-2 text-[13px] text-ink-2">The simulation on the server is unaffected. Reload to continue.</p>
          <pre data-error className="scroll-thin mt-4 max-h-48 overflow-auto rounded-[10px] bg-subtle p-3 text-[11px] text-ink-2">{String(error.stack || error.message)}</pre>
          <button className="mt-5 h-10 rounded-full bg-ink px-5 text-[14px] font-medium text-white" onClick={() => location.reload()}>
            Reload
          </button>
        </div>
      </div>
    );
  }
}
