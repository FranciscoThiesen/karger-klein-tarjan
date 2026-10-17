# One retired-counter figure

Source-only preparation of a three-panel scientific figure: instructions/N, cycles/instruction and cycles/N, with `N=n+m`. Each of the six family/seed curves is normalized to its own 16K case. All four input sizes and all 24 cases remain. Three family colors and two seed line/marker styles are consistent across panels. A shared linear y-scale includes every value and a reference at 1; x uses the four actual vertex counts on a base-2 log scale.

Only completed `kkt_prefix_rusage_arithmetic_v1` analysis is accepted. The plotter binds `analysis.json`, its reviewed analyzer source and exact `cases.csv` hash; it checks the complete matrix, actual N, two raw totals, all three coherent metrics and their normalized factor identity. It does not import a project module, reexecute native code or repeat the upstream native proof replay. The analysis's original input hashes remain in render metadata as a provenance trace, explicitly distinct from files rechecked by the plotter.

Root's prospective command after strict capture validation and completed arithmetic:

```sh
python3 -B /private/tmp/kkt-prefix-rusage-plot-prep/plot.py --analysis /private/tmp/kkt-prefix-rusage-analysis01/analysis.json --output /private/tmp/kkt-prefix-rusage-figures01
```

The exclusive directory contains one PNG, SVG and PDF, all 72 plotted values in `plot-data.csv` with exact Fraction values/baselines/ratios, and `render.json` with source/input/output hashes and Matplotlib version. Successful rendering is explicitly pending root visual QA. Failure retains partial output. No image was rendered or actual capture read during source preparation.

Summaries use `sum(I)/(2N)`, `sum(C)/sum(I)` and `sum(C)/(2N)` from the two measured calls. They are coherent means and a ratio of totals, not medians of per-call ratios. Their normalized factor identity is exact. The 24 warmups stay in upstream raw/arithmetic exports and are excluded from the figure. No observed ranges or uncertainty bands are drawn; the complete per-call data and repeat variation remain upstream.

The figure explicitly identifies selected experimental prefix KKT, assertions enabled, Apple M3 Max and unverified host quietness. Task-wide counters include user/kernel work and boundary overhead; nothing is subtracted. G1 is the ascending-size seed and G2 the descending-size seed, so seed and order are confounded. The two calls share a process. No confidence interval, complexity fit, cache/frequency interpretation or performance-release claim is made. Root must inspect the full-resolution legend, all tick labels, all plotted extrema and the four footer lines.
