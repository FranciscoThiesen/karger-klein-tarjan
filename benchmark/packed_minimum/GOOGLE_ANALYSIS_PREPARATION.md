# Independent actual-Google arithmetic and report

`plot_results.google_tables` already retains all 24 actual model/RMS/coefficient rows, native and library median/range points and both native ratio definitions for all 132 input/order positions. It is sufficient for the figures. Its x-axis is explicitly vertices n, while timing normalization and fitted basis use N=n+m; that labeling is intentional. Existing rendered artifacts remain unchanged.

`analyze_google.py` adds a read-only independent arithmetic path. It imports `google.load` for the strict provenance/trace contract, separately decodes the original CSV, reconstructs exact fractional native ratios and callback means, validates all 24 actual library model choices and coefficients directly from library callback observations, and exports every loss. It does not import the plot or earlier arithmetic implementation. Its optional `--plot-tables` compares every numerical figure-table entry with this separate reconstruction.

The expected output is 1,584 native clock-pair rows, 264 case/clock summaries, 528 native time points, 1,584 native callback-mean rows, 24 actual model-choice rows, 12 coefficient comparisons, 528 library points, 792 four-clock callback observation rows and 144 independent CPU model checks. There are 2,376 native raw records including 792 warmups. Keep all 66 unique family/size/graph identities, each observed in both orders = 132 positions; each position has 6 timed calls per policy. N=n+m is explicit alongside n and m. Coefficients are compared only when selected models match.

Native elapsed and CPU remain separate from library manual and CPU. The manual callback mean joins the two native elapsed calls; library CPU includes its own timing boundary and is not silently substituted for native CPU. The actual Google label remains the reported label; independently reconstructed fits check arithmetic, they do not replace it.

No bootstrap is added. The six calls are clustered within three callbacks and one process curve per policy/order. Opposite size orders reuse the same generated graphs, and only two graph seeds/one sampling seed are represented. Treating these calls as independent population draws would give overly confident intervals. Report full observed ranges, both order-specific curves, both graph seeds, process-level caveats and all losses instead. This adds no performance gate.

Prepared tests cover exact matrix sizes, actual labels, separate clock channels, distinct ratio medians, retained losses, missing/duplicate input, N/fingerprint errors and corrupted library claims. Run the small synthetic suite only after the active performance campaign is quiet; preparation is not a test-pass claim.

```sh
python3 benchmark/packed_minimum/test_analyze_google.py
python3 benchmark/packed_minimum/analyze_google.py --capture benchmark/results/packed-minimum-2026-10-16/google01/capture.json --output benchmark/results/packed-minimum-2026-10-16/google-analysis01
```

If completed Google plot tables exist, add `--plot-tables PATH`. All output directories are exclusive. No historical timing is pooled and no graph family, loss or raw record is removed.
