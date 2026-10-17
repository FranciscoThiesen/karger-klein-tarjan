# Fixed descriptive fitting specification

This is an offline stdlib calculation over the completed original selected-prefix V6 capture, revision 031062b944b6d060b7549f2d1a0925c8343e5d20. It launches no benchmark, imports no experiment controller and does not produce a new Google Benchmark runtime result.

The exact primary source is the local hash-bound `src/complexity.cc` from Google Benchmark v1.5.2, commit `73d4d5e8d6d449fc8663765a42aa8aeeee844489`, SHA-256 `4ed74169a0db8eed8948448e9f70ce0d60cfa832db4f0afc7bdf6ed448d72b09`. The latest completed prefix Google analysis binds that source, the original library build and linked archive, and the newer two-policy Google build links that same archive. The script verifies these specific joins, without replaying the native gate or all historical dependencies. Primary source URL: https://github.com/google/benchmark/blob/73d4d5e8d6d449fc8663765a42aa8aeeee844489/src/complexity.cc .

For each model basis g and observed total y, with N=n+m:

    coefficient = sum(y*g(N)) / sum(g(N)^2)
    SSE         = sum((y - coefficient*g(N))^2)
    RMS         = sqrt(SSE / observation_count) / mean(y)

There is no intercept. Every observation has unit weight. The code minimizes **absolute squared residuals**, despite a misleading source comment about relative error; dividing RMS by mean(y) afterward is not relative-residual fitting. Large absolute totals naturally exert more influence. RMS percentages are 100 times the dimensionless RMS. Coefficients have the metric's original units (instructions, cycles, CPU nanoseconds or wall nanoseconds) divided by the model basis.

The complete fixed menu and tie order are `(1), lgN, N, NlgN, N^2, N^3`. The log expression is the source's `1.44269504088896340736 * log(N)`, with multiplication by N before log for NlgN. The incumbent changes only on strictly smaller RMS. The original library selects its model on library CPU values and then evaluates real time with that selected model. Here each metric has its own descriptive minimum; these selections must not be called actual library BigO outputs. Python doubles and libm expressions reproduce the formula, not a claim of bitwise equivalence to a new C++ execution.

Before inspecting new fit outcomes, the following were fixed and communicated to root:

- All six family/graph-seed curves separately, with seed 19000013 ascending and seed 19000043 descending. Seed and size order are confounded in this counter capture.
- All four observed sizes 1K, 16K, 256K, 1M, and the specifically requested 16K, 256K, 1M interval. No range chosen by fit score.
- Instructions, cycles, original process-CPU nanoseconds and original steady-wall nanoseconds, with identical observations, N and weighting for all metrics.
- Both equal-weight measured-call fits (8 or 6 points) and equal-weight per-size two-call means (4 or 3 points). No observation normalization by N before fitting; no overhead subtraction; no outlier removal.

Two calls from a process are not independent process repetitions. The second view is a transparent aggregation check, not another experiment. Because every size has exactly two calls, `SSE_calls = 2*SSE_means + within_size_SSE` at every model's common optimum; the added within-size term is independent of the model. Consequently model rankings are mathematically identical, though normalized RMS includes repeat scatter in the call view. Means and two-call totals also have the same RMS and ranking; totals simply double coefficients. The script verifies this identity and independently checks exact coefficients, SSE and squared normalized RMS using Fraction arithmetic for the four polynomial/constant bases.

The 24 warmups remain in the raw archive and are checked, but are not fit. Every one of 72 raw V6/clock rows is joined to the exported call table; measured sums are joined to all 24 case rows. All 576 model rows and residuals are retained, as are both full-range and later-range endpoint factors. The prior actual 24 Google choices are exported separately as provenance only: no old timing values enter these fits.

The V6 envelope contains counted user/kernel task work and boundary-read overhead; the original CPU/wall clocks cover their own unchanged narrower region. The host was not established quiet. This is finite-range descriptive evidence, not an asymptotic proof, causal cache/core attribution, certified speed claim, or replacement for the completed 11-size Google experiment.

Reproduce with a fresh output directory:

```sh
python3 /private/tmp/kkt-prefix-retired-fit-prep/analyze.py --output /private/tmp/kkt-prefix-retired-fit01
```
