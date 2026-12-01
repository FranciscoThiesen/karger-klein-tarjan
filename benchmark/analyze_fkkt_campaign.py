#!/usr/bin/env python3
"""Summarize a Filter-KKT benchmark campaign.

    python3 benchmark/analyze_fkkt_campaign.py benchmark/results/<dir>

Reads the per-repetition CSV files written by run_fkkt_campaign.py and writes,
into the same directory:

    summary.csv   median / min / max per (suite, case, algorithm)
    summary.md    one table per suite: median time and time relative to Filter-KKT
    figures/      three charts, each as PNG and SVG

Every number in a chart also appears in summary.md. Requires NumPy and
Matplotlib for the figures; the tables need neither.
"""
import csv
import os
import statistics
import sys
from collections import OrderedDict, defaultdict

ALGORITHMS = OrderedDict([
    ("fkkt", "Filter-KKT"),
    ("fkkt_core", "Filter-KKT, bucketed Kruskal only"),
    ("fkkt_noreserve", "Filter-KKT, no reserve band"),
    ("fkkt_sampling", "Filter-KKT, uniform sampling forced"),
    ("kruskal_radix", "Kruskal, radix sort"),
    ("filter_kruskal_radix", "Filter-Kruskal, radix base case"),
    ("filter_kruskal", "Filter-Kruskal"),
    ("kruskal_std", "Kruskal, std::sort"),
    ("prim", "Prim, 4-ary heap (builds adjacency)"),
    ("boruvka", "Boruvka, contracting"),
    ("pbbs_serial", "PBBS serial MST"),
    ("parlay_filter", "ParlayLib filter-Kruskal (1 thread)"),
    ("repo_kkt", "original KKT"),
    ("repo_kruskal", "original Kruskal"),
    ("repo_prim", "original Prim"),
    ("repo_boruvka", "original Boruvka"),
])

CASES = {
    "gnm_r2": "random, m = 2n", "gnm_r4": "random, m = 4n", "gnm_r8": "random, m = 8n",
    "gnm_r16": "random, m = 16n", "gnm_r32": "random, m = 32n", "gnm_r64": "random, m = 64n",
    "rmat_r8": "power-law (R-MAT), m = 8n", "rmat_r16": "power-law (R-MAT), m = 16n",
    "rmat_r32": "power-law (R-MAT), m = 32n",
    "grid4": "grid, 4 neighbours", "grid4_natural_order": "grid, 4 neighbours, row-major input",
    "grid8": "grid, 8 neighbours",
    "knn10_distance": "10 nearest neighbours, distance weights",
    "knn32_distance": "32 nearest neighbours, distance weights",
    "knn16_clustered_distance": "16 nearest neighbours, clustered points",
    "gnm_r8_permutation_weights": "random, m = 8n, weights a permutation of 1..m",
    "gnm_r16_tied_weights": "random, m = 16n, weights 1..255 (ties)",
    "gnm_r16_heavy_tailed_weights": "random, m = 16n, heavy-tailed weights",
    "gnm_r16_vertexmax_weights": "random, m = 16n, adversarial weights",
    "gnm_r16_sorted_by_weight": "random, m = 16n, input sorted by weight",
    "gnm_r16_sorted_by_weight_descending": "random, m = 16n, input sorted by weight, descending",
    "gnm_r16_sorted_by_source": "random, m = 16n, input sorted by vertex",
    "gnm_n16M_r2": "random, n = 16M, m = 32M", "gnm_n16M_r8": "random, n = 16M, m = 128M",
    "gnm_n4M_r32": "random, n = 4M, m = 128M", "rmat_n16M_r8": "power-law, n = 16.8M, m = 134M",
    "grid4_n16M": "grid, n = 16M, m = 32M",
    "gnm_n10K_r8": "random, n = 10K, m = 80K", "gnm_n100K_r8": "random, n = 100K, m = 800K",
    "gnm_n250K_r32": "random, n = 250K, m = 8M", "gnm_n100K_r2": "random, n = 100K, m = 200K",
    "gnm_r2_u24": "random, m = 2n", "gnm_r8_u24": "random, m = 8n", "gnm_r32_u24": "random, m = 32n",
    "rmat_r16_u24": "power-law (R-MAT), m = 16n", "grid4_u24": "grid, 4 neighbours",
    "knn16_u24": "16 nearest neighbours, random weights",
    "gnm_r128_n250K": "random, n = 250K, m = 32M",
    "knn64_clustered_distance_n500K": "64 nearest neighbours, clustered, n = 500K",
    "gnm_r256_vertexmax_weights_n250K": "random, n = 250K, m = 64M, adversarial weights",
}

