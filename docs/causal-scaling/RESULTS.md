# Where the apparent logarithm comes from

This investigation separates the amount of work KKT performs from the cost of executing that work. The distinction matters: an algorithm can make a linear number of memory accesses while the average access becomes more expensive as its working set grows.

The fresh solver measurements reproduce nearly constant instructions per input item and a **43–57% increase in cycles per instruction** from 16K to 1M vertices. An isolated, real first-contraction degree pass is even more revealing: its ordinary dense layout takes **2.49–3.04× more CPU time per edge** over that interval, with slightly fewer instructions per edge. Changing only the component map's address spacing makes the same pass slower again. The observed extra cost is predominantly execution cost per operation; the evidence does not support an extra logarithmic volume of instructions on this selected path over the measured range.

**Scope.** The solver under examination is the opt-in, assertions-enabled prefix/composed/packed implementation based on `031062b944b6d060b7549f2d1a0925c8343e5d20`, on an Apple M3 Max. It is not the repository's default configuration. Graphs are loop-free, have distinct weights and IDs, and come from three families: hierarchy, shuffled hierarchy and random fixed-density graphs. The first two are engineered weighted core-and-leaf stress tests, not application datasets. Here `N = n + m`, including both vertices and edges. New captures remain separate from the earlier experiments.

## Ask where the extra cost enters

For coherent observations, the following are accounting identities:

```
cycles / N = (instructions / N) × (cycles / instruction)

CPU time / N = (instructions / N) × (cycles / instruction)
              ÷ (counted cycles / CPU time)
```

The last term is an observed counter/clock ratio, not a direct clock-frequency measurement. The process counter envelope includes user and kernel work and is slightly wider than the solver timer. All terms are retained rather than choosing whichever measurement makes an optimization look best.

These identities separate three possibilities: more instructions per input item; more cycles per instruction; and changes in the relationship between counted cycles and CPU time. They do not identify a particular cache level, page walk or branch stall.

The earlier six-curve counter experiment found instructions/N almost flat from 16K to 1M vertices, while cycles/instruction grew by roughly half. The new campaigns below remove the old association between graph seed and size order. Each includes every original input, both implementation variants, warmups and correctness checks.

## Test the memory assumption directly

The calibration performs **16,777,216 target loads in every call**, over target arrays from 4 KiB to 64 MiB. Allocation, permutation construction, warming and checksum verification are outside the observations. Every target element is visited equally often. There are two permutation seeds, four measured calls per kernel/size/seed, and one retained warmup. Sizes are shuffled for the first seed and reversed for the second. All 30 processes and 600 calls are retained.

Four kernels expose different access dependencies:

| Kernel | What the processor can know in advance |
| --- | --- |
| `chase1` | The next address depends on the previous load. One serial random chain. |
| `chase8` | Eight independent random chains can be in flight. |
| `indexed8` | A sequential index stream supplies independent random target addresses. It actively reads an additional W-byte array. |
| `scan8` | Target addresses advance sequentially. |

The emitted `chase1` loop is just a dependent load, checksum addition, decrement and loop branch. Its instructions do not depend on the working-set size. The other kernels have different instruction mixes, so comparisons between kernels are engineering comparisons rather than a single-variable latency measurement.

| Target size | Serial chase, CPU ns/load, seed 1 | Seed 2 |
| ---: | ---: | ---: |
| 4 KiB | 1.116 | 1.131 |
| 64 KiB | 1.107 | 1.132 |
| 128 KiB | 1.135 | 1.126 |
| 256 KiB | 4.299 | 4.293 |
| 1 MiB | 6.517 | 6.484 |
| 8 MiB | 13.916 | 13.558 |
| 16 MiB | 25.489 | 26.317 |
| 32 MiB | 66.019 | 64.824 |
| 64 MiB | 98.643 | 100.023 |

From 64 KiB to 64 MiB, serial chasing costs **88–89× more CPU time per target load**. Its counted instructions per load rise only 4.1–9.4%; the observed count includes kernel and observer work, so it is not exactly the four-instruction loop count. Sequential scanning stays roughly flat over the same endpoints. At 64 MiB, eight chains cost 10.02–10.58 ns/load, indexed loads 2.53–2.56 ns/load, and the scan 0.100–0.105 ns/load. These differences are much larger than the changes in instruction volume.

