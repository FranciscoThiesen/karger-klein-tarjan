# Can one fewer dependent lookup straighten KKT's curve?

**Status: correctness, emitted-code, matched-work and the complete Google
Benchmark campaign passed.** Packed minima win at 121 of 132 input/order
positions on each native clock. At 1,048,576 vertices, all 72 same-label
trial comparisons win on each clock; median elapsed reductions span
11.6–35.8%. The largest gain occurs in a noisy reference curve and is not a
stable speedup estimate. The earlier six-input screen found 17.8–21.9%, and
a balanced control replication found about 19.5% on its one fixed input.
**All 12 packed curves still select N log N, as do all 12 reference curves.**
The change reduces a concrete implementation cost but does not make measured
time per input constant over this range.

The previous investigation found a striking imbalance. Recursive edge volume
grew almost proportionally to input size, while time spent per contraction
event grew much faster. The packed-minimum experiment tests a concrete cause:
an unnecessary dependency between two memory lookups in the minimum-edge scan.
The [previous scaling report](../scaling-investigation/RESULTS.md) contains the
baseline measurements and their limits.

## The question is about cost per operation

A linear loop can become slower per element as its working set grows. KKT's
minimum scan traverses every edge once and updates the best incident edge for
both endpoints. The reference stores only the position of the current winner:

```cpp
int old = minimum[vertex];
if (old == -1 || edge.cost < edges[old].cost)
    minimum[vertex] = position;
```

For a vertex that already has a winner, the processor must obtain `old` before
it can form the address of `edges[old].cost`. The scan streams through new
edges, but comparisons also revisit earlier edges through those dependent
addresses. The number of iterations is still linear. Their cost need not be
constant over the measured size range.

The new policy stores the winner's cost and input position together:

```text
key = (ordered_signed_cost << 32) | input_position
minimum[vertex] = min(minimum[vertex], key)
```

One 64-bit state load supplies everything required by the comparison. Biasing
the signed cost's sign bit preserves the order from `INT_MIN` to `INT_MAX`;
the low word chooses the earliest input position on ties, exactly as before.
The all-one sentinel lies outside the supported position range.

This trades a removed dependency for a larger state array: **8n bytes instead
of 4n**. It also changes comparison widths, conditional paths and key assembly.
A performance difference therefore measures this complete representation
change; it does not identify cache misses as the sole cause.

The [actual ARM64 disassembly](../../benchmark/packed_minimum/CODEGEN_REVIEW.md)
confirms that the two old-cost gathers disappear from the scan. Conditional
branches remain. Later component construction still dereferences selected
edges. There is no claim that contraction has become branchless or entirely
sequential.

## What is held fixed

The experiment starts at `b97eece086351554d3824dbc6d679f32d692b2dc` and changes
two production files. Both policies retain parallel quotient edges, direct
Edge queries, compressed requests, depth queries and one-eighth sampling.
Packed dispatch is an opt-in flag applied only to the KKT translation unit.
The public default and the retained-B comparison wrapper keep their policies.

This is a **within-KKT representation comparison**, not a new ranking against
Borůvka. The same packed-minimum idea can also be applied to Borůvka; its shared
wrapper remains on the reference policy here to isolate the KKT intervention.
A speedup in this study cannot establish superiority over an equally optimized
Borůvka implementation.

Reference and packed link identical production objects except `kkt.o`.
Neither the graph generators nor edge order, random draws, reservations,
correctness checks or timed boundary are changed. A third, freshly built
`old_depth` policy uses the exact parent KKT source. This checks whether the
template refactor accidentally made the reference slower.

The [protocol](../../benchmark/packed_minimum/PROTOCOL.md) declares three
families, two graph seeds and sampler seed 3001:

| Family | Edges | Why retained |
|---|---:|---|
| Ordered hierarchy with leaves | 32n | Structured weighted case |
| Same topology with shuffled weights | 32n | Separates topology from weight structure |
| Connected random graph | 16n | Broad unstructured comparison |

