# Independent phase-growth arithmetic review

The script and four synthetic test groups received independent source review
from `/root/packed_runner` before execution. That review confirmed the exact
symmetric product identity, means/residual additivity, complete matrix and
negative/zero-change handling. The synthetic tests are still deferred to the
quiet window; do not present them as executed.

Root executed the real stdlib analysis into `phase-decomposition01` in 0.261 s,
exit zero, tool chunk `a34798`. This was selected small-file arithmetic, not a
native benchmark or full build-validation sweep.

A second independent short stdlib calculation then read the original
`phase-analysis01/all_raw_rows.json`, `work-analysis01/work.csv` and the three
endpoint tables. It did not import the decomposition script. It reconstructed
each three-call mean as a Fraction of original integer nanoseconds, joined
the event counts with both graph fingerprints, and recomputed all 96 splits,
408 remaining-phase deltas and 24 total comparisons. Every exact-rational
value agreed, including total additivity. This check completed in 0.166 s,
exit zero, tool chunk `ca28a7`.

Packed 16K-to-1M results, in mean diagnostic ns/N:

| Family | Graph seed | Total rise | Four-phase count term | Four-phase rate term | Remaining |
|---|---:|---:|---:|---:|---:|
| leaf_hierarchy4 | 19000013 | 24.581547 | 0.235666 | 23.430202 | 0.915679 |
| leaf_hierarchy4 | 19000043 | 26.326925 | 0.244950 | 24.359203 | 1.722773 |
| leaf_shuffled4 | 19000013 | 22.116960 | 0.396268 | 20.205264 | 1.515428 |
| leaf_shuffled4 | 19000043 | 20.820305 | 0.233907 | 19.570796 | 1.015602 |
| gnm_random | 19000013 | 22.477586 | 0.340115 | 19.058331 | 3.079139 |
| gnm_random | 19000043 | 22.674011 | 0.594050 | 18.893796 | 3.186165 |

The four rate terms constitute 83.3280–95.3162% of the total rise under the
declared event normalizations. This is a descriptive allocation of an exact
product difference, not a percentage attributable to hardware. Rate includes
uncounted internal work and changing query/component mixes. Contraction input
edges are only a scale denominator for a phase containing vertex work and
allocation. All other phases and outside residual remain explicitly present.
No native CPU decomposition, asymptotic fit or causal identification follows.

Verdict: PASS for exact endpoint arithmetic and the qualified report table.