SUITES = OrderedDict([
    ("families", "One million vertices: topologies and weight models"),
    ("scale", "Larger graphs"),
    ("small", "Smaller graphs"),
    ("external", "Third-party implementations (weights below 2^24)"),
    ("repo", "This repository's original solvers on its certified fixtures"),
    ("ablation", "Filter-KKT with parts switched off or forced on"),
])


def load(directory):
    """{suite: {case: {"n", "m", "times": {algorithm: [ns, ...]}}}} in file order."""
    data = OrderedDict()
    for suite in SUITES:
        path = os.path.join(directory, f"{suite}.csv")
        if not os.path.exists(path):
            continue
        cases = OrderedDict()
        with open(path, newline="") as handle:
            for row in csv.DictReader(handle):
                case = cases.setdefault(row["label"], {"n": int(row["n"]), "m": int(row["m"]),
                                                       "times": defaultdict(list)})
                case["times"][row["algorithm"]].append(int(row["elapsed_ns"]))
        data[suite] = cases
    return data


def median_ms(samples):
    return statistics.median(samples) / 1e6


def case_name(label):
    return CASES.get(label, label)  # repository fixtures keep their own names


def count(value):
    if value >= 10_000_000:
        return f"{value / 1e6:.0f}M"
    if value >= 1_000_000:
        return f"{value / 1e6:.1f}M".replace(".0M", "M")
    if value >= 10_000:
        return f"{value / 1e3:.0f}K"
    return str(value)


def milliseconds(value):
    if value >= 100:
        return f"{value:.0f}"
    if value >= 10:
        return f"{value:.1f}"
    return f"{value:.2f}"


def ratio(value):
    return f"{value:.1f}x" if value >= 10 else f"{value:.2f}x"


def write_summary_csv(data, directory):
    with open(os.path.join(directory, "summary.csv"), "w", newline="") as handle:
        out = csv.writer(handle)
        out.writerow(["suite", "case", "n", "m", "algorithm", "repetitions", "median_ms", "min_ms", "max_ms",
                      "median_ns_per_edge", "median_relative_to_fkkt"])
        for suite, cases in data.items():
            for label, case in cases.items():
                base = median_ms(case["times"]["fkkt"])
                for algorithm, samples in case["times"].items():
                    med = median_ms(samples)
                    out.writerow([suite, label, case["n"], case["m"], algorithm, len(samples), f"{med:.4f}",
                                  f"{min(samples) / 1e6:.4f}", f"{max(samples) / 1e6:.4f}",
                                  f"{med * 1e6 / case['m']:.3f}", f"{med / base:.4f}"])


