# What still bends the current KKT timing curve?

9 November 2026. This study closes the bounded whole-solver refresh described in
the [completion criteria](../output-refinement/COMPLETION_CRITERIA.md). It measures
one fixed implementation on one machine. It is not another optimization search,
a new MST competition, or a proof that the C++ program has linear complexity.

**The current vector solver executes nearly the same number of instructions per
input item, but those instructions become substantially more expensive.** From
16K to 1M vertices, instructions/item rise **0.8–2.2%**, cycles/instruction rise
**49.9–59.0%**, and process-CPU time/item rises **52.2–60.2%**. Every family, seed
and campaign order shows this separation. The counted cycles/CPU-nanosecond ratio
changes by only **−1.03% to +0.32%** between those endpoints.

## The result, with each campaign still separate

The table gives 1M/16K growth factors. Each range spans the two graph seeds in
one campaign; it is not a confidence interval. Individual exact fractions remain
in the analysis, so the accounting identity is checked per curve, not by
multiplying endpoints selected from different ranges.

| Family / campaign | Instructions/item | Cycles/instruction | CPU time/item | Counted cycles/CPU ns |
| --- | ---: | ---: | ---: | ---: |
| Hierarchical / forward | 1.008–1.012 | 1.569–1.580 | 1.588–1.588 | 1.000–1.003 |
| Hierarchical / reverse | 1.008–1.011 | 1.577–1.590 | 1.590–1.602 | 1.000–1.003 |
| Shuffled / forward | 1.013–1.015 | 1.514–1.527 | 1.533–1.564 | 0.990–1.003 |
| Shuffled / reverse | 1.014–1.016 | 1.523–1.544 | 1.546–1.571 | 0.998–0.999 |
| Random / forward | 1.014–1.022 | 1.499–1.509 | 1.522–1.543 | 0.998–0.999 |
| Random / reverse | 1.014–1.022 | 1.510–1.515 | 1.535–1.547 | 0.997–1.001 |

For a concrete example, the reverse hierarchical run with graph seed 19000013
goes from **487.35 to 491.30 instructions/item**, **0.18577 to 0.29539
cycles/instruction**, and **24.27 to 38.88 CPU ns/item**. Its counted cycle rate
is almost unchanged, 3.73094 to 3.73222 cycles/CPU ns. These figures describe the
same complete calls, including their internal allocation and temporary storage.

The predeclared follow-up threshold was an instruction/item endpoint increase
**greater than 5% in both orders for the same family/seed**. It fires for **0/6**
pairs. This diagnostic tolerance is not a statistical significance test or an
asymptotic proof. No follow-up optimization campaign was triggered.

The separately instrumented work run agrees with the modest instruction growth:
the registered work proxy/item rises **0.92–2.19%** across its six endpoint
comparisons. That proxy counts heterogeneous visits, writes and materializations;
it is not an instruction estimate or a complete formal cost semantics. More
strongly as a regression check, **all 1,560 values (24 inputs × 65 work fields)**
exactly match the preceding map-width baseline, with matching input fingerprints
and production/generator sources. The new native and work runs additionally match
ordered-output fingerprints. No new algorithmic path was
introduced to obtain this result.

## Observation controls and remaining uncertainty

Plain calls reproduce the large timing increase: their endpoint CPU/item growth
is **1.519–1.605×**. Across all 48 input/campaign cases, coherent observed/plain
CPU ratios are **0.9886–1.0116**; wall ratios are **0.9885–1.0116**. There is no
comparable 50–60% rise attributable to placing V6 snapshots immediately around
a call. The modes share a process, however, so this control does not isolate
every possible carryover or hardware-state effect.

All reported measured instructions, cycles and counter CPU time lie in the V6
performance-core subset. That does not certify a particular core, fixed physical
frequency or exclusive cache ownership. Reported kernel time is **0.055–0.197%**
of counter CPU time. Counter CPU/inner CPU ratios are **1.000006–1.000486**;
this is a comparison of different measurement envelopes, not an isolated overhead
measurement. Inner continuous/raw wall discrepancies are at most **334 ns**.