![Fixed-load memory calibration](../../benchmark/results/causal-scaling-2026-10-24/figures/memory-cost.png)

At the largest serial-chase points, over 99.998% of the measured task time is in the P-core subset. The counted-cycle/CPU-ns ratios are about 3.55–3.56. This does not establish fixed frequency or affinity, but a large E-core mixture is not the explanation for these endpoints.

The direct conclusion is about this calibration: **constant access count does not imply constant access cost across this size range**, and dependencies substantially limit the benefit of a fast memory system. This is why memory bandwidth alone is an inadequate model for irregular graph passes. [McCalpin's STREAM discussion](https://www.cs.virginia.edu/~mccalpin/papers/bandwidth/node1.html) explicitly distinguishes bandwidth from latency; this diagnostic is not a STREAM result or a measurement of peak bandwidth.

The independent-lane control follows the same general idea as [Lemire's memory-level parallelism experiment](https://lemire.me/blog/2018/11/05/measuring-the-memory-level-parallelism-of-a-system-using-a-small-c-program/): keep the access count fixed and expose more independent requests. It does not measure this processor's maximum outstanding-request count, and the synthetic speedups cannot be multiplied into a KKT prediction.

Complete measurements, observed four-call ranges and exact fractions: [memory analysis](../../benchmark/results/causal-scaling-2026-10-24/memory-analysis01/analysis.json), [aggregates](../../benchmark/results/causal-scaling-2026-10-24/memory-analysis01/aggregates.csv), [every call](../../benchmark/results/causal-scaling-2026-10-24/memory-analysis01/calls.csv). Native and ASan/UBSan checks each passed 60 cases, 240 kernel calls and eight rejection cases. The first sanitizer link attempt failed because the canonical compiler executable selected the C driver; adding `--driver-mode=g++` fixed the invocation, with the source unchanged. Both attempts are retained.

## Correct the cache assumptions

The native child reports 128-byte cache lines and 16 KiB pages. This machine reports a 128 KiB P-core L1D and a **16 MiB L2 shared by six P cores**. Its efficiency cores report 64 KiB L1D and 4 MiB L2. A generic `hw.l2cachesize` query returns 4 MiB here; it must not be substituted for the P-core capacity. A translated x86 process also reports different line/page geometry. [XNU's sysctl implementation](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/kern/kern_mib.c) explains why performance-level and process-specific queries matter.

The existing native query-layout diagnostics were checked: all 1,152 records already used the correct 128-byte/16-KiB units. Their address-footprint tables were not contaminated by the translated Python controller. The new readback is in [host/before.json](../../benchmark/results/causal-scaling-2026-10-24/host/before.json).

The jump beyond 128 KiB is consistent with leaving the reported P-core L1D capacity. That is a useful correspondence, **not a measured L1 miss rate**. The curve also keeps rising below the nominal L2 capacity. Capacity, sharing, line reuse, address translation, prefetching and dependent misses must be distinguished. No individual point is labeled “all L2” or “all DRAM.”

## Active bytes alone do not explain the cost

The second calibration holds the number of active cache lines fixed and changes their address placement. Both conditions use the same allocation, the same emitted `chase1` function, the same logical cycle, the same number of loads, and the same checksum/tail checks. The dense mapping places one word per consecutive cache line. The sparse mapping places one word per page, rotating through all 128 line offsets instead of always using page offset zero. Links are re-encoded before each call, outside the timer. Both conditions use a 128 MiB backing allocation; only the declared active lines are traversed.

| Active lines | Active line bytes | Dense pages | Sparse pages | Sparse / dense cycles, seed 1 | Seed 2 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 128 | 16 KiB | 1 | 128 | 1.002 | 1.001 |
| 512 | 64 KiB | 4 | 512 | 2.508 | 2.503 |
| 2,048 | 256 KiB | 16 | 2,048 | 3.508 | 3.629 |
| 8,192 | 1 MiB | 64 | 8,192 | 4.981 | 4.619 |

At the largest point, dense traversal costs about 6.65 ns/load; sparse traversal costs 30.87–33.47 ns/load. Both touch **1 MiB of cache lines**. This is an address-placement intervention with identical logical work, not another comparison between a small and a large number of operations.

![Fixed active lines, different page span](../../benchmark/results/causal-scaling-2026-10-24/figures/page-span.png)

Consequently, a model based only on active bytes divided by nominal cache capacity is inadequate. The result is consistent with address-translation locality being important, but it does not isolate TLB misses: placement also changes physical cache indexing, reuse and prefetch opportunities. Equal numbers of active lines do not guarantee equal set conflicts. No TLB size or miss count is inferred from these four points.

The [complete analysis](../../benchmark/results/causal-scaling-2026-10-24/page-analysis01/analysis.json) retains eight processes, 80 calls, both seeds and every measured round. [Pairs](../../benchmark/results/causal-scaling-2026-10-24/page-analysis01/pairs.csv) and [all calls](../../benchmark/results/causal-scaling-2026-10-24/page-analysis01/calls.csv) include both clocks and P shares. Native and ASan/UBSan each passed 36 cases, 144 kernel calls and eight rejection cases. The linked chase function's instructions matched the first calibration after normalizing branch-target addresses.

## Make the intervention inside an actual KKT pass

Synthetic memory tests show what this machine can do. The next experiment uses the actual first-contraction component map from KKT. An independent union-find reconstruction checks the production helper's entire ordered quotient, including every endpoint, weight and edge ID, before any timing begins.

The timed kernel is the degree scan:

```cpp
for (const Edge& e : edges) {
    int u = component[e.from];
    int v = component[e.to];
    if (u != v) {
        ++degree[u];
        ++degree[v];
    }
}
```

For the padded condition, store `component[i]` at physical slot `16*i`, then rewrite each edge's endpoint to that slot before timing. Both conditions use the same allocations and one emitted scalar function. They retain the same edge order, component values, crossing decisions and degree-update sequence. Each call checks the complete degree vector afterward. The logical work is exactly `m` edge visits, `2m` component loads and twice the crossing count in degree updates.

The ordinary dense condition already shows the scaling problem. From 16K to 1M vertices, its six curves take **2.49–3.04× more CPU time per edge**, while instructions per edge decrease by 0.12–0.24%. There is no recursion or sorting inside this isolated loop. This is the first contraction in its documented setup state, not a timing decomposition of every recursive call or the complete solver.

At one million vertices, changing only the address spacing produces these padded/dense ratios:

| Family | CPU time, seed 1 | Seed 2 | Instructions, seed 1 | Seed 2 |
| --- | ---: | ---: | ---: | ---: |
| Hierarchy | 1.822 | 1.882 | 1.000109 | 1.001450 |
| Shuffled hierarchy | 1.937 | 1.977 | 1.000366 | 1.000175 |
| Random | 2.492 | 2.612 | 1.000224 | 1.000449 |

![Actual KKT degree pass with controlled map placement](../../benchmark/results/causal-scaling-2026-10-24/figures/contraction-address.png)

Padded placement is slower in all 18 fixture/size/seed comparisons, for cycles and both clocks. All condition aggregates report 100% P-subset task time. The largest map has 4 MiB of useful entries in both conditions, but their address span grows from 4 MiB to nearly 64 MiB. At this machine's 128-byte cache-line size, the padded layout holds two entries per line. The same large edge stream and degree array are present in both conditions.

This establishes **conditional address-placement sensitivity in a real KKT pass**, beyond the synthetic examples. It does not isolate a cache level or TLB mechanism: spreading the map changes cache-line utilization, page footprint and indexing together. Nor does deliberately making an access layout worse demonstrate a new optimization over the already dense production map. The setup remaps and zeroes buffers before observation; it is not a neutral or cold-cache state.

The [protocol](../../benchmark/contraction_address_replay/PROTOCOL.md), [code-generation check](../../benchmark/results/causal-scaling-2026-10-24/contraction-check01/CODEGEN_REVIEW.md), [all 180 calls](../../benchmark/results/causal-scaling-2026-10-24/contraction-analysis01/calls.csv) and [18 paired comparisons](../../benchmark/results/causal-scaling-2026-10-24/contraction-analysis01/pairs.csv) are retained. Both native and ASan/UBSan self-tests pass 12 fixtures, including three terminal cases, 37 kernel calls and eight rejection cases. The performance campaign has 18 processes, one warmup and four measured rounds per condition; every process passed the continuous guard. The production quotient and degree oracles passed on every input and call respectively.

The [family-locality derivation](FAMILY_LOCALITY.md) adds a useful distinction. In the leaf fixtures, exactly 253/256, or **98.828125%**, of endpoint lookups target the center quarter of the vertices. Each leaf is read just once per scan. But labels are shuffled: under a uniform-label model, those 1 MiB of frequently used values at n=1M occupy almost **4 MiB of dense cache lines**, or about **28 MiB of padded cache lines**. Counting useful values alone understates the accessed granules. These are finite-population expectations, not measured cache residency or misses.

All six matched hierarchy/shuffled inputs have the same first-round component, selected-edge and degree fingerprints, as the source construction predicts. Their core weights differ, but cheap local stars determine the first contraction in both. The isolated degree loop does not read weights. Consequently their different full-solver behavior must not be explained by hierarchical core weights changing this first degree pass. The heavier random-family padding penalty is consistent with the absence of that engineered center/leaf concentration, but density, crossing rates and process conditions also differ; this family explanation remains a hypothesis.

## Reproduce the KKT curve without the old size order

Each solver campaign contains 24 inputs × two policies, with one warmup and two measured calls per process. Six blocks each contain all four sizes. Deterministic shuffled assignments distribute families/seeds among those blocks, and adjacent policy pairs are balanced 12 AB / 12 BA. The second campaign reverses the complete case list and pair order. These are separate campaigns, not independent draws of hardware conditions or a pooled estimate.

The first reordered campaign passes all original input fingerprints, correctness certificates, V6 checks and continuous-clock checks. From 16K to 1M vertices, its six selected-reference curves show:

| Quantity | Endpoint change across six curves |
| --- | ---: |
| Instructions / N | −0.94% to +2.16% |
| Cycles / instruction | +49.86% to +56.83% |
| Cycles / N | +48.68% to +58.52% |
| Counted cycles / CPU ns | −1.57% to +1.70% |

The nearly flat instruction volume and large CPI increase survive reordered sizes. The endpoint counted-rate changes are too small to account for that increase by themselves. This substantially narrows the explanation; it does not allocate the remaining cycles among cache, translation, branches and other stalls.

![Reordered solver measurements](../../benchmark/results/causal-scaling-2026-10-24/figures/solver-pass01.png)

Fusion uses fewer instructions on all 24 inputs, and fewer cycles/CPU/wall on 23. All six largest inputs improve: cycle ratios are 0.956–0.987 and CPU ratios 0.955–0.981. CPI rises on every pair, partially offsetting the instruction saving. The retained loss is the smallest random G1 input: cycles +1.91%, CPU +8.75%, wall +9.11%. This is an observed constant-factor improvement, not a new asymptotic curve or a competitor crossover. [Every pair and endpoint](../../benchmark/results/causal-scaling-2026-10-24/analysis01/SUMMARY.md).

The reversed second campaign reproduces the distinction. Its six reference curves have instructions/N changes of **−1.25% to +2.03%**, CPI increases of **43.27–54.05%**, and cycles/N increases of **41.49–56.29%**. Fusion uses fewer instructions, cycles and CPU time in all 24 pairs; wall time improves in 23. All six largest pairs improve both clocks. The retained wall loss is shuffled hierarchy G1/1K, +0.65%, despite slightly lower CPU time. [Second campaign, kept separate](../../benchmark/results/causal-scaling-2026-10-24/analysis02/SUMMARY.md).

![Reversed solver measurements](../../benchmark/results/causal-scaling-2026-10-24/figures/solver-pass02.png)

All instruction fits in these two counter campaigns select `N`; all cycle/CPU/wall fits select `N log N`, for both policies and both predeclared size spans. These are **descriptive offline fits to only three or four sizes**, using the pinned library formula, not another invocation of Google Benchmark. Every model score and residual is exported, and neither campaign is pooled with the other.

## The current actual Google Benchmark result

The fresh complete run of Google Benchmark v1.5.2 still selects **`N log N` on all twelve curves**. These cover all eleven dyadic sizes from 1,024 to 1,048,576 vertices, three families, two graph seeds and both ascending and descending size orders. Each size has three callbacks; each callback retains one warmup and two timed solves. The complete matrix contains 1,188 native calls, 792 timed calls and 396 correctness certificates. Every child and the complete campaign passed the continuous-clock guard. No timing rows were removed or adjusted, and the validator reported no clock flags.

The library's exported normalized CPU RMS errors range from **1.55% to 2.42%**. Reconstructing the linear candidate over the same observations gives **5.64% to 7.47%**. Thus `N log N` is a consistently better finite-range description among this menu; this result cannot be dismissed as a single bad run or merely the old size order.

![Actual Google Benchmark CPU cost per input item](../../benchmark/results/causal-google-2026-10-24/figures03/google-cpu-per-N.png)

From 16K to 1M vertices, library CPU time/N increases **48.63–59.79%** across the twelve curves. The last doubling, 512K→1M, still increases CPU time/N by **3.13–6.18%**. The anomalous small hierarchy point and its full callback range remain visible. These are new timing observations, separate from the V6 counter campaigns; this Google binary has no V6 instrumentation.

To check range sensitivity without choosing a favorable interval, the analysis includes **all 28 contiguous windows containing at least five of the eleven sizes**, separately for each curve. Of the resulting 336 descriptive choices, 322 select `N log N` and 14 select `N`. Every linear choice ends at 16K or 32K vertices. All twelve largest-five-size windows, 64K→1M, select `N log N`. There is no observed large-size linear plateau in this matrix. These overlapping windows reuse the same observations and are not independent votes or new experiments.

![All predeclared fit windows](../../benchmark/results/causal-google-2026-10-24/figures03/google-fit-window-sensitivity.png)

The [published complete capture](../../benchmark/results/causal-google-2026-10-24/capture02/capture.json), [actual exported selections](../../benchmark/results/causal-google-2026-10-24/analysis02/library_selection.csv), [all model scores](../../benchmark/results/causal-google-2026-10-24/analysis02/model_fits.csv), [all residuals](../../benchmark/results/causal-google-2026-10-24/analysis02/residuals.csv) and [every window](../../benchmark/results/causal-google-2026-10-24/window-sensitivity02/window_choices.csv) are retained. The interrupted predecessor remains excluded as an incomplete campaign. The actual full-eleven-size label is never replaced by a selected subrange.

## What the fit can and cannot tell us

Google Benchmark's automatic complexity label is a finite-range model selection. The pinned [v1.5.2 implementation](https://github.com/google/benchmark/blob/v1.5.2/src/complexity.cc) compares a small menu of functions using least-squares coefficients through the origin. It does not count operations, prove a recurrence, model cache transitions, or estimate an arbitrary power-law exponent. Its automatic form is selected using library CPU observations; the manual-time coefficient uses that chosen form too. Those are not two independently selected complexity classes.

There is a useful consequence of that fitting rule. For the linear candidate,

```
a = sum(N × T) / sum(N²)
  = sum(N² × (T/N)) / sum(N²).
```

Thus its coefficient is a weighted mean of time per input item, with weights proportional to `N²`. For eleven dyadic sizes with equal repetition counts, the largest size contributes approximately **75%** of that coefficient's weight, and the largest two contribute **93.75%**. Every callback has equal weight in the original squared-error objective; the unequal weights appear when expressing the fit in normalized `T/N` coordinates. These percentages describe the coefficient calculation, not confidence, time spent, or evidence of an asymptotic law.

The reported RMS also needs its denominator. Google divides the root mean squared **absolute** residual by the mean observed duration across the curve; it does not compute the RMS of each point's relative error. In this run, the selected `N log N` models overpredict the mean CPU duration at 16K vertices by **13.22–21.25%**, despite their overall normalized RMS of 1.55–2.42%. The percentages answer different questions. A small exported RMS does not establish uniformly small relative error at every size. The [independent calculation](../../benchmark/results/causal-google-2026-10-24/fit-interpretation02/NOTE.md) retains all twelve comparisons.

For linear instruction volume, a useful description is `T(N) ≈ a N × c(N)`, where `c(N)` is the execution cost per unit of work. If `c(N)` rises across the measured interval, fitting `aN` leaves systematic residuals. `N log N` can describe that increase better even when no logarithmic amount of algorithmic work has appeared. It is a description of those observations, not evidence that the implementation must eventually sort or traverse log N ancestors per edge.

The [source audit](SOURCE_AUDIT.md) connects this distinction to the selected KKT path: linear passes still contain endpoint-indexed minima, component-map chains, degree read/modify/write operations and dependent label/metadata gathers. It finds no mandatory uncancelled logarithmic work factor on that path under its stated sampling, graph-domain and RAM-model assumptions. Those assumptions and an empirical instruction fit are different kinds of evidence; neither predicts constant wall-time cost per edge on this machine.

## The engineering consequence

Reducing instruction volume remains useful, but it is an incomplete objective here. The existing integer activity-mark experiment removed degree-cell load/add chains and saved 2.48–2.56% of instructions on its six largest inputs; all six nevertheless used more cycles. A previous byte-flag variant also had large-input losses. Both retained the upstream component-map loads. The new replay changes those addresses and exposes a much larger timing effect.

The [engineering follow-up](NEXT_STEPS.md) preserves those earlier experiments and distinguishes two untested directions: expose more independent component loads in a small, bounded tile; or eliminate a repeated original-vertex-map pass by consuming a private quotient while emitting its surviving records. Neither is claimed as a speedup. Extra scratch, instructions, writes, reservation and retained capacity all need to be charged. The selected implementation already composes quotient IDs and avoids the old linked-list bucket path, so repeating those optimizations would not address this remaining curve.

A useful improvement must lower absolute large-input cycles and CPU time **and** reduce their growth per input item, against the same baseline and input matrix. Slowing the small denominator, discarding an inconvenient family or forcing the fitter to use `N` would not meet that standard. The current investigation identifies and reproduces the execution-cost problem; it does not claim that the whole solver's time-per-item curve is now flat.

## Measurement boundaries

The prior repeat that overlapped a recorded system sleep remains rejected as runtime evidence. Its original receipts and values were not rewritten. New campaigns use the [continuous clock supervisor](../continuous-clock-guard/RESULTS.md), which brackets sleep-inclusive and uptime clocks, rejects detected or uncertain suspend, retains failed evidence and enforces child/campaign deadlines. Each new campaign has its own guard; intervals between campaigns are not continuously monitored.

A fresh Google Benchmark attempt was rejected on 24 October after one of twelve curves completed. The second process crossed a recorded clamshell sleep: the supervisor measured about 1,428.481 seconds of suspended time, rejected the continuous child deadline, sent SIGTERM and confirmed an empty process group. That incomplete matrix is excluded, including its completed first curve; no new full-library fit is claimed from it. The [failed campaign](../../benchmark/results/causal-google-2026-10-24/capture01/continuous-campaign.json) and [power events](../../benchmark/results/causal-google-2026-10-24/capture01/power-events.txt) remain intact.

The initial keep-awake assertion failed. No successful assertion for those completed captures is claimed. There are no power-policy changes, affinity changes, temperature readings or guarantees of host quietness. Passing the guard establishes the checks it implements, not a laboratory environment. These limitations remain separate from correctness certificates and arithmetic validation.

Direct cache/TLB event attribution remains unmeasured. The installed Instruments CPU Counters template contains no explicitly configured events, and the CLI does not provide an event-selection switch. The saved capability plan is unexecuted; it is not a miss-counter result. [Apple's counter documentation](https://github.com/apple-oss-distributions/xnu/blob/main/doc/observability/cpu_counters.md) also distinguishes aggregate counting from sampled-PC attribution. A hot sampled instruction alone is insufficient to identify a causal load.