def write_summary_md(data, directory):
    lines = ["# Filter-KKT campaign summary", "",
             "Median wall time in milliseconds over the timed repetitions, single thread. The figure in",
             "parentheses is that time divided by Filter-KKT's on the same graph: above 1 means Filter-KKT",
             "was faster. Generated by `benchmark/analyze_fkkt_campaign.py`; per-repetition data is in the",
             "CSV files beside this one.", ""]
    for suite, cases in data.items():
        algorithms = [a for a in ALGORITHMS if any(a in case["times"] for case in cases.values())]
        lines += [f"## {SUITES[suite]}", ""]
        header = ["graph", "n", "m"] + [ALGORITHMS[a] for a in algorithms]
        lines.append("| " + " | ".join(header) + " |")
        lines.append("|" + "|".join(["---"] + ["---:"] * (len(header) - 1)) + "|")
        for label, case in cases.items():
            base = median_ms(case["times"]["fkkt"])
            cells = [case_name(label), count(case["n"]), count(case["m"])]
            for algorithm in algorithms:
                samples = case["times"].get(algorithm)
                if not samples:
                    cells.append("n/a")
                elif algorithm == "fkkt":
                    cells.append(f"**{milliseconds(base)}**")
                else:
                    med = median_ms(samples)
                    cells.append(f"{milliseconds(med)} ({ratio(med / base)})")
            lines.append("| " + " | ".join(cells) + " |")
        lines.append("")
    with open(os.path.join(directory, "summary.md"), "w") as handle:
        handle.write("\n".join(lines))


# ---------------------------------------------------------------- figures
# Light surface only. Colors come from a validated palette: categorical slots
# in fixed order for series, blue/red for faster/slower than the baseline.
SURFACE = "#ffffff"
INK = "#191919"
INK_SECONDARY = "#666666"
GRID = "#e7e7e7"
AXIS = "#c2c2c2"
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600"]
FASTER, SLOWER = "#257de0", "#ec4647"


def setup(plt):
    plt.rcParams.update({
        "font.family": ["Helvetica Neue", "Helvetica", "Arial", "DejaVu Sans"],
        "font.size": 10, "text.color": INK, "axes.labelcolor": INK_SECONDARY,
        "xtick.color": INK_SECONDARY, "ytick.color": INK_SECONDARY,
        "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
        "svg.fonttype": "none",
    })


def bare_axes(ax):
    for side in ("top", "right", "left", "bottom"):
        ax.spines[side].set_visible(False)
    ax.tick_params(length=0)


def rounded_bar(ax, x_base, x_tip, y, thickness_px, color):
    """A horizontal bar from x_base to x_tip: square at the base, 4px-rounded at the tip."""
    from matplotlib.patches import PathPatch
    from matplotlib.path import Path
    fig = ax.figure
    scale = fig.dpi / 100.0
    half = thickness_px * scale / 2
    (bx, cy), (tx, _) = ax.transData.transform([(x_base, y), (x_tip, y)])
    direction = 1 if tx >= bx else -1
    r = min(4 * scale, abs(tx - bx), half)
    y0, y1 = cy - half, cy + half
    inner = tx - direction * r
    vertices = [(bx, y0), (inner, y0), (tx, y0), (tx, y0 + r), (tx, y1 - r), (tx, y1), (inner, y1), (bx, y1), (bx, y0)]
    codes = [Path.MOVETO, Path.LINETO, Path.CURVE3, Path.CURVE3, Path.LINETO, Path.CURVE3, Path.CURVE3, Path.LINETO,
             Path.CLOSEPOLY]
    to_axes = ax.transAxes.inverted()
    ax.add_patch(PathPatch(Path(to_axes.transform(vertices), codes), transform=ax.transAxes, facecolor=color,
                           edgecolor="none", clip_on=False, zorder=3))


def titles(fig, title, subtitle, left=0.02):
    fig.text(left, 0.975, title, fontsize=13, fontweight="bold", color=INK, va="top", ha="left")
    fig.text(left, 0.975 - 0.34 / fig.get_figheight(), subtitle, fontsize=9.5, color=INK_SECONDARY, va="top", ha="left")


def save(fig, directory, name):
    os.makedirs(os.path.join(directory, "figures"), exist_ok=True)
    for extension in ("png", "svg"):
        fig.savefig(os.path.join(directory, "figures", f"{name}.{extension}"), dpi=200)


