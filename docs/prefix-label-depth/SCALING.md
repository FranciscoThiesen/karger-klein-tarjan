# What still grows after prefix labels?

The prefix policy still has rising query-gather cost per examined edge. Between
16,384 and 1,048,576 vertices, mean time per LCA query rises **1.509–1.787×**,
while LCA queries per `N=n+m` rise only **1.010–1.032×**. Reference cost per
query rises 1.716–2.791×. Thus prefix labels remove substantial query cost but do
not make this phase's observed time per input element constant over this range.
This is a descriptive phase result, not an asymptotic classification or a
hardware diagnosis.

I independently read the original stdout, selected capture/receipt hashes and
exported raw records for all 24 inputs. Work contains 144 records across three
policies; phase contains 192 records across reference/prefix. Inputs, build hash,
work contracts and phase-call counts join exactly. Arithmetic uses the mean of
three timed phase calls, excludes each retained warmup from time summaries, and
uses exact fractions before display rounding. All 1,056 exported phase means
were independently reconstructed. No solver, experiment-module import or
rendering was used. This selected audit complements the completed strict native
gates; it does not replace them.

## Gathering: nearly stable volume, increasing aggregate cost

`verifier_v2.cpp:387` does one LCA call per edge in the query-gather loop.
`Q=lca_queries` is therefore an exact count of its examined edges. The phase
also reads endpoints, stores ancestor depths and registers two endpoint requests
with assertions. **Time/Q is the whole gather loop's average, not an isolated
LCA instruction latency.** Reference and prefix have identical Q. The matched
work-derived sufficient label-width bound is at most 34 bits, below 64 for
every input: the source proof guarantees the word path here. This is not a
measured fallback-frequency counter.

G1 is graph seed 19000013, ascending size order; G2 is 19000043, descending.
Sampling seed is 3001 throughout. Seed and size order remain confounded.

| Family / seed | Q/N growth | Reference ns/Q, 16K → 1M | Reference cost growth | Prefix ns/Q, 16K → 1M | Prefix cost growth |
|---|---:|---:|---:|---:|---:|
| Hierarchy / G1 | 1.0106× | 9.267 → 15.907 | 1.716× | 3.177 → 5.677 | 1.787× |
| Hierarchy / G2 | 1.0104× | 6.051 → 16.891 | 2.791× | 2.951 → 5.095 | 1.727× |
| Shuffled / G1 | 1.0212× | 6.665 → 12.944 | 1.942× | 3.177 → 5.643 | 1.776× |
| Shuffled / G2 | 1.0134× | 5.557 → 13.263 | 2.387× | 2.937 → 4.916 | 1.673× |
| Random / G1 | 1.0181× | 6.405 → 11.538 | 1.801× | 3.327 → 5.022 | 1.509× |
| Random / G2 | 1.0323× | 5.464 → 12.512 | 2.290× | 3.037 → 4.836 | 1.592× |

Writing `T/N=(Q/N)(T/Q)` gives an exact multiplicative separation. Prefix
gather's time/N grows 1.537–1.814×. The symmetric additive identity
`Δ(wr)=Δw*(r₀+r₁)/2 + Δr*(w₀+w₁)/2`, with `w=Q/N` and `r=T/Q`, assigns
**93.5–98.2% of this phase's own ns/N increase** to the aggregate rate term.
This does not attribute that share of the whole solver's increase, or establish
why the rate changes. Constant-time code can have changing measured costs;
the surviving accesses, request mix, assertions and machine history remain
possible contributors. These observations do not show a hidden logarithmic
loop or prove a cache explanation.

The tiny endpoint is retained. It produces materially different conclusions:

| Family / seed | Q/N growth, 1K → 1M | Reference ns/Q growth | Prefix ns/Q growth |
|---|---:|---:|---:|
| Hierarchy / G1 | 1.0719× | 0.839× | 0.661× |
| Hierarchy / G2 | 1.0384× | 3.225× | 1.678× |
| Shuffled / G1 | 1.1588× | 0.652× | 1.884× |
| Shuffled / G2 | 1.0954× | 2.489× | 1.616× |
| Random / G1 | 1.0900× | 2.107× | 1.667× |
| Random / G2 | 1.1923× | 2.272× | 1.670× |

Hierarchy G1 starts at 18.963 ns/Q in reference and 8.589 ns/Q in prefix;
reference shuffled G1 starts at 19.837 ns/Q. Their high 1K values explain the
falling endpoint ratios. They remain in all tables; no causal explanation is
inferred or samples removed. Four sizes and nested repetitions are insufficient
to distinguish a persistent transition from process-history variability.

## Marking and the remaining contraction work

For all 24 work inputs, `verifier_queries = 2*lca_queries`. In this loop-free
corpus, mark scattering performs two endpoint lookups per examined edge
(`verifier_v2.cpp:410`). Its denominator below is that endpoint count; its time
also includes endpoint/ancestor reads, maximum comparison and marking. It is
not a pure lookup latency. Endpoint count/N grows by the same factor as Q/N.