The screen covers n = 1,024, 16,384, 262,144 and 1,048,576: 24 distinct inputs.
It records one warmup and three timed calls per policy/input. The expanded
schedule, declared before timing, includes all eleven powers of two and both
size orders for each same graph seed: 66 graph identities in 132 positions.
Expansion depends on a useful implementation signal, not obtaining an N label.

These timing inputs are connected, loop-free undirected graphs with distinct
edge weights and IDs, within the implementation's represented integer bounds.
The generators assign distinct ranks 1 through m as weights. This matters for
the expected-work argument: the current heavy-edge test removes an edge only
when its weight is strictly greater than the forest-path maximum. Equal-weight
edges can all survive that test. The helper's tie and extreme-cost tests check
the local representation change; they do not broaden the full solver's input
contract or establish expected linear work on all-equal-weight graphs. Ties
are not an inherent obstacle to MST algorithms, but this implementation would
need a consistent total ordering throughout to extend that argument.

The [actual Google stage](../../benchmark/packed_minimum/GOOGLE_PROTOCOL.md)
contains 24 curves: three families × two graph seeds × two size orders × two
policies. Each contains all eleven sizes. The library and main are the same
pinned Google Benchmark v1.5.2 artifacts used in the preceding study. Historical
durations are never pooled with new measurements.

## Correctness is checked before speed

The [native and sanitizer gate](../../benchmark/results/packed-minimum-2026-10-16/correctness01/gate.json)
passed both policies with active assertions. The independent focused test
checks the old helper, the refactored wrapper, explicit false policy and packed
policy against a per-vertex argmin plus BFS quotient oracle.

Each of its four native/sanitizer and macro-on/off configurations completed
12,999 initial graphs, 15,991 contraction rounds, 63,964 kernel calls and 784
signed-boundary key comparisons. It checks every edge field, ID sequence,
quotient order, metadata, input immutability and all 65 logical work fields.
The independent full-solver suite also completed 1,248 positional verifier
cases and 1,344 checked KKT records per policy/profile. The retention suite
passed its 819 solver-output checks and rejection cases.

ASan and UBSan passed; leak detection was explicitly disabled. Successful
native exits and empty owned process groups are recorded. These are finite
correctness checks, supplemented by the ordering argument, not a universal
proof for arbitrary malformed inputs.

The separate matched-work gate passed all 24 inputs: 72 child processes and
144 raw calls across reference, packed and old-depth policies. Every one of
the 65 logical work fields matched exactly across policies and repetitions.
Equal counters mean equal counted work, not equal memory traffic or allocated
bytes. The packed minimum array is still twice as wide.

## End-to-end result

The [complete timing screen](../../benchmark/results/packed-minimum-2026-10-16/timing01/capture.json)
finished with 48 child processes, 48 warmup calls and 144 timed calls. Its
[analysis](../../benchmark/results/packed-minimum-2026-10-16/timing-analysis01/analysis.json)
retains every declared input and repetition. G1 is graph seed 19000013 and
G2 is 19000043; the screen ran G1 sizes ascending and G2 descending. Seed and
size order are therefore confounded at this stage.

The largest input in every family improves on both clocks. Each entry below
compares separate medians of three calls; a ratio below one favors packed.
Durations are milliseconds, with reference → packed shown explicitly.

| Family | Seed | Elapsed ms | Elapsed ratio | Process CPU ms | CPU ratio |
|---|---|---:|---:|---:|---:|
| Ordered hierarchy | G1 | 2,633.9 → 2,065.8 | 0.784 | 2,625.9 → 2,056.0 | 0.783 |
| Ordered hierarchy | G2 | 2,546.3 → 2,092.2 | 0.822 | 2,539.3 → 2,083.0 | 0.820 |
| Shuffled weights | G1 | 2,261.3 → 1,765.3 | 0.781 | 2,254.5 → 1,756.5 | 0.779 |
| Shuffled weights | G2 | 2,284.2 → 1,854.9 | 0.812 | 2,273.3 → 1,844.7 | 0.811 |
| Random graph | G1 | 1,233.7 → 996.6 | 0.808 | 1,231.3 → 992.5 | 0.806 |
| Random graph | G2 | 1,237.2 → 968.0 | 0.782 | 1,235.3 → 967.0 | 0.783 |