def ranked_ratio_chart(plt, rows, title, subtitle, x_label, directory, name, log=True, x_ticks=None):
    """rows: [(label, ratio, note)], drawn top to bottom. Bars leave the 1x line."""
    import matplotlib.ticker as ticker
    row_height = 0.27
    fig = plt.figure(figsize=(8.6, 1.25 + row_height * len(rows)), dpi=100)
    top = 1 - 0.80 / fig.get_figheight()
    bottom = 0.52 / fig.get_figheight()
    ax = fig.add_axes([0.44, bottom, 0.46, top - bottom])
    bare_axes(ax)
    values = [r for _, r, _ in rows]
    low, high = min(values + [1.0]), max(values)
    if log:
        ax.set_xscale("log")
        ax.set_xlim(min(0.6, low / 1.25), high * 1.9)
    else:
        ax.set_xlim(0, high * 1.22)
    ax.set_ylim(len(rows) - 0.4, -0.6)
    if x_ticks:
        ticks = x_ticks
    elif log:
        ticks = [t for t in (0.5, 1, 2, 4, 8, 16, 32, 64) if ax.get_xlim()[0] <= t <= ax.get_xlim()[1]]
    else:
        step = next(s for s in (1, 2, 5, 10, 20, 50, 100) if high / s <= 6)
        ticks = list(range(0, int(high) + 1, step))
    ax.set_xticks(ticks)
    ax.xaxis.set_major_formatter(ticker.FuncFormatter(lambda v, _: f"{v:g}x"))
    ax.xaxis.set_minor_locator(ticker.NullLocator())
    ax.set_yticks([])
    for tick in ticks:
        ax.axvline(tick, color=GRID, linewidth=0.8, zorder=1)
    baseline = 1.0 if log else 0.0
    ax.axvline(baseline, color=AXIS, linewidth=1.0, zorder=2)
    ax.set_xlabel(x_label, fontsize=9, labelpad=6)
    fig.canvas.draw()
    for index, (label, value, note) in enumerate(rows):
        color = FASTER if value >= 1 else SLOWER
        rounded_bar(ax, baseline, value, index, 12, color)
        ax.text(-0.025, index, label, transform=ax.get_yaxis_transform(), ha="right", va="center", fontsize=9.5,
                color=INK)
        text = ratio(value) + (f"  {note}" if note else "")
        if value >= baseline:
            ax.annotate(text, (value, index), xytext=(6, 0), textcoords="offset points", ha="left", va="center",
                        fontsize=9, color=INK_SECONDARY)
        else:
            ax.annotate(text, (baseline, index), xytext=(6, 0), textcoords="offset points", ha="left", va="center",
                        fontsize=9, color=INK_SECONDARY)
    titles(fig, title, subtitle)
    save(fig, directory, name)
    plt.close(fig)


