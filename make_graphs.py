# Usage: python make_graphs.py results\big\big_benchmark_raw_new.csv
# Median over seeds. Error bars = 25th to 75th percentile.
# Speedup is computed per seed (1x1 time of the same seed / config time), then median.
import os, sys
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

# Neapolitan palette (matches the report)
CHOC, CHOC_L, MUTED = "#6B4E45", "#8A6A5F", "#7A6A63"
STRAW, STRAW_D = "#F2B8C6", "#B4707F"
VAN, VAN_L, LINE = "#EBD9A8", "#FBF6EA", "#E6DACB"

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Georgia", "DejaVu Serif"],
    "figure.facecolor": "white", "axes.facecolor": VAN_L,
    "axes.edgecolor": LINE, "axes.labelcolor": CHOC, "axes.titlecolor": CHOC,
    "xtick.color": CHOC_L, "ytick.color": CHOC_L, "text.color": CHOC,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "axes.axisbelow": True, "grid.color": LINE, "grid.linewidth": 0.8,
})

src = sys.argv[1] if len(sys.argv) > 1 else "results/big/big_benchmark_raw_new.csv"
out = os.path.dirname(src) or "."

df = pd.read_csv(src, encoding="utf-8-sig")
t = df.pivot_table(index="seed", columns=["mpi_processes", "omp_threads"],
                   values="elapsed_seconds", aggfunc="mean")
q = df.pivot_table(index="seed", columns=["mpi_processes", "omp_threads"],
                   values="best_distance", aggfunc="mean")
base = t[(1, 1)]

rows = []
for (r, th) in t.columns:
    w = r * th
    time = t[(r, th)].dropna()
    sp = (base / t[(r, th)]).dropna()
    ef = sp / w * 100
    d = q[(r, th)].dropna()
    rows.append(dict(
        label=f"{r}×{th}", mpi=r, threads=th, workers=w, runs=len(time),
        time=time.median(), time_lo=time.quantile(.25), time_hi=time.quantile(.75),
        speedup=sp.median(), speedup_lo=sp.quantile(.25), speedup_hi=sp.quantile(.75),
        eff=ef.median(), eff_lo=ef.quantile(.25), eff_hi=ef.quantile(.75),
        dist=d.mean(), dist_std=d.std()))
g = pd.DataFrame(rows).sort_values(["workers", "mpi"]).reset_index(drop=True)
g.to_csv(os.path.join(out, "summary_median.csv"), index=False)

n = int(g.runs.min())
note = f"median of {n} runs, bars = 25th–75th percentile"

def colors(df):
    # sequential = chocolate, OpenMP only = strawberry, uses MPI = vanilla
    return [CHOC_L if w == 1 else (STRAW if m == 1 else VAN)
            for w, m in zip(df.workers, df.mpi)]

legend = [Patch(facecolor=CHOC_L, edgecolor=CHOC, label="Sequential (1×1)"),
          Patch(facecolor=STRAW, edgecolor=CHOC, label="OpenMP only"),
          Patch(facecolor=VAN, edgecolor=CHOC, label="MPI (with or without OpenMP)")]

def draw(y, yerr, ylabel, title, name, ref=None):
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(g.label, y, yerr=yerr, capsize=5, color=colors(g), edgecolor=CHOC,
           linewidth=0.8, ecolor=CHOC, error_kw={"elinewidth": 1})
    if ref is not None:
        ax.axhline(ref, ls="--", lw=1.2, color=STRAW_D)
    ax.set_xlabel("MPI ranks × OpenMP threads per rank")
    ax.set_ylabel(ylabel)
    ax.set_title(title, fontsize=13, pad=12)
    ax.grid(axis="x", visible=False)
    ax.legend(handles=legend, frameon=False, fontsize=9, loc="upper center",
              bbox_to_anchor=(0.5, -0.16), ncol=3)
    fig.tight_layout()
    fig.savefig(os.path.join(out, name), dpi=200)
    plt.close(fig)

def bar(col, ylabel, title, name, ref=None):
    med, lo, hi = g[col], g[col + "_lo"], g[col + "_hi"]
    yerr = [(med - lo).clip(lower=0), (hi - med).clip(lower=0)]
    draw(med, yerr, ylabel, f"{title}\n({note})", name, ref)

bar("time", "Runtime (s)", "HamsterHoard: runtime", "runtime.png")
bar("speedup", "Speedup (1×1 time / time)", "HamsterHoard: speedup", "speedup.png", ref=1)
bar("eff", "Efficiency (%)", "HamsterHoard: efficiency", "efficiency.png", ref=100)
draw(g.dist, g.dist_std, "Best distance (lower is better)",
     f"HamsterHoard: solution quality\n(mean of {n} runs, bars = std dev)", "quality.png")

print(g[["label", "runs", "time", "speedup", "eff", "dist"]].round(2).to_string(index=False))