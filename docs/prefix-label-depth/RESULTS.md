# Prefix labels: a faster experimental KKT baseline

**Prefix labels are selected as the next experimental baseline for the full
Google Benchmark sweep.** Correctness, exact work accounting, timing, phase,
unchanged-source controls and independent arithmetic passed. This selection
does not change the public default.

The primary screen wins **23/24 cases under both median definitions on both
clocks**, and 68/72 trial comparisons on each clock. All six million-vertex
inputs win every trial; their separate wall medians improve **14.50–25.63%**
against the fresh reference. One small case is a substantial loss: G1 random
at 1,024 vertices takes 2.9487 times the reference wall median and 2.6367 times
its CPU median. That result is retained, not explained away. At 1,048,576
vertices, all three G1 control inputs also beat both the fresh reference and
the old-parent build in every trial on both clocks. Separate wall medians
improve **22.62%, 18.81% and 9.81%** against old parent for hierarchy,
shuffled hierarchy and random, respectively. These large-input results justify
the next experiment; small-input anomalies limit any broader claim.

This four-size experiment is **not Google Benchmark complexity output**.
The last completed Google comparison remains the earlier packed/reference
campaign, where all 24 curves selected N log N. No new prefix Google fit or
asymptotic conclusion follows from this screen.

## What changed

The candidate gives each auxiliary-tree vertex a 16-byte record: a 64-bit path
code and a 64-bit mask of completed tree-edge boundaries. For a helper whose
paths all fit, an LCA-depth query loads its two endpoint records and counts
shared boundaries within their common code prefix. Variable-length sibling
codes are prefix-free; the boundary intersection handles both partial sibling
codes and equal zero-padded ancestor/descendant codes.

The two record addresses derive directly from the query vertices. The old
query instead follows Euler positions, block masks, nested microtables and,
when needed, sparse-table cells. The representation changes the query's
address dependencies; this is not a measurement of cache misses or realized
memory-level parallelism.

Crucially, the experiment **always builds the original depth helper first**.
It then performs two additional complete tree traversals, retaining 16V bytes
of labels and temporarily allocating 8V bytes of leaf weights for a helper of
V vertices. If any path needs more than 64 bits, the whole helper uses the old
query. Scratch destruction is inside label construction; all added storage,
construction and destruction remain timed. The existing graph order, edge IDs,
RNG consumption, retained-parallel contraction, packed minima and composed
quotient mapping stay fixed. Boundary minima, active bytes and first-visit
records are absent.

The [independent emitted-code review](../../benchmark/results/prefix-label-depth-2026-10-16/codegen01/INDEPENDENT_REVIEW.md)
confirms both verifier overloads' unconditional old construction, word branch,
overflow fallback and two complete label traversals. It also bounds attribution:
the word sequence is inlined, while the old RMQ query is out of line. The
measured intervention includes that call/inlining and layout difference.
Old-parent and fresh-reference verifier objects differ only in two assertion
source-line immediates; all other inspected instruction words match. Even that
is not a guarantee of equal elapsed time.

Native settings are the exact composed/depth parent
`92ff6eb3e4cc33e1d082f0b05f1985465314aa23`, AppleClang 15 on ARM64,
C++17, `-O3 -march=native`, assertions enabled, no LTO and a 512 MiB stack.
The plain build record is bound by SHA-256
`45935beafe2dc26f0c29c6feff66caf6123ec7dcb1f20c4fcdc0f3f0d4a7ac26`.
Timed/full-solver inputs are loop-free undirected graphs with distinct weights
in the represented integer domain; broader focused-helper cases do not widen
that solver contract.

## All 24 primary inputs

G1 is graph seed 19000013 with ascending sizes; G2 is 19000043 with descending
sizes. Sampling seed 3001 is fixed. Seed and size order are confounded.
Hierarchy families use `m=32n`; random uses `m=16n`; all normalization uses
`N=n+m`. Each policy runs in its own process with one warmup and three measured
calls. Matched trial labels do not reproduce the same machine state.

