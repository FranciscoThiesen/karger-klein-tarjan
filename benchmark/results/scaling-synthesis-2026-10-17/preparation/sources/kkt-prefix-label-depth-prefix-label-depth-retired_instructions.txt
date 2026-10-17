# Locating KKT's scaling cost

**The instruction count is nearly proportional to input size over the measured 16K–1M interval. The cycle count is not.** Across six family/seed combinations, retired instructions per input item change by **−1.06% to +1.95%**, while cycles per instruction rise by **51.66–58.60%**. This directly locates the dominant growth in this capture's cycle cost. It does not identify a particular cache level or establish an asymptotic theorem.

The implementation is the selected experimental prefix KKT at `031062b944b6d060b7549f2d1a0925c8343e5d20`, with packed minima, composed quotient maps, retained parallel edges and assertions enabled. It is not the public default. The new diagnostic reuses all eight exact compiled production objects. Only its measurement main was compiled anew.

![Instruction density and cycles per instruction across all six curves](../../benchmark/results/prefix-rusage-2026-10-17/figures02/retired-work-and-cycle-cost.png)

Every panel uses the same vertical scale and retains all four sizes. Each curve is normalized to its own 16K case. [Exact plotted values](../../benchmark/results/prefix-rusage-2026-10-17/figures02/plot-data.csv), [SVG](../../benchmark/results/prefix-rusage-2026-10-17/figures02/retired-work-and-cycle-cost.svg), and [PDF](../../benchmark/results/prefix-rusage-2026-10-17/figures02/retired-work-and-cycle-cost.pdf) accompany the image.

## What the counters separate

Let `N=n+m`, `I` be retired instructions and `C` be counted cycles. Then

```
cycles per input item = instructions per input item × cycles per instruction
          C/N        =             I/N            ×          C/I
```

Earlier logical counters already suggested nearly constant work per input item, but they were not an instruction census: library work, assertions and allocation could escape them. The new observation includes executed instructions throughout the process-counter envelope. Here is the complete 16K→1M comparison; each entry is the larger case divided by the smaller case. A factor of 1 means no growth after normalization.

| Family | Seed | Instructions / N | Cycles / instruction | Cycles / N |
|---|---|---:|---:|---:|
| Hierarchy | G1 | 0.989371 | 1.531538 | 1.515259 |
| Hierarchy | G2 | 1.009943 | 1.571806 | 1.587435 |
| Shuffled weights | G1 | 1.011809 | 1.516596 | 1.534505 |
| Shuffled weights | G2 | 1.005466 | 1.531610 | 1.539983 |
| Random | G1 | 1.006739 | 1.585996 | 1.596684 |
| Random | G2 | 1.019523 | 1.523948 | 1.553701 |

The product identity holds exactly before display rounding. Each case uses both measured calls: `sum(I)/(2N)`, `sum(C)/sum(I)`, and `sum(C)/(2N)`. Multiplying independently computed medians of ratios would not generally preserve that identity. Separate medians are also retained in the data.

The original process-CPU time per N rises 50.78–62.21%; wall time per N rises 51.31–63.25%. These clocks cover a slightly narrower interval than the counters. They are diagnostic context, not a new performance release. The complete [endpoint table](../../benchmark/results/prefix-rusage-2026-10-17/analysis01/endpoints.csv) retains both clocks, all six curves and both the 1K and 16K starting points. Across the full 1K→1M interval, I/N rises 0.34–9.70%; the smaller cases are not removed from the figure or analysis. All [18 adjacent comparisons](../../benchmark/results/prefix-rusage-2026-10-17/analysis01/adjacent.csv) are retained as well.

## Why this matters for the N log N fit

The latest actual [Google Benchmark result](GOOGLE_AND_LOCALITY.md) remains **N log N for all twelve selected-prefix curves**, as well as all twelve reference curves. This four-size counter experiment is not another Google Benchmark fit and does not relabel that result as N.

What changes is the explanation. In this capture, a substantial increase in instruction volume per input item is not the principal source of the rising cycle cost. Execution cost per instruction changes much more. A finite-range elapsed-time fit cannot distinguish those mechanisms by itself. The evidence supports prioritizing access layout and dependency chains; it does not prove that every source-level logarithmic term is absent, that current code satisfies the full KKT theorem on arbitrary inputs, or that hardware cost must eventually flatten.