These are 17.8–21.9% elapsed and 18.0–22.1% process CPU reductions. All 18
largest-input trial pairs improve on both clocks. Over the complete screen,
19 of 24 inputs improve by the ratio of separate medians and 54 of 72 trial
pairs improve, on each clock. This is evidence of a useful large-input
optimization, not a uniform win. The five inputs that lose by separate
medians are retained here:

| Family | Seed | Vertices | Elapsed ratio | CPU ratio |
|---|---|---:|---:|---:|
| Ordered hierarchy | G1 | 1,024 | 1.291 | 1.312 |
| Ordered hierarchy | G2 | 1,024 | 1.041 | 1.041 |
| Shuffled weights | G1 | 1,024 | 1.118 | 1.095 |
| Shuffled weights | G1 | 16,384 | 1.433 | 1.174 |
| Random graph | G1 | 1,024 | 2.108 | 2.285 |

Small calls are visibly variable, particularly early G1 calls. They are not
discarded as noise. The [complete case table](../../benchmark/results/packed-minimum-2026-10-16/timing-analysis01/cases.csv)
and [individual trial ratios](../../benchmark/results/packed-minimum-2026-10-16/timing-analysis01/pairs.csv)
preserve their values and the full ranges.

The main figure shows time divided by the actual N = n+m, with one line
per policy/graph seed and complete timed-call ranges. A second figure shows
packed/reference ratios. A horizontal ratio of one marks equal measured time;
values above it remain visible.

Two statistics answer different questions. The ratio of separate medians
compares each policy's median duration. The median of paired ratios first
matches repetition labels across separate processes, then takes a median.
Both are reported; matching labels does not reproduce the same machine
state. The median-paired statistic gives 18 rather than 19 winning inputs on
each clock: ordered hierarchy G1 at 16,384 vertices is a roughly 1.9% win by
separate medians but a roughly 1.1% loss by the median paired ratio.

The large-input signal is substantial enough to motivate the predeclared
eleven-size, crossed-order expansion. Release also requires the fresh
old-source control and diagnostic phase gates. The balanced control below
supports proceeding while retaining the original baseline caveat. Obtaining
a favorable fit label is not an expansion criterion.

![Elapsed and process CPU time per input across all primary screen inputs.](figures-primary02/native-time-per-N-screen.png)

![Packed/reference timing ratios, including both median definitions and all losses.](figures-primary02/native-ratios-screen.png)

## Did the refactor slow down the reference?

The [fresh old-source control](../../benchmark/results/packed-minimum-2026-10-16/control01/capture.json)
completed all six G1 endpoint inputs using the same three-call timing boundary.
It is a separate campaign and is not pooled into the primary screen. The
largest-input results compare the refactored reference and packed policy with
the exact parent implementation, `old_depth`:

| Family | Old/reference elapsed | Old/reference CPU | Packed/old elapsed | Packed/old CPU |
|---|---:|---:|---:|---:|
| Ordered hierarchy | 1.031 | 1.021 | 0.780 | 0.788 |
| Shuffled weights | 0.948 | 0.949 | 0.811 | 0.811 |
| Random graph | 1.028 | 1.028 | 0.806 | 0.805 |

These are again ratios of separate medians. The packed improvement survives
comparison with the exact old source: 18.9–22.0% elapsed and 18.9–21.2% CPU
across these three large inputs. The shuffled-weight control nevertheless
reveals a problem: the refactored reference takes 5.5% more elapsed time and
5.4% more process CPU time than the old source. Every matched trial points in
that direction; old/reference elapsed ratios span 0.942–0.952. We cannot treat
those two reference implementations as performance-equivalent.

At 1,024 vertices the packed/old comparison also retains a shuffled-weight
loss: roughly 1.6% on both clocks by separate medians. The
[complete control table](../../benchmark/results/packed-minimum-2026-10-16/control-analysis01/cases.csv)
includes all other small-input variation and all three comparisons.