All ratios are prefix/reference, lower being faster. **P** is the median of
three paired trial ratios; **S** is the ratio of separate duration medians.
Both are shown, with no confidence intervals. **B** is the sufficient label bit
bound derived from matched work counters, discussed below.

| Family | Seed | Vertices | Wall P | Wall S | CPU P | CPU S | B |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Hierarchy | G1 | 1,024 | 0.9095 | 0.9232 | 0.9097 | 0.9218 | 16 |
| Hierarchy | G1 | 16,384 | 0.8806 | 0.8791 | 0.8809 | 0.8791 | 24 |
| Hierarchy | G1 | 262,144 | 0.8347 | 0.8382 | 0.8344 | 0.8377 | 30 |
| Hierarchy | G1 | 1,048,576 | 0.7657 | 0.7598 | 0.7970 | 0.7690 | 34 |
| Hierarchy | G2 | 1,024 | 0.8927 | 0.8778 | 0.8934 | 0.8783 | 16 |
| Hierarchy | G2 | 16,384 | 0.8881 | 0.8887 | 0.8876 | 0.8891 | 24 |
| Hierarchy | G2 | 262,144 | 0.8321 | 0.8321 | 0.8321 | 0.8321 | 32 |
| Hierarchy | G2 | 1,048,576 | 0.7601 | 0.7437 | 0.7565 | 0.7478 | 34 |
| Shuffled hierarchy | G1 | 1,024 | 0.8382 | 0.8245 | 0.8443 | 0.8247 | 14 |
| Shuffled hierarchy | G1 | 16,384 | 0.8973 | 0.8973 | 0.8961 | 0.8961 | 22 |
| Shuffled hierarchy | G1 | 262,144 | 0.8101 | 0.8101 | 0.8148 | 0.8278 | 30 |
| Shuffled hierarchy | G1 | 1,048,576 | 0.7546 | 0.7589 | 0.7628 | 0.7639 | 34 |
| Shuffled hierarchy | G2 | 1,024 | 0.9054 | 0.9131 | 0.9093 | 0.9173 | 16 |
| Shuffled hierarchy | G2 | 16,384 | 0.9094 | 0.8975 | 0.9095 | 0.8976 | 22 |
| Shuffled hierarchy | G2 | 262,144 | 0.8132 | 0.8297 | 0.8135 | 0.8257 | 30 |
| Shuffled hierarchy | G2 | 1,048,576 | 0.8034 | 0.8034 | 0.8038 | 0.8038 | 34 |
| Random | G1 | 1,024 | 2.9163 | 2.9487 | 2.6041 | 2.6367 | 16 |
| Random | G1 | 16,384 | 0.9151 | 0.9139 | 0.9157 | 0.9146 | 24 |
| Random | G1 | 262,144 | 0.8053 | 0.8023 | 0.8089 | 0.8089 | 28 |
| Random | G1 | 1,048,576 | 0.8142 | 0.8251 | 0.8170 | 0.8238 | 32 |
| Random | G2 | 1,024 | 0.9175 | 0.9094 | 0.9205 | 0.9149 | 14 |
| Random | G2 | 16,384 | 0.8976 | 0.8975 | 0.8981 | 0.8984 | 22 |
| Random | G2 | 262,144 | 0.8488 | 0.8325 | 0.8488 | 0.8324 | 30 |
| Random | G2 | 1,048,576 | 0.8588 | 0.8550 | 0.8582 | 0.8542 | 32 |

There are four losing trial pairs on each clock, in these exact positions:

| Family | Seed | Vertices | Trial | Wall ratio | CPU ratio |
| --- | --- | ---: | ---: | ---: | ---: |
| Random | G1 | 1,024 | 1 | 2.8554 | 2.5988 |
| Random | G1 | 1,024 | 2 | 2.9163 | 2.6041 |
| Random | G1 | 1,024 | 3 | 3.1141 | 2.7607 |
| Shuffled hierarchy | G1 | 16,384 | 1 | 1.0023 | 1.0024 |

