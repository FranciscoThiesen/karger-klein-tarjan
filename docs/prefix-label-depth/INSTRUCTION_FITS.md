# Linear instruction volume, rising execution cost

The selected experimental KKT's **retired instructions fit N**, while its **cycles, CPU time and wall time fit N log N** on the same six measured graph/seed curves. Here N=n+m. This separates two possible sources of growth: more instructions per input item versus more execution cost per instruction.

![Google-formula fit error for instructions and cycles](../../benchmark/results/prefix-retired-fit-2026-10-17/figures01/instructions-versus-cycles-fit.png)

This is an offline application of the frozen Google Benchmark v1.5.2 fitting formula to the completed counter capture, **not a new Google Benchmark execution**. Each model has one coefficient and no intercept. Lower normalized RMS means a closer descriptive fit; the panels have different labeled horizontal ranges. All six candidate models, both declared ranges and every observation are retained in the [full numerical report](../../benchmark/results/prefix-retired-fit-2026-10-17/analysis01/NOTE.md).

For individual measured calls across 1K, 16K, 256K and 1M vertices, the linear instruction fit has 0.0235–0.1074% normalized RMS, versus 3.0397–3.1635% for N log N. Instructions select N for every curve; cycles and both clocks select N log N. The same selections hold over the declared later three sizes. Two-call size means give the same ranking algebraically, so they are not independent corroboration.

Between 16K and 1M vertices, instructions per N change by −1.06% to +1.95%, while cycles per instruction rise 51.66–58.60%. The exact identity is:

```
cycles / N = (instructions / N) × (cycles / instruction)
```

This evidence points to execution cost as the measured source of the extra growth. It does not identify cache misses, memory latency, bandwidth, branch prediction, core scheduling or frequency as the cause. A linear operation count need not produce linear elapsed time across a memory hierarchy. Conversely, a finite-range N log N timing fit does not prove that the algorithm performs logarithmically more operations per edge.

A useful cross-check is counted cycles divided by process CPU time. Between 16K and 1M, that rate changes by only −3.57% to +1.48% across these six curves, while cycles per N rise 51.53–59.67%. Thus the original endpoint slowdown remains in cycle counts; a lower counted-cycle rate per CPU second alone cannot account for it. This is an observed ratio of two counters with slightly different boundaries, not a direct frequency measurement. The [exact derivation](../../benchmark/results/prefix-retired-fit-2026-10-17/cycle-rate-check.json) retains all six ratios.

The result concerns opt-in revision `031062b944b6d060b7549f2d1a0925c8343e5d20`, with assertions enabled, three graph families and two graph seeds. The counter capture has one process per input and two measured calls per process, with seed and ascending/descending size order confounded. The host was not established quiet. Four or three sizes do not establish asymptotic complexity; absolute-error fitting also gives large totals greater influence. Full-range instructions/N still rises by up to 9.70%, which the [endpoint and residual exports](../../benchmark/results/prefix-retired-fit-2026-10-17/analysis01/NOTE.md) retain.

The [latest actual 11-size Google Benchmark run](GOOGLE_AND_LOCALITY.md) remains unchanged: all 12 selected-prefix and all 12 reference curves select N log N. The next implementation experiments target dependent loads, metadata access and quotient materialization, with correctness and unchanged-work gates before timing.

The [fixed method](../../benchmark/prefix_retired_fit/preparation/METHOD.md), [independent raw-data audit](../../benchmark/results/prefix-retired-fit-2026-10-17/independent-review01/NOTE.md), [raw counter report](RETIRED_INSTRUCTIONS.md), [SVG](../../benchmark/results/prefix-retired-fit-2026-10-17/figures01/instructions-versus-cycles-fit.svg) and [PDF](../../benchmark/results/prefix-retired-fit-2026-10-17/figures01/instructions-versus-cycles-fit.pdf) are archived for inspection. The fit source binds the actual [Google Benchmark implementation](https://github.com/google/benchmark/blob/73d4d5e8d6d449fc8663765a42aa8aeeee844489/src/complexity.cc); its absolute squared-error calculation takes precedence over the source comment calling it relative error.