The old and refactored helpers emit the same instruction sequence in the
inspected minimum loop, at different addresses. That excludes a changed loop
instruction sequence as the explanation; it does not establish equivalence of
whole-program layout, inlining or machine state. The control rotates process
position across inputs, so each particular input still has only one process
order.

The protocol requires “no unexplained old_depth/reference regression” before
expansion. The original control did not satisfy that check. We therefore ran a
[separate balanced replication](../../benchmark/results/packed-minimum-2026-10-16/control-replication01/capture.json)
of this same shuffled G1 input with the same frozen binaries. Six blocks cover
every ordering of old/reference/packed, so every policy occupies every position
twice. Eighteen fresh processes each perform one warmup and three timed calls:
54 measured calls, with six process medians per policy as the repeated units.
The original unfavorable control remains separate and unchanged.

Here O is the unchanged old source, R the refactored reference and P packed.
Each row compares medians within that block; order reads left to right:

| Process order | Old/reference elapsed | Old/reference CPU | Packed/old elapsed | Packed/old CPU |
|---|---:|---:|---:|---:|
| O → R → P | 1.046 | 1.045 | 0.755 | 0.756 |
| R → P → O | 1.024 | 1.023 | 0.796 | 0.796 |
| P → O → R | 0.979 | 0.979 | 0.801 | 0.801 |
| O → P → R | 0.960 | 0.960 | 0.829 | 0.828 |
| P → R → O | 0.994 | 0.999 | 0.810 | 0.807 |
| R → O → P | 0.979 | 0.979 | 0.820 | 0.820 |

The old/reference difference changes sign: two blocks favor the refactored
reference and four favor the old source. Comparing each policy's median of
six process medians gives old/reference ratios of 0.9961 elapsed and 0.9958
CPU, around a 0.4% difference. Taking the median of the six block ratios gives
0.9865 and 0.9890 instead. These are different descriptive statistics; neither
establishes formal performance equivalence. The original fixed 5.5% penalty
does not reproduce consistently.

Packed wins against both references in every block and in all 18 matched
trial pairs on each clock. Across the six process medians, packed/old is
0.8081 elapsed and 0.8079 CPU, roughly a 19.2% reduction. Packed/reference is
0.8050 and 0.8045. The [complete replication tables](../../benchmark/results/packed-minimum-2026-10-16/control-replication-analysis01/analysis.json)
retain all block ratios, absolute durations, positions and individual calls.
Three timed calls within a process are not three independent machine states
or graph samples.

This establishes a robust packed benefit on the disputed input without
attributing the original reference difference to a particular hardware cause.
The schedule is balanced but fixed, and two processes per policy/position
cannot isolate temporal drift, allocation effects or code layout. Combined
with the complete screen and targeted phase improvement, it supports a
qualified release of the predeclared eleven-size Google study: the fixed
5.5% reference penalty did not reproduce consistently, and the packed benefit
survived both baselines. This is not a formal finding that baseline times are
equal. Fit labels will describe the freshly measured configurations; the
reference-equivalence caveat remains.

## Did the targeted phase become cheaper?

Yes. The [completed phase capture](../../benchmark/results/packed-minimum-2026-10-16/phase01/capture.json)
covers the same 24 inputs, with one warmup and three measured calls per policy.
The minimum-scan median improves on every input. At the largest size:

| Family | Seed | Reference ns/edge | Packed ns/edge | Packed/reference |
|---|---|---:|---:|---:|
| Ordered hierarchy | G1 | 7.716 | 1.682 | 0.218 |
| Ordered hierarchy | G2 | 6.742 | 1.698 | 0.252 |
| Shuffled weights | G1 | 8.091 | 1.654 | 0.204 |
| Shuffled weights | G2 | 7.336 | 1.607 | 0.219 |
| Random graph | G1 | 8.939 | 2.216 | 0.248 |
| Random graph | G2 | 8.918 | 2.175 | 0.244 |