def density_chart(plt, cases, directory):
    """Time per edge against density for random graphs with a million vertices."""
    import matplotlib.ticker as ticker
    labels = [f"gnm_r{r}" for r in (2, 4, 8, 16, 32, 64)]
    labels = [label for label in labels if label in cases]
    if len(labels) < 3:
        return
    series = [("fkkt", "Filter-KKT"), ("kruskal_radix", "Kruskal, radix sort"),
              ("filter_kruskal", "Filter-Kruskal"), ("kruskal_std", "Kruskal, std::sort")]
    densities = [cases[label]["m"] / cases[label]["n"] for label in labels]
    fig = plt.figure(figsize=(8.6, 4.9), dpi=100)
    ax = fig.add_axes([0.085, 0.115, 0.70, 0.66])
    bare_axes(ax)
    ax.set_xscale("log", base=2)
    ax.set_yscale("log")
    ax.set_xlim(densities[0] / 1.15, densities[-1] * 1.15)
    ax.set_xticks(densities)
    ax.xaxis.set_major_formatter(ticker.FuncFormatter(lambda v, _: f"{v:g}"))
    ax.xaxis.set_minor_locator(ticker.NullLocator())
    y_ticks = [1, 2, 5, 10, 20, 50, 100]
    ax.set_ylim(1, 100)
    ax.set_yticks(y_ticks)
    ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda v, _: f"{v:g}"))
    ax.yaxis.set_minor_locator(ticker.NullLocator())
    for tick in y_ticks:
        ax.axhline(tick, color=GRID, linewidth=0.8, zorder=1)
    ax.axhline(1, color=AXIS, linewidth=1.0, zorder=2)
    ax.set_xlabel("edges per vertex (m / n)", fontsize=9, labelpad=6)
    ax.set_ylabel("nanoseconds per edge", fontsize=9, labelpad=6)
    handles = []
    for (algorithm, name), color in zip(series, SERIES):
        ys = [median_ms(cases[label]["times"][algorithm]) * 1e6 / cases[label]["m"] for label in labels]
        (line,) = ax.plot(densities, ys, color=color, linewidth=2, solid_capstyle="round", solid_joinstyle="round",
                          marker="o", markersize=7.5, markeredgecolor=SURFACE, markeredgewidth=1.6, zorder=4,
                          clip_on=False, label=name)
        handles.append(line)
        ax.annotate(f"{name}  {ys[-1]:.1f}", (densities[-1], ys[-1]), xytext=(9, 0), textcoords="offset points",
                    ha="left", va="center", fontsize=9, color=INK, annotation_clip=False)
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.075, 0.875), ncol=4, frameon=False, fontsize=9,
               handlelength=1.6, columnspacing=1.6, labelcolor=INK_SECONDARY)
    titles(fig, "Time per edge falls with density; the gap to sorting-based Kruskal widens",
           "Uniform random graphs, one million vertices, random 31-bit weights. Median of 7 runs, single thread, log scales.")
    save(fig, directory, "time_per_edge_by_density")
    plt.close(fig)


def write_figures(data, directory):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not available: skipping figures", file=sys.stderr)
        return
    setup(plt)
    short = {"kruskal_radix": "radix Kruskal", "filter_kruskal_radix": "Filter-Kruskal (radix)",
             "filter_kruskal": "Filter-Kruskal", "kruskal_std": "std::sort Kruskal", "prim": "Prim",
             "boruvka": "Boruvka"}
    if "families" in data:
        rows = []
        for label, case in data["families"].items():
            base = median_ms(case["times"]["fkkt"])
            others = {a: median_ms(s) for a, s in case["times"].items() if not a.startswith("fkkt")}
            best = min(others, key=lambda name: others[name])
            note = "" if best == "kruskal_radix" else f"vs {short.get(best, best)}"
            rows.append((case_name(label), others[best] / base, note))
        rows.sort(key=lambda row: -row[1])
        ranked_ratio_chart(
            plt, rows, "Filter-KKT against the fastest other implementation on each graph",
            "Time of the fastest tuned baseline (radix-sort Kruskal unless noted) divided by Filter-KKT's. "
            "One million vertices, single thread.",
            "speedup over the best baseline (log scale)", directory, "speedup_over_best_baseline",
            x_ticks=[0.5, 1, 2, 4])
        density_chart(plt, data["families"], directory)
    if "repo" in data:
        rows = []
        for label, case in data["repo"].items():
            base = median_ms(case["times"]["fkkt"])
            rows.append((f"{label}  (n = {count(case['n'])}, m = {count(case['m'])})",
                         median_ms(case["times"]["repo_kkt"]) / base, ""))
        rows.sort(key=lambda row: -row[1])
        ranked_ratio_chart(
            plt, rows, "Filter-KKT against this repository's original KKT",
            "Original KKT time divided by Filter-KKT time on the repository's certified fixtures. Single thread.",
            "speedup over the original KKT (log scale)", directory, "speedup_over_original_kkt",
            x_ticks=[1, 2, 4, 8, 16, 32, 64, 128])


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    directory = sys.argv[1]
    data = load(directory)
    if not data:
        sys.exit(f"no campaign CSV files in {directory}")
    write_summary_csv(data, directory)
    write_summary_md(data, directory)
    write_figures(data, directory)
    print(f"wrote summary.csv, summary.md and figures/ in {directory}")


if __name__ == "__main__":
    main()
