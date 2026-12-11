"""Charts of the experiments, drawn from assets/data/results.json (the numbers are not typed in).

The experiments themselves run on the original engine: web/deliverables/assets/data/experiments.py.
Run:  python web/deliverables/02-scientific-report/src/make_charts.py
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
FIG = HERE.parent / "figures"
R = json.loads((HERE.parents[1] / "assets/data/results.json").read_text(encoding="utf-8"))

INK, MUTED, GRID = "#0B1020", "#5B6072", "#E4E6EC"
BLUE, ORANGE = "#2F54EB", "#E8590C"       # validated pair (light surface): CVD dE 32.3
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": "#9AA0B4",
                     "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
                     "axes.titlesize": 9.5, "axes.titleweight": "bold", "axes.titlelocation": "left",
                     "legend.frameon": False, "legend.fontsize": 8.5})


def style(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.yaxis.grid(True, color=GRID, lw=0.8)
    ax.set_axisbelow(True)


# ----- E1: load (stacked driving + waiting, waiting share labelled) -------------------------------
e1 = R["E1_load_5x5"]
fig, ax = plt.subplots(figsize=(6.6, 2.9), dpi=220)
x = np.arange(len(e1))
drv = [r["avg_driving"] for r in e1]
wai = [r["avg_waiting"] for r in e1]
ax.bar(x, drv, 0.56, color=BLUE, label="driving", edgecolor="white", lw=1.2)
ax.bar(x, wai, 0.56, bottom=drv, color=ORANGE, label="waiting at lights / in queues", edgecolor="white", lw=1.2)
for i, r in enumerate(e1):
    ax.text(i, r["avg_trip"] + 0.2, f'{r["avg_trip"]:.2f} min\n({r["waiting_share_pct"]:.1f} % waiting)',
            ha="center", va="bottom", fontsize=7.6, color=INK)
ax.set_xticks(x, [str(r["vehicles"]) for r in e1])
ax.set_xlabel("vehicles added at minute 0 (5×5 city, mean of seeds 1–5)")
ax.set_ylabel("mean trip time (min)")
ax.set_ylim(0, 13.5)
ax.legend(loc="upper left", ncol=2)
style(ax)
fig.tight_layout()
fig.savefig(FIG / "chart-e1-load.png")
plt.close(fig)

# ----- E2 + E3 side by side ---------------------------------------------------------------------
e2, e3 = R["E2_priority_5x5_80"], R["E3_roadworks_5x5_60"]
fig, (a, b) = plt.subplots(1, 2, figsize=(6.8, 2.6), dpi=220, gridspec_kw={"width_ratios": [1, 1.6]})
vals = [e2["priority_avg_wait"], e2["regular_avg_wait"]]
a.bar([0, 1], vals, 0.55, color=[ORANGE, BLUE], edgecolor="white")
for i, (v, n) in enumerate(zip(vals, [e2["priority_vehicles"], e2["regular_vehicles"]])):
    a.text(i, v + 0.12, f"{v:.2f} min\n(n = {n})", ha="center", va="bottom", fontsize=7.6)
a.set_xticks([0, 1], ["priority", "regular"])
a.set_ylabel("mean waiting time (min)")
a.set_ylim(0, 6.6)
a.set_title("E2  priority vs regular")
style(a)

keys, labels = ["avg_trip", "avg_driving", "avg_waiting"], ["trip", "driving", "waiting"]
xs = np.arange(3)
o = [e3["open"][k] for k in keys]
c = [e3["closed_centre"][k] for k in keys]
b.bar(xs - 0.2, o, 0.38, color=BLUE, label="all roads open", edgecolor="white")
b.bar(xs + 0.2, c, 0.38, color=ORANGE, label="4 roads at (2,2) closed", edgecolor="white")
for i in range(3):
    b.text(xs[i] - 0.2, o[i] + 0.12, f"{o[i]:.2f}", ha="center", va="bottom", fontsize=7.4)
    b.text(xs[i] + 0.2, c[i] + 0.12, f"{c[i]:.2f}", ha="center", va="bottom", fontsize=7.4)
b.set_xticks(xs, labels)
b.set_ylabel("mean time (min)")
b.set_ylim(0, 10.2)
b.legend(loc="upper right")
b.set_title("E3  roadworks around the centre")
style(b)
fig.tight_layout(w_pad=2.5)
fig.savefig(FIG / "chart-e2-e3.png")
plt.close(fig)

# ----- E4 + E5 side by side ---------------------------------------------------------------------
e4, e5 = R["E4_dijkstra"], R["E5_tick_7x5"]
fig, (a, b) = plt.subplots(1, 2, figsize=(6.8, 2.6), dpi=220)
nodes = [r["crossroads"] for r in e4]
ms = [r["median_ms"] for r in e4]
a.plot(nodes, ms, "o-", color=BLUE, lw=2, ms=6, mec="white", mew=1.5)
for r in e4:
    a.annotate(f'{r["grid"].replace("x", "×")}\n{r["median_ms"]:.3f} ms', (r["crossroads"], r["median_ms"]),
               textcoords="offset points", xytext=(7, -4), ha="left", va="top", fontsize=7.4)
a.set_xscale("log")
a.set_yscale("log")
a.set_xticks([25, 100, 400, 1600], ["25", "100", "400", "1600"])
a.set_yticks([0.1, 1, 10], ["0.1", "1", "10"])
a.minorticks_off()
a.set_xlim(15, 5000)
a.set_ylim(0.03, 25)
a.set_xlabel("crossroads |V| (log scale; corner-to-corner query)")
a.set_ylabel("median time (ms, log scale)")
a.set_title("E4  one Dijkstra query")
style(a)

veh = [r["vehicles"] for r in e5]
tk = [r["median_tick_ms"] for r in e5]
b.plot(veh, tk, "o-", color=ORANGE, lw=2, ms=6, mec="white", mew=1.5)
for v, t_ in zip(veh, tk):
    below = v == 50  # 25 and 50 vehicles lie close together: put one label under its point
    b.annotate(f"{t_:.3f}", (v, t_), textcoords="offset points", xytext=(0, -12 if below else 7),
               ha="center", fontsize=7.4)
b.set_xlabel("vehicles in a 7×5 city")
b.set_ylabel("median time of City.tick() (ms)")
b.set_ylim(0, 0.9)
b.set_title("E5  one simulated minute")
style(b)
fig.tight_layout(w_pad=2.5)
fig.savefig(FIG / "chart-e4-e5.png")
plt.close(fig)
print("charts written to", FIG)
