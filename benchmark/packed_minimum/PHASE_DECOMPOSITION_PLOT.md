# Phase-growth figure preparation

`plot_phase_decomposition.py` is outside the frozen experiment inventory. It has been prepared without importing it or rendering while Google measures. Root should run it only in the quiet window after the campaign, then inspect the PNG and SVG before publishing.

```sh
python3 -B benchmark/packed_minimum/plot_phase_decomposition.py \
  --input benchmark/results/packed-minimum-2026-10-16/phase-decomposition01 \
  --output benchmark/results/packed-minimum-2026-10-16/phase-decomposition-figures01
```

The chart shows packed first and reference alongside, with a shared vertical scale and all six family/graph-seed curves in each panel. Its fixed endpoints are 16,384 and 1,048,576 vertices. Bars split the change in mean elapsed ns/(n+m) into four-phase event volume, four-phase rate, and the remaining exclusive phases plus timer residual. Positive and negative terms stack on their respective sides of zero; diamonds and numeric labels show their net sum. Values or signed shares are never clipped.

The renderer checks the decomposition manifest hashes for totals.csv and decomposition.csv, complete matrices, graph dimensions, exact fingerprint joins, exact rational additivity, decimal consistency, and the sums of the four individual work/rate components. It exports all twelve plotted rows with exact rational values and signed shares to plot-values.csv. No native artifact hash sweep or new execution is performed.

PNG, editable-text SVG, plot CSV and a hash manifest are written to a new exclusive directory. The manifest records renderer/Python versions and marks the figures rendered but awaiting visual review. A failed or interrupted rendering does not create a successful plot manifest; use a new output directory for retry.

The figure is descriptive: event rates include changing operation mix and uncounted work, and edge count is only a scale for the mixed contraction phase. It does not attribute changes to hardware or prove asymptotic complexity. These are instrumented phase measurements, not an uninstrumented CPU-time decomposition. The chart does not invent independent repetitions or confidence intervals from the three calls inside each process.