Contraction time is exclusive of `minimum_scan` because the phase collector
charges nested phases separately. `contraction_edges` counts each helper's
input edges once, while the remaining contraction phase includes vertex walks,
degree/output passes, allocation, destruction and map composition. Its ns/input
edge is therefore **only a scale denominator**, not the cost of one uniform
operation. Input edges/N rise 1.0017–1.0086×; counted vertex visits per input
edge actually fall 0.1–1.0%. That makes an exploding count of those operations
an unlikely description of this interval, while leaving their changing mix and
cost unresolved.

| Family / seed | Mark ns/endpoint growth, reference | Mark growth, prefix | Other contraction ns/input-edge growth, reference | Contraction growth, prefix |
|---|---:|---:|---:|---:|
| Hierarchy / G1 | 1.700× | 1.234× | 1.168× | 1.088× |
| Hierarchy / G2 | 2.161× | 2.006× | 1.693× | 1.685× |
| Shuffled / G1 | 1.587× | 1.895× | 1.321× | 1.769× |
| Shuffled / G2 | 1.737× | 1.780× | 1.594× | 1.765× |
| Random / G1 | 1.347× | 1.541× | 1.327× | 1.555× |
| Random / G2 | 1.802× | 1.751× | 1.634× | 1.690× |

At 1M, in the prefix instrumented runs, other contraction accounts for
30.3–33.3% of mean total elapsed time, marking for 16.8–22.0%, and gathering
for 11.8–14.5%. These are useful remaining targets. They are diagnostic shares,
not predictions of an optimization's effect on an uninstrumented run. No new
fit, candidate acceptance or benchmark release follows from this arithmetic.

## Separate full-solver measurements

The uninstrumented timing capture was independently re-read as a separate data
source: all 192 original records, the same 24 graph identities/build, both native
clocks, and all 96 exported time points. These values are **medians of three
whole-solver timed calls**, whereas the phase results above are means from
different instrumented processes. Neither clock nor aggregation is pooled.

| Family / seed | Reference elapsed T/N growth, 16K → 1M | Reference CPU growth | Prefix elapsed growth | Prefix CPU growth |
|---|---:|---:|---:|---:|
| Hierarchy / G1 | 1.867× | 1.837× | 1.614× | 1.607× |
| Hierarchy / G2 | 1.867× | 1.855× | 1.563× | 1.560× |
| Shuffled / G1 | 1.837× | 1.825× | 1.554× | 1.555× |
| Shuffled / G2 | 1.728× | 1.727× | 1.547× | 1.546× |
| Random / G1 | 1.801× | 1.794× | 1.626× | 1.615× |
| Random / G2 | 1.659× | 1.659× | 1.580× | 1.577× |

Thus the whole-solver finite-range curve is flatter under prefix on all six
inputs, but its normalized cost still rises **54.6–61.5% in process CPU time**
over this interval. This agrees qualitatively with remaining per-event growth;
the phase decomposition is not a causal accounting of the separate native run.

The full 1K→1M range is also retained in the linked table. In particular, prefix
random G1 has a high tiny native baseline and its normalized elapsed/CPU costs
fall to **0.547× / 0.608×**. The other five prefix native elapsed ratios are
1.620–1.910×, and CPU ratios 1.618–1.897×. This native anomaly differs from the
phase-capture tiny anomalies above; transferring one capture's explanation to
the other would be unwarranted.

Reproduction and full retained evidence:

- [Standalone arithmetic script](../../benchmark/results/prefix-label-depth-2026-10-16/scaling-diagnosis01/kkt-prefix-scaling-diagnosis.py)
- [All four sizes: 144 phase/work points](../../benchmark/results/prefix-label-depth-2026-10-16/scaling-diagnosis01/all-points.csv)
- [Both endpoint ranges: all 72 comparisons with exact factors](../../benchmark/results/prefix-label-depth-2026-10-16/scaling-diagnosis01/all-endpoints.csv)
- [All 1,056 phase means and shares](../../benchmark/results/prefix-label-depth-2026-10-16/scaling-diagnosis01/all-phase-composition.csv)
- [Input/output hash record](../../benchmark/results/prefix-label-depth-2026-10-16/scaling-diagnosis01/analysis.json)
- [Separate native timing reconstruction script](../../benchmark/results/prefix-label-depth-2026-10-16/scaling-diagnosis01/kkt-prefix-full-solver-scaling.py)
- [All 96 native time points](../../benchmark/results/prefix-label-depth-2026-10-16/scaling-diagnosis01/native-timing-points.csv)
- [Both native clocks and endpoint ranges: 48 rows](../../benchmark/results/prefix-label-depth-2026-10-16/scaling-diagnosis01/native-timing-endpoints.csv)
- [Native timing input/output hash record](../../benchmark/results/prefix-label-depth-2026-10-16/scaling-diagnosis01/native-timing-analysis.json)
- [Report binding and independently checked word bounds](../../benchmark/results/prefix-label-depth-2026-10-16/scaling-diagnosis01/REPORT_BINDINGS.json)