Those are 74.8–79.6% reductions in median diagnostic time per minimum-loop
edge. The [complete table](../../benchmark/results/packed-minimum-2026-10-16/phase-analysis01/minimum_scan_per_edge.csv)
retains all sizes, both seeds and all three-call ranges. The packed scan is
much cheaper, but it has not become flat: its median cost per edge still grows
1.39–1.75× between 16,384 and 1,048,576 vertices across these six curves.

Minimum-scan time is divided by `contraction_edges`, the actual number of
iterations through the minimum loop across recursive calls. The broader
`contraction_edge_visits` counter also counts quotient passes and is not the
literal loop denominator. All policies should have the same event count.

![Minimum-scan elapsed time per actual loop edge, with every declared size and both seeds.](figures-primary02/minimum-scan-per-edge.png)

The phase collector records **exclusive elapsed time**. Its nested phases do
not overlap, and its outside-collector residual is retained. This makes the
following mean differences additive. Values are packed minus reference in
ns per N=n+m at 1,048,576 vertices; negative means cheaper:

| Family | Seed | Total | Minimum scan | Query gathering | Other contraction | Mark scattering | All other phases |
|---|---|---:|---:|---:|---:|---:|---:|
| Ordered hierarchy | G1 | −14.539 | −13.658 | −0.170 | −0.419 | −0.136 | −0.156 |
| Ordered hierarchy | G2 | −10.852 | −11.530 | +0.862 | −0.048 | −0.043 | −0.094 |
| Shuffled weights | G1 | −14.755 | −13.946 | −0.368 | −0.144 | −0.089 | −0.209 |
| Shuffled weights | G2 | −13.275 | −12.886 | +0.236 | −0.339 | −0.083 | −0.204 |
| Random graph | G1 | −14.715 | −14.320 | −0.011 | −0.199 | +0.067 | −0.253 |
| Random graph | G2 | −16.637 | −14.401 | −0.670 | −0.583 | −0.192 | −0.791 |

Rounding can introduce 0.001 differences in the displayed sums. The
[exact phase deltas](../../benchmark/results/packed-minimum-2026-10-16/phase-analysis01/phase_deltas.csv)
retain each individual phase, including losses hidden by an aggregate.
Minimum-scan savings account arithmetically for 86.6–106.2% of the diagnostic
total saving. A value above 100% means other phases offset some of that saving;
for example, hierarchy G2 spends more time gathering queries. These diagnostic
wall times are a separate measurement and are not added to the uninstrumented
CPU results.

The remaining costs are now concentrated elsewhere. On the six largest
packed inputs, query gathering consumes 24.1–31.1% of diagnostic elapsed time,
other contraction work 27.2–30.6%, and mark scattering 13.4–15.7%. Together
they account for 68–74%. The minimum scan is now only 6.7–9.0%: eliminating its
remaining time entirely, with everything else fixed, would save at most that
fraction in this diagnostic configuration.

These names map to concrete work. Query gathering finds each edge's ancestor
and registers its two compressed path requests. Mark scattering performs the
two path-maximum lookups and writes the heavy-edge decision. Other contraction
work includes state allocation, component walks, quotient edge counting and
materialization, and cleanup. Their indirect reads and large live working
sets are useful next targets; this capture does not measure cache misses or
identify a unique hardware cause. It supports investigating those costs
before spending the next iteration exclusively on an already much cheaper
minimum scan.

Dividing these remaining phases by their counted workload helps locate the
rise in cost per input. For packed, between 16,384 and 1,048,576 vertices, all
six family/seed curves show the following growth in median diagnostic rates:

| Exclusive phase | Normalization | Growth across the six curves |
|---|---|---:|
| Query gathering | Per verifier query edge | 2.17–2.50× |
| Other contraction | Per contraction input edge | 1.89–2.01× |
| Mark scattering | Per verifier query edge | 1.71–1.98× |
| Minimum scan | Per minimum-loop input edge | 1.39–1.75× |

