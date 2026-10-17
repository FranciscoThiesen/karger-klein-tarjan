# Compose the quotient map once

The composed map earns a place as the next **opt-in experimental baseline for
large instances**. Its advantage is modest and workload-dependent. In the
separate unchanged-parent control at 1,048,576 vertices, it reduces median wall
time by **4.73% for hierarchy, 3.93% for shuffled hierarchy and 0.98% for random
graphs** relative to the accepted packed implementation. It loses on all three
small control inputs. The main screen also retains a **1.20% loss on the largest
G2 random graph**. The default remains unchanged.

This experiment improves one implementation constant. It establishes neither
a new asymptotic bound nor an updated Google Benchmark fit.

The comparison starts from accepted packed commit
`4f5773081e427f98aca41fb094c9e7800ecb288f`. Native timings use AppleClang 15,
ARM64, C++17, `-O3 -march=native`, assertions enabled, no LTO and a 512 MiB stack.
The retained-parallel, packed-minimum, depth-query, compressed-query,
Edge-view and one-eighth-sampling configuration stays fixed.

## One fewer dependent mapping per endpoint

Contraction first maps each original vertex to a component, then each active
component to a compact output ID. Previously every emitted edge followed both
maps for each endpoint:

```cpp
output_u = compact_id[component[u]];
output_v = compact_id[component[v]];
```

The candidate composes those maps once per vertex, after the compact IDs and
exact output reserve are established:

```cpp
for (int v = 0; v < n; ++v)
    component[v] = compact_id[component[v]];
// Output endpoints now use component[u] and component[v] directly.
```

This trades an extra linear vertex pass for fewer dependent lookups in the edge
output pass. It allocates no additional array. Active components have distinct
compact IDs; inactive components may share zero, but no crossing edge touches
an inactive component. Thus the rewrite preserves which edges survive, their
order, endpoint normalization, costs and IDs. Sampling and RNG consumption are
unchanged. The packed minimum scan is unchanged.

The [source and emitted-code review](../../benchmark/results/compose-quotient-2026-10-16/codegen01/review.json)
verifies both KKT call sites, the composition pass and the removed secondary
lookups. This supports the intended mechanism; it does not measure cache misses
or isolate the hardware cause of the timing difference.

## All 24 screen inputs

Each policy process performs one warmup and three measured calls. G1 is graph
seed 19000013 with ascending sizes; G2 is 19000043 with descending sizes. The
sampling seed is 3001. Graph seed and size order are confounded, and matching
repetition labels across processes does not reproduce the same machine state.
The two leaf families have `m=32n`; random graphs have `m=16n`. Normalization
uses `N=n+m`.

Every cell below is **composed median / current-reference median**; lower is
faster. Each row contains both graph seeds, so all 24 inputs and both clocks
remain visible.

| Family | Vertices | G1 wall | G1 CPU | G2 wall | G2 CPU |
| --- | ---: | ---: | ---: | ---: | ---: |
| Hierarchy | 1,024 | 0.7383 | 0.7431 | 0.9870 | 0.9878 |
| Hierarchy | 16,384 | 1.1603 | 1.1603 | 1.0007 | 1.0013 |
| Hierarchy | 262,144 | 0.9690 | 0.9614 | 0.9522 | 0.9522 |
| Hierarchy | 1,048,576 | 0.9487 | 0.9487 | 0.9761 | 0.9760 |
| Shuffled hierarchy | 1,024 | 0.9813 | 0.9807 | 0.9891 | 0.9897 |
| Shuffled hierarchy | 16,384 | 1.0606 | 1.0689 | 0.9853 | 0.9853 |
| Shuffled hierarchy | 262,144 | 0.8759 | 0.8754 | 0.9539 | 0.9539 |
| Shuffled hierarchy | 1,048,576 | 0.9636 | 0.9636 | 0.9480 | 0.9481 |
| Random | 1,024 | 1.0276 | 1.0274 | 0.9734 | 0.9711 |
| Random | 16,384 | 1.0888 | 1.0889 | 1.0003 | 1.0005 |
| Random | 262,144 | 0.8743 | 0.8773 | 0.9749 | 0.9749 |
| Random | 1,048,576 | 0.9776 | 0.9775 | 1.0120 | 1.0119 |

![All screen ratios, both median definitions and trial ranges](figures01/timing-ratios.png)

The separate-median comparison wins 17 of 24 inputs on each clock. The median
of paired ratios wins 16; these are different statistics. There are 22 losing
wall trial comparisons and 21 losing CPU comparisons out of 72 each. G2
hierarchy at 16K changes classification between the two median definitions;
G2 hierarchy and random at 1K change in the opposite direction. All nine
screen inputs losing under either definition are retained in the
[complete loss table](../../benchmark/results/compose-quotient-2026-10-16/independent-arithmetic01/all-case-losses.csv).
The [trial losses](../../benchmark/results/compose-quotient-2026-10-16/independent-arithmetic01/all-trial-losses.csv)
also retain losses inside otherwise winning cases.

All six 262K inputs improve. Five of six million-vertex inputs improve; the
remaining random input loses on both clocks. Small results vary substantially:
the apparent 26% hierarchy win at 1K does not reproduce as a win against the
unchanged parent in the control below. These observations do not establish a
universal crossover or justify a runtime size heuristic.

![Absolute time per input item, including ranges](figures01/native-time-per-N.png)

