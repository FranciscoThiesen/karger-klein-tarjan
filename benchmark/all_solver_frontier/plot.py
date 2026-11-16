#!/usr/bin/env python3
"""Create static SVG/PNG figures from one validated frontier analysis.

No native code is executed. Discovery and confirmation remain separate. Every
heatmap cell uses the worst paired median across controls AND seed/campaign
strata; absolute-time bars retain the full observed range of the selected case.
"""

import argparse
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import platform
import sys


NAMES = {
    "kkt": "KKT",
    "kruskal": "Kruskal",
    "prim": "Prim",
    "boruvka": "Original Borůvka",
    "compacting_boruvka": "Deduplicating Borůvka",
    "retained_packed": "Retained-edge Borůvka · packed",
    "retained_composed": "Retained-edge Borůvka · composed",
    "retained_fused": "Retained-edge Borůvka · fused",
}
FAMILIES = {"leaf_distance4": "Ordered core weights", "leaf_shuffled4": "Shuffled core weights"}
CASE_FIELDS = ("family", "n", "m", "density", "mode")
BLUE, RUST, INK, MUTED = "#2C5E8B", "#AC593F", "#263543", "#62717D"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def number(record):
    value = float(Fraction(record["numerator"], record["denominator"]))
    require(math.isfinite(value) and math.isclose(value, record["value"], rel_tol=1e-12, abs_tol=1e-15),
            "analysis rational and display value differ")
    return value


def same_case(a, b):
    return all(a[name] == b[name] for name in CASE_FIELDS)


def strata_for(analysis, case):
    result = [row for row in analysis["strata"] if same_case(row["key"], case["key"])]
    require(bool(result), "case has no strata")
    return result


def worst_ratio(analysis, case, clock):
    return max(number(stratum["comparisons"][baseline][clock]["median"])
               for stratum in strata_for(analysis, case) for baseline in analysis["baselines"])