The [complete rate table](../../benchmark/results/packed-minimum-2026-10-16/phase-rates01/points.csv)
retains all four sizes, both policies and each three-call range; the
[endpoint comparisons](../../benchmark/results/packed-minimum-2026-10-16/phase-rates01/growth.csv)
retain both the 1,024- and 16,384-vertex starting points. The latter is a useful
second comparison, not a replacement for the noisier smallest calls.

These are exclusive elapsed rates from instrumented binaries, not CPU rates
or asymptotic fits. Query gathering includes both LCA lookup and request
registration; scattering includes two path lookups and the final mark. The
contraction denominator merely scales a mixed phase that also includes vertex
work and allocation. Rising rates can reflect memory behavior, changing
mixtures of query paths or component sizes, and other execution costs. For
example, same-block, adjacent-block and middle-block LCA queries do different
amounts of constant-bounded work. This evidence identifies where to investigate
next; it does not isolate a hardware cause or prove a hidden logarithmic loop.

We can separate these two factors algebraically. For a phase, write its mean
time per N as `w × r`, where w is counted events/N and r is mean ns/event.
Between two sizes, split the change symmetrically:

```text
Δ(wr) = Δw × (r₀+r₁)/2 + Δr × (w₀+w₁)/2.
```

The first term records the change in the chosen event count per input; the
second records the change in time per such event. This splits their interaction
equally. It is an exact identity, not a causal model. Using means reconstructed
from integer phase times makes all exclusive phases add back to total elapsed
time. Medians would not preserve that equality.

For packed from 16,384 to 1,048,576 vertices, the four phases above give the
following changes in ns/N. The remaining column includes every other phase
and the outside-collector residual:

| Family | Seed | Total rise | Count term | Rate term | Remaining | Rate term / total |
|---|---|---:|---:|---:|---:|---:|
| Ordered hierarchy | G1 | 24.582 | 0.236 | 23.430 | 0.916 | 95.3% |
| Ordered hierarchy | G2 | 26.327 | 0.245 | 24.359 | 1.723 | 92.5% |
| Shuffled weights | G1 | 22.117 | 0.396 | 20.205 | 1.515 | 91.4% |
| Shuffled weights | G2 | 20.820 | 0.234 | 19.571 | 1.016 | 94.0% |
| Random graph | G1 | 22.478 | 0.340 | 19.058 | 3.079 | 84.8% |
| Random graph | G2 | 22.674 | 0.594 | 18.894 | 3.186 | 83.3% |

Under these declared normalizations, most of the rise enters the **rate term**.
That is more specific than attributing the curve to additional edge visits,
but it is still not a claim that memory stalls explain 83–95% of the rise.
Each rate includes changing internal work per counted event. In particular,
an input-edge denominator does not count every vertex operation or allocation
inside other contraction. Query-path mixtures can change too.

![Descriptive decomposition of the growth in time per input](figures-decomposition01/phase-decomposition.svg)

The [exact decompositions](../../benchmark/results/packed-minimum-2026-10-16/phase-decomposition01/decomposition.csv),
[remaining phases](../../benchmark/results/packed-minimum-2026-10-16/phase-decomposition01/remaining.csv)
and [complete totals](../../benchmark/results/packed-minimum-2026-10-16/phase-decomposition01/totals.csv)
retain both policies, all six family/seed curves, and both starting sizes.
The [mean phase points](../../benchmark/results/packed-minimum-2026-10-16/phase-decomposition01/points.csv)
retain all four sizes. Exact rational columns preserve additivity beyond the
rounding shown here; negative contributions and undefined zero-change shares
are retained by the analysis. These remain instrumented elapsed measurements,
separate from the uninstrumented Google/native CPU curves.

## What does Google Benchmark actually select?

**All 24 actual library curves select N log N.** Each spans eleven powers of
two from n=1,024 to 1,048,576, with N=n+m. Both policies, three families, two
graph seeds and both size orders are retained. The strict checker validated
2,376 native calls, including 792 warmups and 1,584 timed calls, plus all 792
reference certificates and 24 BigO/RMS pairs.

The table contains all 24 CPU fit results, paired by input schedule. Each
coefficient c is in nanoseconds for t = c N log2(N); RMS is the library's
normalized CPU residual, not a confidence interval or R-squared.