The earlier [larger-instance study](LARGER_INSTANCES.md) also found nearly constant logical-work density through 4M vertices, with substantial runtime variation. The new instruction measurements stop at 1M. They do not retrospectively measure instructions at 2M/4M or explain that study's same-input variation.

The CSR experiment supplied by PerfAtlas is relevant to this distinction: replacing a dependent bucket-list walk with contiguous storage can reduce execution cost without changing O(n+m) work. However, this selected experimental KKT already uses a bucket-free retained-edge contraction. The CSR change targets the default deduplicating contraction and also helps compacting Borůvka. Its loaded-host speedups remain exploratory; they cannot be transferred to this implementation or used to claim a new competitor crossover.

## Measurement and limits

The native arm64, assertion-enabled `-O3` run used the recorded Apple M3 Max host and a 512 MiB stack. It contains 24 inputs: three families, two graph seeds, and 1,024, 16,384, 262,144 and 1,048,576 vertices. Hierarchy and shuffled-weight hierarchy have `m=32n`; random has `m=16n`. The shuffled family changes core weights, not topology or physical edge order. G1=19000013 runs sizes ascending; G2=19000043 runs them descending. Seed and order are therefore confounded. Sampling seed is always 3001.

Each child executes one warmup and two measured calls. All 72 calls pass the original independently certified MST-ID comparison and input-fingerprint checks. Warmups remain in the [complete call table](../../benchmark/results/prefix-rusage-2026-10-17/analysis01/calls.csv); only the two subsequent calls enter case summaries. They are not independent machine sessions, and no confidence intervals are asserted.

The public `proc_pid_rusage` V6 interface supplies cumulative process counters. Apple's [Recount documentation](https://github.com/apple-oss-distributions/xnu/blob/main/doc/observability/recount.md) describes task accounting of retired instructions and cycles, with separate performance-core subsets. The raw user/system time fields are retained as Mach ticks and converted with the recorded timebase. Counts include all counted task threads and execution levels, including kernel work; they are not user-only instruction traces. The archived source assessment distinguishes inspected upstream behavior from this machine's kernel configuration.

Both snapshots sit outside the unchanged original clock block. Input conversion, KKT and temporary-input destruction remain inside that timer; input generation, the independent oracle, result comparison and result destruction remain outside. Actual disassembly verifies this ordering and all eight object hashes. Counter counts also include boundary work outside the narrower timer. A separate deterministic-loop capability check passed; its empty-pair distribution is preserved as context, not subtracted or treated as a bound on the wider solver envelope.

**Host quietness was not established.** The contextual one-minute load averages were 40.75 before and 30.96 after capture; those are two observations, not continuous coverage. The rounded minimum P-core shares across coherent case totals are 99.38% of instructions, 98.53% of cycles and 97.91% of accounted time. Those shares do not establish a fixed core, frequency, cache residency or interference level. CPI can reflect instruction mix, dependencies, branches, memory behavior and execution conditions. These counters do not identify an L2 hit rate, a DRAM bottleneck or a thermal cause.

One anomaly deserves explicit retention: hierarchy G1 at 16K has a 4.26% kernel-time share and measured instruction counts of 299,965,780 and 288,480,005, a 3.98% max/min spread. Kernel time is not a kernel instruction split. This case is included in every relevant table and plot; no outlier correction was applied.

The [complete capture](../../benchmark/results/prefix-rusage-2026-10-17/capture01/capture.json), [analysis](../../benchmark/results/prefix-rusage-2026-10-17/analysis01/analysis.json), [independent direct-raw audit](../../benchmark/results/prefix-rusage-2026-10-17/independent-audit01/NOTE.md), and [actual generated-code review](../../benchmark/results/prefix-rusage-2026-10-17/build-metadata01/independent-main-codegen01/REVIEW.md) preserve the evidence. The audit independently reproduces all 10,494 exported cells. No rows were dropped, no overhead was subtracted, and no new asymptotic or competitor-performance result is claimed.