No-ops record **13,423–13,687 instructions**, with outer API brackets spanning
**2.708–12.625 µs**. Their inner CPU clocks can legitimately read zero at this
resolution. No value is subtracted. Small no-op counts do not bound all observer
effects, and outer brackets are not exact hardware sampling intervals.

Recorded one-minute load averages span **3.57–10.87**. Caffeinate prevented idle
sleep; other sessions continued running. Both complete opposite-order campaigns
are retained, but the host is not certified idle or thermally controlled.

The useful conclusion is therefore specific: **the large measured per-item time
increase is primarily an execution-cost increase, with little growth in total
instruction volume on these inputs**. CPI can change with instruction mix,
dependencies, branch prediction, memory accesses and interference. This experiment does not allocate
that increase among individual cache/TLB levels, phases or allocation paths.

All captures passed, with no failed timing attempts, retries or exclusions. The
[independent replay](CHECKS.json) checks 15,708 JSON numeric values, 3,996 exact
rationals and 4,896 CSV numeric values, in addition to raw identities, schedules,
source hashes and the historical work match. Five deliberate corruptions are
rejected at their intended validation gates. Native, work and sanitizer builds
each pass 49 fixtures and 294 correctness solves before the campaign.

## The computation we held fixed

The source is revision `5e0f009166cddae3f6bbecfc43c71ac0c6850725`, using
`kkt_edge_ids`, solver seed **42**, and the selected retained-edge, packed-minimum,
composed-map, eighth-sampling, compressed-query, depth-query, prefix-label-depth
and fused-contraction policies. The [protocol](../../benchmark/hardware_refresh/PROTOCOL.md)
and [build receipt](../../benchmark/results/hardware-refresh-2026-11-09/build01/BUILD.json)
record all eight exact macros. No new production optimization is introduced.

There are three synthetic families: hierarchical leaf/core, its shuffled-weight
twin, and connected random graphs. Every graph has **m=32n**, globally distinct
weights and dense unique edge IDs. Vertices range over **16K, 64K, 256K and 1M**;
graph seeds are 19000013 and 19000043. This gives 24 inputs, each measured in two
opposite campaign orders. Normalization always uses **N=m+n**. One fixed solver
seed makes the work path reproducible; it does not estimate an expectation over
the ideal sampling distribution.

The host is an Apple M3 Max, Mac15,9, with 128 GiB RAM and 12 performance plus
four efficiency cores. Native timing uses Apple Clang arm64, `-O3 -march=native`,
with assertions enabled. Work counters and LLVM 22 ASan/UBSan use separate
builds. No old object is reused. Twenty-seven source files are frozen with hashes;
compiler-generated dependency inventories confirm their coverage.

The [geometry receipt](../../benchmark/results/hardware-refresh-2026-11-09/build01/HOST_GEOMETRY.json)
distinguishes the performance cluster's 128 KiB L1D and shared 16 MiB L2 per six
cores from the efficiency cluster's 4 MiB L2. These sizes describe the machine;
they do not identify the source of a measured stall or establish cache residency.

## What is inside a call

Input generation, conversion to the solver's `problem`, independent oracle
construction and result validation happen before or after measurement. Internal
allocation, copying, recursion and temporary destruction are included. The returned
vector remains alive at the clock endpoint, so its destruction is excluded equally
in both modes. This contract matches the preceding map-width study.

Each child first obtains an untimed ordered answer and certifies its sorted IDs
against an independent comparison-sort Kruskal/union-find oracle. Every recorded
call must return that exact ordered vector and preserve the complete input.
With distinct weights, the oracle identifies the unique minimum spanning forest.

One native binary runs two modes. **Observed** calls take raw macOS
`RUSAGE_INFO_V6` snapshots around the inner clocks; **plain** calls use the same
solver and clocks without those snapshots. Each case has one warmup per mode,
then six calls per mode in balanced AB/BA pairs. Reversing the campaign reverses
both the case schedule and each mode pair. This yields **672 recorded solves**:
96 warmups and 576 measured solves, split equally between the modes. The 48
untimed reference solves are additional and are not included in that count.

Each case also retains one same-envelope no-op before and after its solves:
**96 no-op observations** in total. They describe the observation envelope; they
are neither subtracted nor treated as upper bounds on measurement effects.