| Family | Seed | Size order | Reference coefficient | Packed coefficient | Reference RMS | Packed RMS |
|---|---|---|---:|---:|---:|---:|
| Hierarchy | G1 | ascending | 2.781742 | 2.378230 | 15.31% | 12.47% |
| Hierarchy | G1 | descending | 2.651865 | 2.310668 | 9.15% | 5.84% |
| Hierarchy | G2 | ascending | 2.690483 | 2.203038 | 16.10% | 8.91% |
| Hierarchy | G2 | descending | 3.150321 | 2.232333 | 29.58% | 5.79% |
| Shuffled | G1 | ascending | 2.276071 | 2.017496 | 8.12% | 3.25% |
| Shuffled | G1 | descending | 2.534456 | 2.049554 | 11.44% | 4.49% |
| Shuffled | G2 | ascending | 2.442827 | 2.017928 | 9.55% | 4.27% |
| Shuffled | G2 | descending | 2.513833 | 2.012602 | 11.81% | 9.29% |
| Random | G1 | ascending | 2.539393 | 2.057384 | 8.97% | 3.29% |
| Random | G1 | descending | 2.726663 | 2.152326 | 14.16% | 4.30% |
| Random | G2 | ascending | 2.529740 | 2.181886 | 7.50% | 9.34% |
| Random | G2 | descending | 2.647219 | 2.127805 | 8.79% | 3.12% |

All twelve packed coefficients are lower, by 11.4–29.1%, within this model.
Residual error is lower in eleven pairs, but **random G2 ascending gets worse**:
7.50% becomes 9.34%, even though the implementation is faster. The reference
hierarchy G2 descending RMS reaches 29.58%; its unusually large timing gain
must not be treated as a clean estimate of the representation's effect.
The [complete choices](../../benchmark/results/packed-minimum-2026-10-16/google-analysis01/actual-library-choices.csv)
retain both manual and CPU coefficients. Independent arithmetic reconstructs
all six library model scores from its 33 callback means per curve and matches
every selected model, coefficient and exported RMS.

![Native cost per input, ascending sizes](figures-google01/google-native-time-per-N-ascending.svg)

![Native cost per input, descending sizes](figures-google01/google-native-time-per-N-descending.svg)

Native elapsed and process CPU medians each favor packed at 121/132 positions.
At the individual-call level, elapsed has 706 wins and 86 losses; process CPU
has 710 wins, one tie and 81 losses. The 11 losing median positions on both
clocks are all at or below n=65,536. They include ten hierarchy positions and
the random G2 ascending n=1,024 case, whose elapsed median is 2.76× reference.
All values, warmups and losses remain in the
[raw and derived tables](../../benchmark/results/packed-minimum-2026-10-16/google-analysis01/analysis.json).
The two median-ratio definitions agree on the count of winning positions;
they remain separate measurements, not interchangeable summaries.

At n=1,048,576, the twelve policy comparisons give elapsed median reductions
of 11.6–35.8% and process CPU reductions of 11.9–34.6%. All 72 same-label trial
comparisons win on each clock. These labels match input, callback and iteration
in different processes; they do not make observations simultaneous or independent.

[Elapsed and CPU ratios, ascending](figures-google01/google-native-ratios-ascending.svg)
and [descending](figures-google01/google-native-ratios-descending.svg) retain
all ranges and both median definitions. The library's distinct timer envelope
is shown separately for [ascending](figures-google01/google-library-time-per-N-ascending.svg)
and [descending](figures-google01/google-library-time-per-N-descending.svg) sizes.

### Why the model label persists

The native time/N curves still rise. Across the last doubling, n=524,288 to
1,048,576, packed process CPU time per N increases by 2.7–19.8% across the
twelve family/seed/order curves. The local exponent
log2(t(2N)/t(N)) ranges from 1.038 to 1.260; exactly linear timings would give
1. These describe that interval, not a fitted asymptotic exponent. The
[adjacent-growth table](../../benchmark/results/packed-minimum-2026-10-16/adjacent-growth01/adjacent-growth.csv)
retains **all 480 adjacent intervals**, both policies and both native clocks,
including negative or unusually large local changes.