The small random regression cannot be assigned to fallback: its independently
derived sufficient width bound is 16, below 64. That rules out one mechanism;
it does not identify the actual cause. Its G2 counterpart wins, so graph/seed,
order, machine history and compiler/layout effects remain relevant limits.

[All case statistics](../../benchmark/results/prefix-label-depth-2026-10-16/timing-analysis01/cases.csv),
[all exact trial ratios](../../benchmark/results/prefix-label-depth-2026-10-16/timing-analysis01/pairs.csv),
and [complete raw records](../../benchmark/results/prefix-label-depth-2026-10-16/timing-analysis01/all_raw_rows.json)
retain the warmups and complete screen.

![All 24 timing comparisons, both clocks and both median definitions](../../benchmark/results/prefix-label-depth-2026-10-16/figures02/timing-ratios.png)

![Native elapsed time per N for all 24 inputs](../../benchmark/results/prefix-label-depth-2026-10-16/figures02/native-time-per-N.png)

## Correctness and exact added work

The completed native/ASan+UBSan gate passed 88 owned commands: 10 positive
executions and two expected compiler rejections for missing macro prerequisites.
The focused oracle checked 504 trees and 6,276,084 queries per policy, including
432 eligible and 72 fallback trees, maximum tree depth 2,047, exact 64/overflow 65,
root/ancestor/leading-zero cases and explicit boundary words. It also checked
201 widths, 66 masks, 84 append cases and 4,289 scalar queries. The positional
suite covers 1,248 cases; the full solver preserves 1,344 exact result records
per profile, with independent certification. All declared runtime outputs and
work contracts passed the native/sanitizer gate.

For each constructed helper, the candidate adds exactly **3V initialized
scalar slots and 2V scan visits**. Other 63 fields stay exact, including
`lca_calls` and `lca_queries`; old-parent/reference remain equal on all 65.
Across one matched call for each of the 24 inputs, cumulative V is 1,020,328,
so added initialization is 3,060,984 and added scans are 2,040,656. These are
logical-work totals, not memory-byte or peak-live measurements. Both warmup and
measured work calls satisfy the same contract.

The table's bound is
`B=ceil(log2(input_n))+2*path_max_height`. Each auxiliary tree has no more leaves
than the original input has vertices. The reviewed label construction then
makes B <= 64 sufficient for every helper to use word queries. All 24 inputs have
positive LCA construction and B in 14..34. This is a source-derived guarantee
from exact matched work counts, **not measured maximum label width or measured
fallback frequency**. A larger bound would be inconclusive rather than proof
of fallback.

[Gate](../../benchmark/results/prefix-label-depth-2026-10-16/correctness01/gate.json),
[work totals](../../benchmark/results/prefix-label-depth-2026-10-16/work-analysis01/prefix_totals.csv),
[all 24 width-bound rows](../../benchmark/results/prefix-label-depth-2026-10-16/work-analysis01/word_path_bound.csv),
and [source proof](../../benchmark/prefix_label_depth/provenance/candidate/DESIGN.md).

## Separate phase evidence

The phase capture and strict analysis passed: 48 children and 192 rows. At 1,048,576
vertices, query-gather mean time falls in all six cases, to 30.17–43.60% of
reference. Construction mean time rises in all six, to 1.4158–1.8599 times reference. The signed changes below
are candidate minus reference, in nanoseconds per N, from separate instrumented
runs; they are not components of the primary uninstrumented median ratios.