def save(fig, stem, output, files, plt):
    for suffix in ("svg", "png"):
        path = output / (stem + "." + suffix)
        metadata = {"Date": None} if suffix == "svg" else {"Software": "KKT frontier plot.py"}
        fig.savefig(path, dpi=180, facecolor="white", bbox_inches="tight", metadata=metadata)
        files.append({"path": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    plt.close(fig)


def heatmaps(analysis, output, files, plt, np, colors):
    for mode in sorted({case["key"]["mode"] for case in analysis["cases"]}):
        cases = [case for case in analysis["cases"] if case["key"]["mode"] == mode]
        rows = sorted({(case["key"]["family"], case["key"]["density"]) for case in cases})
        sizes = sorted({case["key"]["n"] for case in cases})
        x = np.log2(np.asarray(sizes, dtype=float))
        if len(x) == 1:
            edges = np.array([x[0] - .5, x[0] + .5])
        else:
            edges = np.r_[x[0] - (x[1] - x[0]) / 2, (x[:-1] + x[1:]) / 2,
                          x[-1] + (x[-1] - x[-2]) / 2]
        matrices = []
        for clock in ("wall_ns", "cpu_ns"):
            matrix = np.full((len(rows), len(sizes)), np.nan)
            for case in cases:
                key = case["key"]
                matrix[rows.index((key["family"], key["density"])), sizes.index(key["n"])] = \
                    worst_ratio(analysis, case, clock)
            matrices.append(matrix)
        require(all(np.nanmin(matrix) > 0 for matrix in matrices), "nonpositive ratio")
        extent = max(.25, max(float(np.nanmax(np.abs(np.log2(matrix)))) for matrix in matrices))
        cmap = colors.LinearSegmentedColormap.from_list("kkt_ratio", [BLUE, "#F7F6F2", RUST])
        cmap.set_bad("#ECEFF1")
        norm = colors.Normalize(vmin=-extent, vmax=extent)
        vertical = len(sizes) > 5
        if vertical:
            fig, axes = plt.subplots(2, 1, figsize=(max(14, 3.7 + 1.05 * len(sizes)),
                                                   2.8 + 1.2 * len(rows)), sharex=True, sharey=True)
        else:
            fig, axes = plt.subplots(1, 2, figsize=(14, max(5.6, 2.1 + .56 * len(rows))), sharey=True)
        for axis, matrix, title in zip(axes, matrices, ("Wall time", "Process CPU time")):
            mesh = axis.pcolormesh(edges, np.arange(len(rows) + 1), np.log2(matrix), cmap=cmap,
                                   norm=norm, edgecolors="white", linewidth=2)
            for row in range(len(rows)):
                for column in range(len(sizes)):
                    value = matrix[row, column]
                    if np.isnan(value):
                        axis.text(x[column], row + .5, "—", ha="center", va="center",
                                  color=MUTED, fontsize=12)
                    else:
                        color = "white" if abs(math.log2(value)) > extent * .65 else INK
                        axis.text(x[column], row + .5, f"{value:.3f}", ha="center", va="center",
                                  color=color, fontsize=12, fontweight="semibold")
            axis.set_xticks(x, [f"{size:,}" for size in sizes])
            axis.set_yticks(np.arange(len(rows)) + .5,
                           [f"{FAMILIES.get(family, family)} · density {density}" for family, density in rows])
            axis.set_ylim(len(rows), 0)
            if not vertical or axis is axes[-1]:
                axis.set_xlabel("Vertices · logarithmic spacing", labelpad=9)
            axis.set_title(title, loc="left", fontweight="semibold", pad=12)
            axis.tick_params(axis="both", length=0, pad=7)
            for spine in axis.spines.values():
                spine.set_visible(False)
        if vertical:
            fig.subplots_adjust(left=.245, right=.91, top=.81, bottom=.20, hspace=.24)
            cax = fig.add_axes([.94, .29, .012, .40])
        else:
            fig.subplots_adjust(left=.24, right=.89, top=.76, bottom=.34, wspace=.12)
            cax = fig.add_axes([.915, .35, .014, .40])
        cb = fig.colorbar(mesh, cax=cax)
        ticks = np.linspace(-extent, extent, 5)
        cb.set_ticks(ticks, labels=[f"{2**tick:.2f}" for tick in ticks])
        cb.set_label("KKT / control", labelpad=9)
        cb.outline.set_visible(False)
        fig.text(.04, .94, "KKT against every control", fontsize=21, fontweight="semibold", color=INK)
        fig.text(.04, .87, "Worst paired median ratio across seven controls and every seed/campaign stratum",
                 fontsize=11, color=MUTED)
        fig.text(.04, .12, "Blue: KKT is faster.  1.000: parity.  Rust: at least one control is faster.\n"
                 "All measured cases and repetitions retained. Grey: not measured. Logarithmic colour scale.",
                 fontsize=9, color=MUTED, linespacing=1.5)
        fig.text(.04, .035, f"{analysis['study_phase'].capitalize()} · {mode} · build {analysis['build_id'][:12]}"
                 " · Synthetic connected graphs; no extrapolation", fontsize=8, color=MUTED)
        save(fig, "worst_control_" + mode, output, files, plt)


def crossover(discovery, confirmation, output, files, plt, np, mobile=False):
    """Connect measured discovery points; confirmation remains visibly separate."""
    from matplotlib.lines import Line2D
    require(discovery["study_phase"] == "discovery" and confirmation["study_phase"] == "confirmation",
            "crossover requires discovery input plus confirmation input")
    require(discovery["build_id"] == confirmation["build_id"] and
            discovery["config_id"] == confirmation["config_id"], "crossover build/config mismatch")
    modes = sorted({case["key"]["mode"] for case in discovery["cases"]} &
                   {case["key"]["mode"] for case in confirmation["cases"]})
    styles = {16: ("-", "o"), 24: ("--", "s"), 32: (":", "^")}
    for mode in modes:
        families = sorted({case["key"]["family"] for case in discovery["cases"] if case["key"]["mode"] == mode})
        if mobile:
            fig, axes = plt.subplots(len(families), 1, figsize=(7, 12), squeeze=False,
                                     sharey=True, sharex=True)
            axes = axes[:, 0]
        else:
            fig, axes = plt.subplots(1, len(families), figsize=(14, 7.2), squeeze=False, sharey=True, sharex=True)
            axes = axes[0]
        densities = sorted({case["key"]["density"] for case in discovery["cases"] if case["key"]["mode"] == mode})
        all_ratios = []
        all_sizes = set()
        for axis, family in zip(axes, families):
            sizes = set()
            for density in densities:
                cases = sorted([case for case in discovery["cases"] if case["key"]["family"] == family and
                                case["key"]["density"] == density and case["key"]["mode"] == mode],
                               key=lambda case: case["key"]["n"])
                if not cases:
                    continue
                x = [case["key"]["n"] for case in cases]
                y = [max(worst_ratio(discovery, case, clock) for clock in ("wall_ns", "cpu_ns")) for case in cases]
                linestyle, marker = styles.get(density, ("-.", "D"))
                axis.plot(x, y, color="#82919B", linestyle=linestyle, linewidth=1.2, zorder=2)
                for n, ratio in zip(x, y):
                    axis.scatter(n, ratio, marker=marker, s=42, color=BLUE if ratio < 1 else RUST,
                                 edgecolor="white", linewidth=.6, zorder=3)
                sizes.update(x)
                all_ratios.extend(y)
            for case in confirmation["cases"]:
                key = case["key"]
                if key["family"] != family or key["mode"] != mode:
                    continue
                _, marker = styles.get(key["density"], ("-.", "D"))
                # Each held-out graph/sampler stratum remains a separate point.
                for stratum in strata_for(confirmation, case):
                    ratio = max(number(stratum["comparisons"][baseline][clock]["median"])
                                for baseline in confirmation["baselines"] for clock in ("wall_ns", "cpu_ns"))
                    axis.scatter(key["n"], ratio, marker=marker, s=100, facecolors="none",
                                 edgecolors=BLUE if ratio < 1 else RUST, linewidths=1.7, zorder=4)
                    all_ratios.append(ratio)
                sizes.add(key["n"])
            axis.axhline(1, color=INK, linewidth=1.1, zorder=1)
            axis.set_xscale("log", base=2)
            axis.set_yscale("log", base=2)
            ordered_sizes = sorted(sizes)
            # Every point remains plotted; at most six full-size labels avoid overlap.
            ticks = ordered_sizes if len(ordered_sizes) <= 6 else ordered_sizes[::2] + [ordered_sizes[-1]]
            ticks = sorted(set(ticks))
            axis.set_xticks(ticks, [f"{size:,}" for size in ticks], rotation=30, ha="right")
            axis.set_title(FAMILIES.get(family, family), loc="left", fontweight="semibold", pad=12)
            if not mobile or axis is axes[-1]:
                axis.set_xlabel("Vertices · logarithmic scale", labelpad=8)
            axis.spines[["top", "right"]].set_visible(False)
            axis.spines[["left", "bottom"]].set_color("#CCD4D9")
            axis.grid(axis="y", color="#E8EBED", linewidth=.7)
            all_sizes.update(sizes)
        low, high = min(all_ratios) / 1.12, max(all_ratios) * 1.12
        ticks = [value for value in (.5, .6, .75, 1, 1.25, 1.5, 2, 3, 4, 6, 8, 12, 16) if low <= value <= high]
        shared_sizes = sorted(all_sizes)
        shared_ticks = shared_sizes if len(shared_sizes) <= 6 else sorted(set(shared_sizes[::2] + [shared_sizes[-1]]))
        for axis in axes:
            axis.set_xlim(shared_sizes[0] / 1.3, shared_sizes[-1] * 1.3)
            axis.set_xticks(shared_ticks, [f"{size:,}" for size in shared_ticks], rotation=30, ha="right")
            axis.set_ylim(low, high)
            axis.set_yticks(ticks, [f"{value:g}" for value in ticks])
            axis.axhspan(low, 1, color=BLUE, alpha=.035, zorder=0)
            axis.axhspan(1, high, color=RUST, alpha=.035, zorder=0)
        if mobile:
            for axis in axes:
                axis.set_ylabel("Worst KKT / control", labelpad=9)
        else:
            axes[0].set_ylabel("Worst KKT / control paired median ratio", labelpad=10)
        legend = [Line2D([0], [0], color="#82919B", linestyle=styles.get(d, ("-.", "D"))[0],
                         marker=styles.get(d, ("-.", "D"))[1], markersize=4, label=f"Density {d}") for d in densities]
        legend += [Line2D([0], [0], color="none", marker="o", markerfacecolor=BLUE, markeredgecolor=BLUE,
                          label="Discovery · filled"),
                   Line2D([0], [0], color="none", marker="o", markerfacecolor="none", markeredgecolor=BLUE,
                          markeredgewidth=1.5, markersize=8, label="Confirmation · hollow")]
        if mobile:
            fig.legend(handles=legend[:-2], loc="upper left", bbox_to_anchor=(.06, .855), ncol=len(densities),
                       frameon=False, handlelength=1.9, columnspacing=1.4, fontsize=10)
            fig.legend(handles=legend[-2:], loc="upper left", bbox_to_anchor=(.06, .819), ncol=2,
                       frameon=False, handlelength=1.6, columnspacing=1.5, fontsize=10)
            fig.subplots_adjust(left=.14, right=.97, top=.735, bottom=.24, hspace=.37)
            fig.text(.06, .958, "A crossover that survives\nfresh inputs", fontsize=20, color=INK,
                     fontweight="semibold", linespacing=1.15)
            fig.text(.06, .886, "Worst paired median over seven controls and both clocks.\n"
                     "Below 1: KKT wins every comparison.", fontsize=10.5, color=MUTED, linespacing=1.5)
            fig.text(.06, .068, "Lines connect measured discovery points only. Hollow markers\n"
                     "show each fresh graph/sampler stratum. Discovery includes a\n"
                     "follow-up size search; confirmation keeps the selected loss\n"
                     "and wins. No fitted crossover or extrapolation.\n"
                     "Synthetic connected graphs; full ranges in the raw analysis.",
                     fontsize=9.5, color=MUTED, linespacing=1.5)
            fig.text(.06, .035, f"{mode} · build {discovery['build_id'][:12]}", fontsize=9, color=MUTED)
        else:
            fig.legend(handles=legend, loc="upper left", bbox_to_anchor=(.04, .81), ncol=len(legend),
                       frameon=False, handlelength=2.3, columnspacing=1.6)
            fig.subplots_adjust(left=.09, right=.97, top=.69, bottom=.31, wspace=.13)
            fig.text(.04, .96, "A crossover that survives fresh inputs", fontsize=21, color=INK, fontweight="semibold")
            fig.text(.04, .895, "Every point takes the worst paired median over seven controls and both clocks; below 1 wins all comparisons.",
                     fontsize=10.5, color=MUTED)
            fig.text(.04, .10, "Lines connect measured discovery points only. Hollow markers show each fresh graph/sampler stratum.\n"
                     "Discovery includes a follow-up size search; confirmation keeps the selected loss and wins. No fitted crossover or extrapolation.",
                     fontsize=9, color=MUTED, linespacing=1.5)
            fig.text(.04, .025, f"{mode} · build {discovery['build_id'][:12]} · Synthetic connected graphs · Full ranges remain in the raw analysis",
                     fontsize=8, color=MUTED)
        save(fig, "crossover_" + mode + ("_mobile" if mobile else ""), output, files, plt)


def time_bars(analysis, case, output, files, plt, np, mobile=False):
    import statistics
    strata = strata_for(analysis, case)
    values = {algorithm: {clock: [number(value) for stratum in strata
                                  for value in stratum["solvers"][algorithm][clock]["values"]]
                          for clock in ("wall_ns", "cpu_ns")}
              for algorithm in analysis["algorithms"]}
    ordering = sorted(analysis["algorithms"], key=lambda a: statistics.median(values[a]["wall_ns"]))
    largest = max(max(values[a][clock]) for a in ordering for clock in ("wall_ns", "cpu_ns"))
    scale, unit = (1e6, "ms") if largest < 3e9 else (1e9, "s")
    if mobile:
        fig, axes = plt.subplots(2, 1, figsize=(7, 12), sharey=True, sharex=True)
    else:
        fig, axes = plt.subplots(1, 2, figsize=(14, 7.5), sharey=True)
    y = np.arange(len(ordering))
    kkt_color = BLUE if case["every_stratum_paired_median_lead"] else RUST
    for axis, clock, title in zip(axes, ("wall_ns", "cpu_ns"), ("Wall time", "Process CPU time")):
        medians = [statistics.median(values[a][clock]) / scale for a in ordering]
        lo = [median - min(values[a][clock]) / scale for a, median in zip(ordering, medians)]
        hi = [max(values[a][clock]) / scale - median for a, median in zip(ordering, medians)]
        axis.barh(y, medians, height=.59,
                  color=[kkt_color if a == "kkt" else "#B5BEC5" for a in ordering])
        axis.errorbar(medians, y, xerr=[lo, hi], fmt="none", ecolor="#455560", capsize=3, linewidth=1)
        end = max(median + spread for median, spread in zip(medians, hi))
        for i, median in enumerate(medians):
            label = f"{median:,.0f}" if median >= 100 else f"{median:.1f}" if median >= 10 else f"{median:.2f}"
            axis.text(median + hi[i] + end * .025, i, label, va="center", fontsize=10,
                      color=INK, fontweight="semibold" if ordering[i] == "kkt" else "normal")
        if mobile:
            mobile_names = {**NAMES, "boruvka": "Original\nBorůvka", "compacting_boruvka": "Deduplicating\nBorůvka",
                            **{a: NAMES[a].replace(" Borůvka · ", "\nBorůvka · ")
                               for a in ("retained_packed", "retained_composed", "retained_fused")}}
            axis.set_yticks(y, [mobile_names[a] for a in ordering])
        else:
            axis.set_yticks(y, [NAMES[a] for a in ordering])
        axis.set_xlim(0, end * 1.22)
        axis.set_ylim(len(ordering) - .5, -.6)
        if not mobile or axis is axes[-1]:
            axis.set_xlabel(f"Time per solve ({unit}) · lower is better", labelpad=9)
        axis.set_title(title, loc="left", pad=10, fontweight="semibold")
        axis.spines[["top", "right", "left"]].set_visible(False)
        axis.spines["bottom"].set_color("#D2D9DE")
        axis.tick_params(axis="y", length=0, pad=8)
        axis.grid(axis="x", color="#E4E8EB", linewidth=.7)
        axis.set_axisbelow(True)
    key = case["key"]
    count = len(values["kkt"]["wall_ns"])
    if mobile:
        fig.subplots_adjust(left=.30, right=.96, top=.82, bottom=.25, hspace=.23)
        fig.text(.05, .96, "The complete comparison", fontsize=20, color=INK, fontweight="semibold")
        fig.text(.05, .901, f"{FAMILIES.get(key['family'], key['family'])}\n"
                 f"{key['n']:,} vertices · {key['m']:,} edges", fontsize=11, color=MUTED, linespacing=1.5)
        fig.text(.05, .088, f"Bars: pooled medians of {count} timed calls per solver across\n"
                 f"{len(strata)} seed/campaign strata. Whiskers: full observed ranges.\n"
                 "Each stratum uses the same graph for all eight solvers.\n"
                 "Native output payloads differ; returned-output destruction\n"
                 "is outside timing. Paired win decisions are reported\n"
                 "separately from these absolute-time medians.",
                 fontsize=9.5, color=MUTED, linespacing=1.5)
        fig.text(.05, .035, f"{analysis['study_phase'].capitalize()} · {key['mode']} · build {analysis['build_id'][:12]}",
                 fontsize=9, color=MUTED)
    else:
        fig.subplots_adjust(left=.26, right=.96, top=.75, bottom=.28, wspace=.13)
        fig.text(.04, .94, "The complete comparison", fontsize=21, color=INK, fontweight="semibold")
        fig.text(.04, .875, f"{FAMILIES.get(key['family'], key['family'])} · {key['n']:,} vertices · "
                 f"{key['m']:,} edges", fontsize=12, color=MUTED)
        fig.text(.04, .12, f"Bars: pooled medians of {count} timed calls per solver across {len(strata)} "
                 "seed/campaign strata. Whiskers: full observed ranges.\n"
                 "Each stratum uses the same graph for all eight solvers; native output payloads differ. "
                 "Returned-output destruction is outside timing.", fontsize=9, color=MUTED, linespacing=1.5)
        fig.text(.04, .035, f"{analysis['study_phase'].capitalize()} · {key['mode']} · build {analysis['build_id'][:12]}"
                 " · Paired win decisions are reported separately from these absolute-time medians.",
                 fontsize=8, color=MUTED)
    stem = f"all_solvers_{key['family']}_n{key['n']}_d{key['density']}_{key['mode']}"
    save(fig, stem + ("_mobile" if mobile else ""), output, files, plt)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("analysis", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--confirmation", type=Path, help="separate confirmation analysis for crossover overlay")
    parser.add_argument("--case", action="append", default=[], metavar="FAMILY:N:DENSITY",
                        help="absolute-time cases; default is best worst-control case per mode")
    parser.add_argument("--mobile-crossover", action="store_true", help="also create a stacked crossover figure")
    parser.add_argument("--mobile-case", action="append", default=[], metavar="FAMILY:N:DENSITY",
                        help="also create a stacked version of a selected absolute-time case")
    args = parser.parse_args()
    raw = args.analysis.read_bytes()
    analysis = json.loads(raw)
    require(analysis.get("schema") == "kkt_all_solver_frontier_analysis_v1" and
            analysis.get("validation") == "pass", "requires validated frontier analysis")
    require(analysis.get("study_phase") in ("discovery", "confirmation"), "unknown study phase")
    require(set(analysis["algorithms"]) == set(NAMES) and len(analysis["algorithms"]) == 8,
            "requires all eight algorithms")
    require(set(analysis["baselines"]) == set(NAMES) - {"kkt"}, "incorrect controls")
    confirmation = None
    confirmation_raw = None
    if args.confirmation:
        confirmation_raw = args.confirmation.read_bytes()
        confirmation = json.loads(confirmation_raw)
        require(confirmation.get("schema") == "kkt_all_solver_frontier_analysis_v1" and
                confirmation.get("validation") == "pass", "requires validated confirmation analysis")
    require(not args.mobile_crossover or confirmation is not None, "--mobile-crossover requires --confirmation")
    selected = []
    if args.case:
        for selector in args.case:
            parts = selector.split(":")
            require(len(parts) == 3, "case must be FAMILY:N:DENSITY")
            family, n, density = parts[0], int(parts[1]), int(parts[2])
            matches = [case for case in analysis["cases"] if case["key"]["family"] == family and
                       case["key"]["n"] == n and case["key"]["density"] == density]
            require(bool(matches), f"case not found: {selector}")
            selected.extend(matches)
    else:
        for mode in sorted({case["key"]["mode"] for case in analysis["cases"]}):
            candidates = [case for case in analysis["cases"] if case["key"]["mode"] == mode]
            selected.append(min(candidates, key=lambda case: max(worst_ratio(analysis, case, clock)
                                      for clock in ("wall_ns", "cpu_ns"))))
    selected_selectors = {f"{case['key']['family']}:{case['key']['n']}:{case['key']['density']}" for case in selected}
    require(set(args.mobile_case) <= selected_selectors, "--mobile-case must select an absolute-time case already requested")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import colors
    import numpy as np
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": INK,
                         "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": INK,
                         "svg.fonttype": "none", "svg.hashsalt": "kkt-all-solver-frontier-v1"})
    args.output.mkdir(parents=True, exist_ok=True)
    files = []
    heatmaps(analysis, args.output, files, plt, np, colors)
    if confirmation is not None:
        crossover(analysis, confirmation, args.output, files, plt, np)
        if args.mobile_crossover:
            with plt.rc_context({"font.size": 11}):
                crossover(analysis, confirmation, args.output, files, plt, np, mobile=True)
    seen = set()
    for case in selected:
        identity = tuple(case["key"][name] for name in CASE_FIELDS)
        if identity not in seen:
            time_bars(analysis, case, args.output, files, plt, np)
            key = case["key"]
            if f"{key['family']}:{key['n']}:{key['density']}" in args.mobile_case:
                with plt.rc_context({"font.size": 11}):
                    time_bars(analysis, case, args.output, files, plt, np, mobile=True)
            seen.add(identity)
    receipt = {"schema": "kkt_frontier_static_figures_v1", "status": "generated_pending_visual_review",
               "analysis_sha256": hashlib.sha256(raw).hexdigest(),
               "confirmation_analysis_sha256": hashlib.sha256(confirmation_raw).hexdigest() if confirmation_raw else None,
               "plotter_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               "python": platform.python_version(), "matplotlib": matplotlib.__version__,
               "phase": analysis["study_phase"], "build_id": analysis["build_id"],
               "bar_selection": args.case or ["smallest worst-control ratio per mode"],
               "mobile_crossover": args.mobile_crossover, "mobile_bar_selection": args.mobile_case,
               "selected_cases": [case["key"] for case in selected], "files": files}
    (args.output / "FIGURES.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps({"status": receipt["status"], "files": len(files), "output": str(args.output)}))


if __name__ == "__main__":
    try:
        main()
    except (KeyError, ValueError, OSError) as error:
        print(f"plot rejected: {error}", file=sys.stderr)
        sys.exit(1)