Absolute medians, means and minimum–maximum ranges are retained for every input
in [times.csv](../../benchmark/results/compose-quotient-2026-10-16/timing-analysis01/times.csv).
The figure shows `time/(n+m)` without treating a finite curve as an asymptotic
proof.

## The unchanged-parent control changes the interpretation

`old_packed` freshly compiles the accepted parent's KKT source and headers;
`reference` builds the preserved packed path in the candidate source tree.
This separate six-input G1 campaign compares both with `composed`. Every cell
is a **wall / CPU** ratio of separate medians.

| Family | Vertices | composed/reference | composed/old_packed | old_packed/reference |
| --- | ---: | ---: | ---: | ---: |
| Hierarchy | 1,024 | 0.9737 / 0.9805 | 1.0929 / 1.0949 | 0.8909 / 0.8955 |
| Shuffled hierarchy | 1,024 | 1.0865 / 1.0858 | 1.1032 / 1.1034 | 0.9849 / 0.9841 |
| Random | 1,024 | 1.1374 / 1.1287 | 1.0686 / 1.0573 | 1.0644 / 1.0675 |
| Hierarchy | 1,048,576 | 0.9872 / 0.9870 | 0.9527 / 0.9525 | 1.0363 / 1.0363 |
| Shuffled hierarchy | 1,048,576 | 0.9497 / 0.9498 | 0.9607 / 0.9609 | 0.9885 / 0.9884 |
| Random | 1,048,576 | 0.9591 / 0.9588 | 0.9902 / 0.9898 | 0.9686 / 0.9686 |

![All three unchanged-parent control comparisons](figures01/control-ratios.png)

At one million vertices, composed beats both baselines in all three median
comparisons on both clocks. Against the old parent, eight of nine large-input
trial comparisons win on each clock; one shuffled-hierarchy trial loses.
Small-input medians lose to the old parent by 9.29%, 10.32% and 6.86% in wall
time, respectively.

The old/reference large wall ratios themselves vary by **+3.63%, −1.15% and
−3.14%**. That matters: the random gain is 4.09% against the current reference
but only 0.98% against the old parent. We retain the smaller, qualified result.
Serial process order, layout and machine state remain possible contributors;
this experiment does not isolate their effects. The complete
[control pairs and ranges](../../benchmark/results/compose-quotient-2026-10-16/control-analysis01/pairs.csv)
remain separate from the primary screen.

## Where the instrumented time moved

The phase build is a diagnostic and is timed separately. At one million
vertices, its exclusive contraction phase decreases in all six cases, by
8.82–17.40% of that phase's reference time. The table gives signed differences
of means in **nanoseconds per `N=n+m`**, with composed minus reference: negative
values are reductions. “Other” includes every remaining phase and time outside
the collector. The exact rational parts sum to the total before rounding.

| Family | Seed | Contraction | Query gather | Other | Total |
| --- | --- | ---: | ---: | ---: | ---: |
| Hierarchy | G1 | −2.783 | −0.795 | −0.744 | −4.322 |
| Shuffled hierarchy | G1 | −2.281 | +0.351 | −0.110 | −2.040 |
| Random | G1 | −1.671 | +0.052 | +0.434 | −1.185 |
| Hierarchy | G2 | −2.087 | +0.082 | +0.202 | −1.804 |
| Shuffled hierarchy | G2 | −1.825 | +0.192 | +0.751 | −0.882 |
| Random | G2 | −1.389 | +0.500 | +1.533 | +0.644 |

![Signed phase contributions for every screen input](figures01/phase-contributions.png)

The contraction phase excludes the separately measured minimum scan. Other
phases can offset its reduction: G2 random ends with a positive total
difference despite reduced contraction time. This is consistent with a useful
local optimization whose whole-solver benefit is limited. The phase readings
are not estimates of cache misses, and their deltas are not substituted for
the uninstrumented timing results.

## Correctness and evidence boundary

The [native and ASan/UBSan gate](../../benchmark/results/compose-quotient-2026-10-16/correctness01/gate.json)
passes the focused oracle, edge-view/retention suites and full-solver checks.
The existing independent Kruskal reference, MSF certificate and exact result
edge-ID comparisons remain in place. The focused oracle verifies the extra
vertex pass occurs exactly on eligible helper calls.

Across the 24 work inputs, old/reference match all 65 counters and composed
matches 64. Its additional `contraction_vertex_visits` total is **12,014,922**,
below the aggregate **12,015,916** contraction-vertex bound; every input has a
positive delta. This explicitly accounts for added work rather than making
the counter definition hide it. The aggregate check is a bound, not an exact
eligibility count.

The [independent arithmetic audit](../../benchmark/results/compose-quotient-2026-10-16/independent-arithmetic01/review.json)
passes with 84 case comparisons, all 85 trial losses across both clocks and
all control comparisons, and 528 signed phase differences. It reconstructs
these from original stdout without importing the runner or analyzer. It does
not independently audit custom fit/residual/endpoint or minimum-scan-per-edge
tables. No observations were removed or adjusted.

The measured evidence supports keeping `KKT_EXPERIMENT_COMPOSE_QUOTIENT_MAP`
as a large-instance experimental baseline for subsequent isolated changes.
It does not support enabling it by default, claiming a new family-wide KKT
crossover against other MST algorithms, or changing the previously reported
Google Benchmark fit.
