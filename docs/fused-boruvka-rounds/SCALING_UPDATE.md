# Fewer instructions; the scaling question remains

The strongest explanation so far is that the selected KKT implementation does roughly linear instruction work, but the cost of executing each instruction grows over the measured sizes. The latest fusion experiment reduces that work further. It does **not** establish a linear runtime curve or a new crossover against compacting Borůvka.

This note concerns the experimental prefix implementation at `031062b944b6d060b7549f2d1a0925c8343e5d20` and an isolated two-round fusion built from it. The public default is a different configuration. Measurements are from the recorded Apple M3 Max, with assertions enabled, on three families of loop-free, distinct-weight graphs. Here `N = n + m`: input size includes both vertices and edge records.

## Where the apparent logarithm is showing up

The earlier [scaling synthesis](../prefix-label-depth/SCALING_SYNTHESIS.md) separated retired instructions, counted cycles and elapsed time in the same capture. From 16K to 1M vertices:

| Quantity | Observed change |
| --- | ---: |
| Instructions / N | −1.06% to +1.95% |
| Cycles / instruction | +51.66% to +58.60% |
| Cycles / N | +51.53% to +59.67% |

These are six curves, not confidence intervals. Using coherent totals, the identity is exact:

`cycles / N = (instructions / N) × (cycles / instruction)`

For a positive measured CPU time, the corresponding accounting identity is:

`CPU time / N = (instructions / N) × (cycles / instruction) / (cycles / CPU time)`

This is a decomposition of observations, not a hardware model. Cycles per instruction can change with data access, dependencies, branches and execution conditions. Counted cycles per CPU time is not a direct frequency measurement. The counter envelope is also slightly wider than the solver timer.

An `N log N` fit can therefore describe these finite timing observations even when instruction counts fit `N`. The source audit did not find a mandatory uncancelled logarithmic factor on the inspected selected path. That supports investigating locality and execution conditions; it does not prove an asymptotic runtime theorem or identify a particular cache level.

The latest **actual Google Benchmark run remains unchanged**: all twelve selected-prefix and twelve reference curves report `N log N` across eleven sizes. The pinned v1.5.2 library chooses the automatic model from its CPU observations and uses that same form for the manual-time coefficient. A reported class is not two independently selected clock fits. The separate offline instruction/cycle fits are descriptive calculations, not another Google Benchmark execution. GoogleTest provides correctness checks, not this complexity estimator.

## What fusion changes

Ordinary two-round contraction materializes an intermediate quotient graph, then reads it in the second round. Fusion keeps the first component map, computes the second round through that map, and materializes only the final quotient. It preserves the ordered selected edge IDs, the final graph and the RNG trajectory in the validated domain.

Let `m` be the original edge count and `x1` the number of edges crossing first-round components. When both rounds remain nonterminal, counted edge visits change from `3m + 3x1` to `4m`. Fusion saves visits when `x1 > m/3`; it can add visits on other inputs. It also avoids populating `x1` intermediate 16-byte edge records, while adding dependent component-map loads. Avoided populated payload is not a measured RSS or cache-traffic saving.

Across the six largest cases in the first capture, fusion used about **9% fewer instructions** and **4–7% fewer counted cycles**. Cycles per instruction increased, partially offsetting the saved instructions. From 16K to 1M, fused cycles per input still grew about **46–57%**. This improves a constant; it does not flatten the curve.

Correctness checks cover 13,017 helper graph cases, all four contraction branches, 1,368 private/public solver cases, native/sanitizer agreement and independent minimum-spanning-forest certificates. Full-solver claims retain the loop-free, distinct-weight, distinct-ID domain. [The complete result](RESULTS.md) retains every input, both captures, warmups, losses and raw arithmetic.

## Why the runtime results cannot establish a speedup

The first capture contains a substantial execution-rate change. On one largest hierarchy input, fusion took about **1.93×** as much CPU and wall time despite fewer instructions and cycles. Both measured calls were slow; this was not one discarded outlier. The P-core counter subsets equal the totals for that contrast, so an E-core mixture alone cannot explain it.

One predeclared repeat retained the full matrix. During its largest hierarchy reference warmup, the host power log records sleep at **08:01:06 −0700**, with the reason **“Dark Wake Thermal Emergency”**, followed by a wake **942 seconds** later. Native elapsed warmup time was **943.891 seconds**, versus **3.584 seconds** of process CPU time. The event overlaps the raw observation interval.

This exposed a watchdog bug. The controller's Python monotonic clock uses Mach absolute time, which excludes system sleep; the explicit native raw clock includes sleep. The child receipt recorded **51.442 seconds of awake uptime**, while its UTC span was **991.600 seconds**. Its old PASS means it passed the validator implemented then. It does not establish the intended sleep-inclusive elapsed deadline.

The repeat is **rejected as runtime timing evidence**. Its original receipts, arithmetic results, raw counters and solver outputs remain intact. No sleep duration is subtracted, no warmup is silently replaced and the captures are not pooled. The power-log reason does not establish the cause of earlier instruction-cost growth or a measured processor temperature.

## What the external CSR result adds

The supplied CSR rewrite addresses linked-list buckets in the default contraction and compacting Borůvka. The selected prefix configuration here was already bucket-free. The reported 52% KKT and 69% compacting-Borůvka reductions are encouraging observations for their exact configuration, but were recorded on a busy host. They are neither another 52% gain for this selected path nor a new KKT crossover. Improving the shared contraction can also make compacting Borůvka a stronger competitor.

## Next decision

Further runtime benchmarking is held after the observed sleep. A new opt-in [supervisor](../continuous-clock-guard/RESULTS.md) uses sleep-inclusive child and campaign deadlines, rejects detected suspend and uncertain readings, and retains ownership cleanup and failed evidence. Its fake-clock tests, clock availability checks and a trivial owned-process check passed. A system cannot execute its watchdog while asleep; the enforceable guarantee is detection and rejection when execution resumes. No graph benchmark has run under the new supervisor yet.

The next algorithmic hypothesis is to omit contraction only at the root and retain ordinary KKT recursion below it. That can remove an expensive initial pass while preserving an expected linear recurrence under the stated sampling and linear-verifier assumptions. It can also enlarge the sample, verifier and light-edge set. It remains held theory/design, not a measured improvement.

The target remains lower, reproducible elapsed time under unchanged correctness and workload requirements. Obtaining the label `N` by selecting favorable sizes, deleting disturbed observations or forcing Google's model would not answer that question.
