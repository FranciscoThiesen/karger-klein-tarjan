# Larger instances of the selected prefix baseline

The completed 1M–4M study shows rising time per input item, while recorded logical work per item changes little. It also shows substantial variation between ascending and descending runs of the same input. This is evidence about this capture, not an isolated explanation of the growth. Revision `031062b944b6d060b7549f2d1a0925c8343e5d20` is the selected **opt-in experimental prefix baseline**, not the public default; assertions remain enabled.

Here 1M, 2M and 4M mean exactly 1,048,576, 2,097,152 and 4,194,304 vertices. The normalization is **N=n+m**. Hierarchy and shuffled-weight hierarchy have m=32n; random graphs have m=16n. Thus the 4M inputs contain 134,217,728 or 67,108,864 edges respectively. The full-solver scope remains loop-free undirected inputs with distinct weights and unique edge IDs in the represented integer domain.

All 54 children completed: 18 work-instrumented processes and 36 plain processes, each with one checked warmup and three subsequent calls. Both graph seeds (G1=19000013, G2=19000043), both size orders, and sampling seed 3001 are retained. The timing summaries use the three plain calls in each process; neither warmups nor work-profile clocks enter them. Each curve uses fresh measurements at all three sizes, including 1M. There are 108 timed observations per clock, not 108 independent machine sessions.

The [driver](../../benchmark/larger_prefix/diagnostic.cpp) times tuple-to-`problem` conversion, KKT, and destruction of the temporary input. Graph generation, Kruskal and its independent certificate, returned-ID comparison, fingerprint checks, and destruction of the returned result are outside that boundary. Wall time and process-CPU time are separate measurements. Whole-child duration and sampled process-group RSS also include setup and validation; neither is the timed solver interval or a continuously measured memory peak.

All twelve wall-clock endpoint ratios are below. Each is `(median time/N at 4M) / (median time/N at 1M)`, using separate process medians. A value of one would mean proportional time growth.

| Family | Seed | Ascending | Descending |
|---|---|---:|---:|
| Hierarchy | G1 | 1.427456 | 1.407074 |
| Hierarchy | G2 | 2.000926 | 1.398860 |
| Shuffled weights | G1 | 1.254616 | 1.430759 |
| Shuffled weights | G2 | 1.560359 | 1.484079 |
| Random | G1 | 1.269344 | 1.416432 |
| Random | G2 | 1.558718 | 1.393527 |

Across all twelve curves, endpoint T/N rises **25.46–100.09% on the wall clock** and **25.44–99.87% on the CPU clock**. Every adjacent interval also rises: 5.92–86.31% wall and 6.20–87.12% CPU. The clocks agree on direction for all 24 endpoints and 48 adjacent results, though their magnitudes differ. The [complete exact endpoint and adjacent table](../../benchmark/results/larger-prefix-screen01/independent-audit01/SUMMARY.md) retains both clocks and every curve; the three observations per process do not establish confidence intervals.

The same hierarchy G2 input at 4M is particularly variable: its ascending process median is **44.24% higher in wall time and 43.44% higher in CPU time** than its descending process median. Their graph fingerprints match. Across the six 4M inputs, ascending/descending wall medians range from 0.893518 to 1.442403; the [complete order comparisons](../../benchmark/results/larger-prefix-screen01/independent-audit01/order-comparison-exact.csv) retain every size and both clocks. This is a difference between serial process executions, not proof that traversal order caused it.

The recorded operation volume changes far less. From 1M to 4M, work proxy/N increases **0.0291–0.3188%**, contraction edge visits/N increases **0.0172–0.0915%**, and LCA queries/N increases **0.0547–0.2314%** across the six family/seed inputs. LCA block-scan visits/N decreases **0.2846–0.5636%**. All 65 counters remain in the [1,170-row work table](../../benchmark/results/larger-prefix-screen01/analysis01/work_counters.csv); [exact normalized changes](../../benchmark/results/larger-prefix-screen01/independent-audit01/work-growth-exact.csv) include all three intervals and zero-denominator cases. These overlapping logical counters are not an instruction census. They show that the counted volume growth is small, without identifying why elapsed cost grew.

**A passing capture validates the declared execution, inputs and results; it does not establish a quiet machine.** Host quietness was not established, and root's contemporaneous observations include substantial host load and other activity. The [host-observation addendum](../../benchmark/results/larger-prefix-screen01/host-activity01/OBSERVATIONS.md) preserves those observations and their limits. This report does not attribute the variation to caches, scheduling, a source-level logarithm, or any other specific cause.

This three-size native study is **not a Google Benchmark fit** and makes no competitor-crossover claim. The prepared 13-size actual Google extension remains **withheld because of host variability**; no classification for that extended interval exists. Its source preparation does not constitute timing release.

The [declared protocol](../../benchmark/larger_prefix/PROTOCOL.md), [controller](../../benchmark/larger_prefix/run.py), [complete capture and receipts](../../benchmark/results/larger-prefix-screen01/capture01/capture.json), and [strict analysis](../../benchmark/results/larger-prefix-screen01/analysis01/analysis.json) bind the source, reused production objects and all raw calls. The [independent audit](../../benchmark/results/larger-prefix-screen01/independent-audit01/audit.json) checked all 216 raw calls and 14,490 exported cells. Its [copy receipt](../../benchmark/results/larger-prefix-screen01/independent-audit01/COPY_RECEIPT.json) preserves the original evidence byte-for-byte, including the harmless canonical-path preflight failure before the successful audit.

The complete curves below retain both clocks, graph seeds and traversal orders. Error bars are observed trial ranges, not confidence intervals. All three figures explicitly mark unverified host quietness.

![Time per input item at one to four million vertices](larger-figures02/time-per-input.png)

![Growth in normalized runtime at each doubling](larger-figures02/doubling-growth.png)

![Logical work and elapsed cost on the same normalized scale](larger-figures02/work-versus-time.png)

[Vector figures and exact data](larger-figures02/render.json) bind the [figure source](../../benchmark/larger_prefix_reporting/plot_larger.py). The original rendering remains archived; the second rendering changes only wording to identify the selected experimental implementation and unverified host quietness.
