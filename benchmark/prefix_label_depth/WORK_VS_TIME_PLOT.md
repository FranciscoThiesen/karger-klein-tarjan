# Counted work versus measured solver time

Prepared source only. No imports, tests, native work, actual Google analysis, or rendering were performed for this package. The current Google campaign must finish and its strict analysis/adjacent reports must pass before root executes this plotter.

The single PNG/SVG figure has three family rows and two native-clock columns. Each panel retains four prefix timing lines (two graph seeds, both ascending and descending process curves) and two separately labeled neutral work-proxy lines. All 11 sizes from 1K to 1M remain, including small-size anomalies. Every line is divided by its own rate at 16K; its underlying rate is measured nanoseconds/(n+m) or logical events/(n+m). Both clock panels in a family share a linear y scale starting at zero and extending above every plotted value. There are no bands, confidence intervals, new fits, selected endpoints, or pooled seed/order medians.

Timing points are medians of six timed calls nested in three callbacks within each separate process curve. The work capture has one warmup and one timed call with identical counters, not two independent work samples. Its two seed series are repeated across clock columns solely for comparison. The logical proxy overlaps event types and is neither instructions nor bytes. The picture can show differing finite-range rates; it cannot establish asymptotic complexity or identify hardware causes.

The plotter reuses the existing installed `plot_google.load` strict loader and independent arithmetic checker unchanged. Consequently all three completed Google records are explicit inputs: capture, analysis, and adjacent-growth analysis. It requires the complete 24-curve/2,376-row two-policy archive and complete 528-row native-time table before selecting the 264 prefix timing positions. It does not consume any currently running or partial capture during preparation. The fixed source hashes are pinned in the plotter; a future source change requires a separately reviewed update, not a silent bypass.

The second input is the exact completed small full-work scaling audit manifest at `/tmp/kkt-prefix-full-work-scaling/manifest.json` (SHA-256 `4fe3627476f7ba3196758530350876c893336289c2ca83422f624b595bbff49b`). The plotter rechecks that audit's small input/output hashes, validates its full 1,452-point matrix and exact count/N fractions, then joins every Google graph to work by family, seed, n, m, N, input fingerprint, and topology fingerprint. The existing Google proof must bind that same full-work capture and native build. This addition does not supply a new work ownership/correctness verifier: root already completed the strict work gate, which the existing Google loader also replays. All 396 plotted rows are exported, including exact rational normalization and source hashes.

Run only after the serial timing campaign, using the chosen complete artifact paths and a new output directory:

```sh
python3 /tmp/kkt-work-vs-time-plot-prep/plot_work_vs_time.py \
  --google-capture COMPLETE_GOOGLE_CAPTURE_JSON \
  --google-analysis COMPLETE_GOOGLE_ANALYSIS_JSON \
  --google-adjacent COMPLETE_ADJACENT_ANALYSIS_JSON \
  --work-manifest /tmp/kkt-prefix-full-work-scaling/manifest.json \
  --output NEW_EXCLUSIVE_OUTPUT_DIRECTORY
```

The output is `plotted-rows.csv`, `work-vs-time.png`, `work-vs-time.svg`, and `figure.json` with input/output SHA-256 bindings and retained failure status if necessary. Matplotlib loads only for explicit rendering. The reused Google verification recomputes the existing library fit arithmetic as part of strict archive validation; this figure does not add, select, or display a new timing model. Root must inspect the PNG for cropping, label legibility, all extrema, and legend/footnote layout; a successful render leaves visual QA marked pending until that inspection is archived.