| Family | Seed | LCA build Δ | Query gather Δ | Mark scatter Δ |
| --- | --- | ---: | ---: | ---: |
| Hierarchy | G1 | +0.15397 | −11.40530 | +0.93267 |
| Shuffled hierarchy | G1 | +0.03264 | −7.94469 | +0.77375 |
| Random | G1 | +0.04678 | −6.71475 | +0.33931 |
| Hierarchy | G2 | +0.08076 | −13.15051 | −0.71861 |
| Shuffled hierarchy | G2 | +0.03414 | −9.07787 | +0.05562 |
| Random | G2 | +0.04531 | −7.91494 | −0.19325 |

Mark scatter is unchanged source and has mixed signed changes. Untouched
contraction also varies: the largest G1 shuffled case has a residual-contraction
ratio of 1.1014, adding 1.27640 ns/N, while its minimum scan is 1.0994 times
reference. These changes remain in the complete signed decomposition. Do not interpret
those differences as a new path-max algorithm or a measured cache cause. The
candidate's two sequential `lca_build` entries are counted and timed together:
phase-entry counts double there, while logical `lca_calls` stay equal. No phase
time is divided by two. All 20 instrumented phases, the outside-collector
residual and the total remain in the
[phase tables](../../benchmark/results/prefix-label-depth-2026-10-16/phase-analysis01/phase_deltas.csv).
The total is not an additional exclusive phase. Independent arithmetic checked
all 528 signed rows and their additive totals.

![Signed phase contributions for the complete 24-input screen](../../benchmark/results/prefix-label-depth-2026-10-16/figures02/phase-contributions.png)

## Unchanged-source controls

The control completed 18 children and 72 rows. It covers G1 at 1,024 and
1,048,576 vertices for all three families, with old parent, fresh reference
and prefix, one warmup and three measured calls each. P and S retain the
definitions above; all three comparisons are shown.

| Family | Vertices | Clock | Old/ref P | Old/ref S | Prefix/ref P | Prefix/ref S | Prefix/old P | Prefix/old S |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Hierarchy | 1,024 | Wall | 2.6197 | 2.6197 | 0.8688 | 0.8688 | 0.3316 | 0.3316 |
| Hierarchy | 1,024 | CPU | 2.6004 | 2.6215 | 0.8696 | 0.8696 | 0.3350 | 0.3317 |
| Shuffled hierarchy | 1,024 | Wall | 1.0377 | 1.0408 | 0.8818 | 0.8818 | 0.8583 | 0.8473 |
| Shuffled hierarchy | 1,024 | CPU | 1.0387 | 1.0400 | 0.8823 | 0.8823 | 0.8582 | 0.8483 |
| Random | 1,024 | Wall | 1.0271 | 1.0271 | 0.9449 | 0.9494 | 1.0050 | 0.9244 |
| Random | 1,024 | CPU | 1.0243 | 1.0243 | 0.9457 | 0.9473 | 1.0067 | 0.9248 |
| Hierarchy | 1,048,576 | Wall | 1.0223 | 1.0325 | 0.8029 | 0.7990 | 0.7738 | 0.7738 |
| Hierarchy | 1,048,576 | CPU | 1.0156 | 1.0333 | 0.8024 | 0.7994 | 0.7737 | 0.7737 |
| Shuffled hierarchy | 1,048,576 | Wall | 1.0084 | 1.0218 | 0.8191 | 0.8296 | 0.7955 | 0.8119 |
| Shuffled hierarchy | 1,048,576 | CPU | 1.0087 | 1.0281 | 0.8193 | 0.8350 | 0.7997 | 0.8122 |
| Random | 1,048,576 | Wall | 0.9720 | 0.9766 | 0.8776 | 0.8809 | 0.8938 | 0.9019 |
| Random | 1,048,576 | CPU | 0.9736 | 0.9781 | 0.8774 | 0.8816 | 0.8937 | 0.9014 |


At the largest size, old-parent/reference separate wall ratios range from
0.9766 to 1.0325. Prefix wins against both builds despite that drift. At 1,024
hierarchy vertices, however, old parent is about 2.62 times the fresh reference;
the apparent 67% prefix/old gain there cannot be cleanly attributed to labels.