Google selects the closest zero-intercept model from a finite menu using
process CPU observations. It minimizes squared absolute-duration residuals,
so the longer calls influence selection strongly. Its manual-time coefficient
uses that same CPU-selected model; the exported RMS is CPU-only. N log N
winning this comparison is evidence that these finite timings rise faster
than a constant cost per N. It does not locate an extra algorithmic logarithm.

The earlier four-size screen selected N for two packed G1 curves with custom
native fits. The eleven-size actual Google run does not reproduce those labels.
Those preliminary labels remain in the
[screen model table](../../benchmark/results/packed-minimum-2026-10-16/timing-analysis01/fits.csv);
they are not evidence that some observations should be removed from the full
study. Neither a preferred N fit nor a preferred N log N fit proves the
algorithm's asymptotic complexity.

The implementation evidence supports the narrower conclusion: eliminating a
pair of dependent gathers substantially reduces the minimum-scan cost, while
query gathering, scatter and remaining contraction still get more expensive
per counted event as inputs grow. Their internal operation mix, memory access,
allocation and assertion costs need separate experiments before attribution.
The next isolated intervention composes quotient maps once per vertex to
remove a second dependency from each emitted edge.

## Follow-up: query mix versus table size

The separate, counts-only [LCA diagnostic](../../benchmark/results/lca-branches-2026-10-16/INTERPRETATION.md)
has now completed all 24 inputs with native/sanitizer correctness checks and
independent arithmetic review. From 16,384 to 1,048,576 vertices, queries per
input unit rise only 1.04–3.23%. The middle-block path already handles
97.78–99.08% of queries at the smaller endpoint, increasing to 99.54–99.76%.
Meanwhile, query-weighted sparse-table dimensions grow 56.77–67.71 times.

The selected sparse-table level increases with size, but it remains an index
for two direct reads; the query does not loop over preceding levels. These
observations narrow explanations based on query volume or a large branch-mix
change. They do not measure cache misses or establish why each query costs
more. The 1,024-vertex endpoint is less flat and remains in the complete tables.
The instrumented diagnostic's clocks are unusable for performance conclusions.

A separate [hypothetical mathematical example](FINITE_FIT_EXAMPLE.md) shows
why the finite fit alone cannot establish a logarithmic factor: a function
bounded strictly between N and 2N can still fit N log N better across these
eleven sizes. It uses no measured timings and does not change any actual
Google Benchmark label.

## Scope and evidence

This is the selected experimental configuration on the recorded Apple M3 Max
host, native arm64, AppleClang 15, O3, assertions enabled, no LTO. One sampling
seed and two graph seeds do not estimate the full randomized expectation.
Both graph seeds appear in both size orders in the expanded study, but all
ascending curves precede descending curves; machine history is not randomized.
No KKT cache misses, memory latency or thermal-cleanliness guarantee is inferred.

The source, focused oracle, fixed protocols, raw captures, every failed
attempt, process receipts, exact object hashes and complete analysis tables
remain in the repository. The default public implementation is a separate
configuration. This experiment asks whether a concrete representation change
reduces a measured cost, rather than treating a curve fitter's label as the
optimization target.

Reproducible figures are prepared by
[`plot_results.py`](../../benchmark/packed_minimum/plot_results.py), which
consumes completed analysis CSVs and optionally the actual Google capture.
It reconstructs native plot tables from retained raw rows, verifies hashes,
exports the exact plotted values, and writes PNG plus SVG. The primary, six Google and two-panel decomposition figures passed visual
review. Their exact plotted values were checked against the completed analysis. The first rendering clipped the ratio figure's
title; `figures-primary02` supersedes it with corrected title and panel spacing.
All three plotted-data CSVs are byte-identical between renderings. The original
rendering is retained, and the accepted [figure manifest](figures-primary02/figures.json)
records source and output hashes.