V6 records are task/all-thread counts, including counted kernel execution.
Their performance-core fields are subsets, not affinity guarantees. The API
brackets are wider than the inner CPU/wall clocks, and hardware samples are not
claimed to be globally simultaneous. Mach time fields are converted using the
recorded timebase. PID, UUID, process lifetime, return status, monotonicity and
absolute/incremental subset checks are replayed from raw snapshots. Substantive
calls require positive instructions and cycles; no-ops may legitimately contain
zero increments. A continuous-clock comparison guards against sleep/timekeeping
discrepancies larger than the declared tolerance.

## One coherent accounting identity

For each input and campaign, sum the **same six observed calls**. Write I for
instructions, C for cycles, t for inner process-CPU nanoseconds, and r=6. Then

\[
\frac{t}{rN}
=\frac{I}{rN}\;\frac{C}{I}\;\bigg/\frac{C}{t}.
\]

This separates instruction volume per item, cycles per instruction, and counted
cycles per CPU nanosecond. The last ratio is not a direct measurement of physical
clock frequency. The equation is an exact arithmetic identity, not a causal model.
It also holds for adjacent-size and endpoint growth factors. Independently taken
medians are never multiplied to construct it.

The primary [analysis](../../benchmark/results/hardware-refresh-2026-11-09/analysis01/analysis.json)
exports exact numerator/denominator pairs and readable decimals. Six-call sums,
medians, minima, maxima and all values are retained separately. Warmups remain
in the raw captures. The [independent checker](../../benchmark/hardware_refresh/check.py)
imports no primary-analysis code and reconstructs the raw schedules, hashes,
counter deltas, clock intervals, fractions, growth and exported CSVs.

![Instruction and CPU cost per input item, with every seed and order](figures/hardware-accounting.png)

Each line uses its own coherent 16K mean as the baseline. Bands retain every
measured call divided by that same mean; they are descriptive spreads, not
confidence intervals or uncertainty bounds on the endpoint ratios.
The [four-factor plot](figures/hardware-factors.png) retains the CPI and counted-rate
curves; the [observer-control plot](figures/hardware-observer-control.png) shows
observed/plain CPU and wall ratios at every size.

## What the experiment can resolve

Instruction and cycle counts distinguish two ways a runtime curve can bend:
executing more instructions per represented item, and paying more to execute
comparable instruction volume. They do not, alone, separate cache misses, TLB
misses, dependency stalls, allocation paths, core placement and competing work.
The earlier [address-spacing and predecode interventions](../causal-scaling/DEPENDENCY_RESULTS.md)
and [hot-entry packing controls](../complexity-proof/HOTSET_RESULTS.md) establish
access-layout sensitivity in isolated kernels. Their timings are separate evidence,
not components that can be added to this solver's measured time.

The older Google Benchmark campaign used different source/configuration details,
the set-returning contract, solver seed 3001, and random graphs at density 16.
Its actual `N log N` selections remain historical results. This refresh uses the
current vector contract, seed 42 and density 32 throughout. It does not replace
those library fits with an invented new label or pool unlike measurements.

Likewise, the [Lean result](../complexity-proof/LEAN_RESULTS.md) remains conditional
on expected child sizes and fully charged linear local work. It does not refine
the complete C++ implementation. A uniform upper bound on individual operation
costs suffices to transfer linear work to linear time; identical latency is not
required. A rise over a finite range therefore neither proves an asymptotic
logarithm nor proves that the unit-cost model cannot apply to a laptop.

The finite stopping point is a checked accounting of this configuration, with
unassigned costs explicit. Application-derived graphs, other machines, more
sampler seeds and a full implementation proof remain distinct extensions.

## Reproduce the arithmetic

From the research checkout or the extracted evidence archive, run:

```sh
python3 benchmark/hardware_refresh/check.py --output /tmp/kkt-hardware-checks.json
```

This needs only Python's standard library and retained text records. It does not
rebuild or run the solver. Plot regeneration uses Matplotlib 3.10.7:

```sh
python3 docs/hardware-refresh/plot_results.py
```

Fresh native experiments require the pinned production revision, macOS/arm64 V6
support and the recorded toolchains. Use new output directories; retain failures.
The source snapshot and exact commands are included, while native executables
remain local. Read the frozen protocol before comparing a future run.