The primary tiny random regression does not recur as a case-level loss against
the fresh reference in this control. That does not replace the primary result.
It also exposes why both median definitions matter: tiny random prefix/old
wins by separate medians but loses by paired medians on both clocks. Every
losing prefix control trial is below; all are G1 random at 1,024 vertices.

| Comparison | Trial | Wall ratio | CPU ratio |
| --- | ---: | ---: | ---: |
| Prefix/reference | 2 | 1.0488 | 1.0487 |
| Prefix/old parent | 2 | 1.0211 | 1.0238 |
| Prefix/old parent | 3 | 1.0050 | 1.0067 |

Per clock, prefix/reference wins 17/18 control trial pairs and all six cases
under both summaries. Prefix/old wins 16/18 trials, all six cases by S and five
by P. Old-parent/reference itself loses 14/18 trials and five of six cases
under both summaries. The complete
[control cases](../../benchmark/results/prefix-label-depth-2026-10-16/control-analysis02/cases.csv)
and [trial pairs](../../benchmark/results/prefix-label-depth-2026-10-16/control-analysis02/pairs.csv)
preserve those unchanged-source losses too.

![All six controls, both clocks, all three comparisons and both median definitions](../../benchmark/results/prefix-label-depth-2026-10-16/figures02/control-ratios.png)

The consistent large-input gains support selecting prefix for the next
experimental baseline. The tiny anomalies, one machine, two graph seeds,
seed/order confounding and assertion-enabled configuration prevent calling
this a universal improvement. No public default is changed.

## What this does not settle

The four-size custom fits, residuals and endpoint ratios are descriptive only;
they are not an actual Google Benchmark run, confidence intervals or a proof of
linear elapsed-time scaling. A possible reduction in query cost does not by
itself explain the earlier N log N fit. The retained reference preprocessing
also prevents interpreting this as elimination of all table construction.

This is a within-KKT comparison. An eventual compacting-Borůvka comparison must
share the accepted packed/composed contraction optimizations, label retained
versus deduplicated variants clearly and use the same assertion configuration.
The assertion-ablation experiment is separately pending. No new competitor
ranking, default change, novelty claim or hardware-causal conclusion is made.

## Evidence and retained failures

The [independent arithmetic audit](../../benchmark/results/prefix-label-depth-2026-10-16/arithmetic01/review.json)
passed from the archived raw records. It verified all 24 work inputs, 84
case comparisons across clocks and policy pairs, 252 trial pairs and 528 signed
phase differences. Its [loss export](../../benchmark/results/prefix-label-depth-2026-10-16/arithmetic01/all-trial-losses.csv)
retains all 42 losing trial comparisons, including unchanged-source controls;
[case losses](../../benchmark/results/prefix-label-depth-2026-10-16/arithmetic01/all-case-losses.csv)
retain all 14 entries losing under at least one median definition.

The initial control analysis invocation failed because it supplied the
unsupported `--work` option, which applies only to phase analysis. That failed
`control-analysis01` invocation is preserved; `control-analysis02` analyzes
the same completed capture. There was no control rerun or data replacement.

All four figures above are from `figures02`, which passed
[root visual QA](../../benchmark/results/prefix-label-depth-2026-10-16/figures02/ROOT_VISUAL_REVIEW.json).
The earlier `figures01` is retained with its failed visual review: bottom-row
axis labels and the footer legend needed more separation in the time-per-N
figure. The rerender changed layout, not measurements. The figures preserve
all cases, both clocks, trial ranges, losses and signed phase changes.

The [execution status](../../benchmark/prefix_label_depth/ACTUAL_STATUS.md),
[frozen protocol](../../benchmark/prefix_label_depth/PROTOCOL.md)
and [figure manifest](../../benchmark/results/prefix-label-depth-2026-10-16/figures02/figures.json)
record the completed gates and provenance. The full prefix Google sweep and
the separate assertion-ablation outcomes remain pending.
