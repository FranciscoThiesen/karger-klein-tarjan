# Independent review of the primary packed-minimum screen

Reviewed the completed `timing01` capture's `timing-analysis01` CSVs on
2026-10-16. This was a read-only arithmetic review during the separate control
and phase campaign: no native execution, plotting or benchmark reruns.

## Arithmetic result: PASS

Reconstructed all 48 case/clock summaries directly from the exact numerator
and denominator nanoseconds in `pairs.csv`. Both ratios, both policy medians
and the per-case win/loss counts agree exactly.

Independently recomputed all 144 fit rows from those nanoseconds using ordinary
unscaled, zero-intercept least squares, without calling the analyzer's fit
implementation. Every coefficient and normalized RMS agrees within relative
tolerance 2e-13. The analyzer uses a scaled basis; this independent calculation
checks its numerical conversion as well as each grouping and aggregation.

For each clock:

- Separate-median case ratios win on 19/24 inputs; median-paired ratios win on
  18/24. Hierarchy G1 at 16,384 vertices is the differing input.
- Individual trial ratios win on 54/72 pairs. All 18 largest-input pairs win.
- Largest-size elapsed reductions are 17.8337–21.9321%; process CPU reductions
  are 17.9668–22.0919%. Round the latter to 18.0–22.1%, not 17.8–21.9%.
- All five separate-median case losses occur at 1,024 vertices or, for shuffled
  G1, 16,384 vertices. The largest loss is random G1 at 1,024: 2.108 elapsed
  and 2.285 process CPU ratios.

Each of the three fit aggregations gives the same choices on both clocks:
all six reference curves prefer N log N; packed prefers N only for G1 shuffled
and random, while its other four curves prefer N log N. These are independent
two-model comparisons on four sizes, not actual Google Benchmark output.

## Interpretation and expansion recommendation

The approximately 20% improvement on all six largest inputs is a substantial
implementation signal, with all counted work unchanged. It supports the
predeclared eleven-size, crossed-order actual Google stage, conditional on the
fresh old-source control and targeted phase checks. The four-point N labels
are not the reason to expand and are not sufficient scaling evidence.

Keep every small-input loss. The slow G1 starting points can make endpoint
time/N growth misleadingly flat or falling. Packed process CPU time/N still
grows by 2.06–2.13 times over the G2 endpoints. No claim that the full curve is
linear, or that memory latency alone caused its prior shape, follows here.

The primary screen confounds graph seed with size order. The planned expansion
crosses both orders with both same seeds; its curves and actual library labels
must be reported separately. This remains a within-KKT intervention, with no
new comparison against an equally optimized Borůvka implementation.

## Subsequent old-source control: expansion condition unresolved

Independently reconstructed all 36 `control-analysis01/cases.csv` summaries
from its 108 paired rows; arithmetic agrees. On the largest shuffled G1 input,
old/reference is 0.948066 elapsed and 0.948962 process CPU by separate medians:
the refactored reference is 5.48% and 5.38% slower, respectively. Every trial
points in the same direction. Packed/old remains 0.811038 and 0.810890, so a
substantial gain survives but the reference-equivalence premise does not.

Do not release the expanded/actual Google stage while that regression remains
unexplained. Recommended a separate six-permutation fixed-input replication
with unchanged binaries and one warmup plus three timed calls per fresh child.
Keep all six blocks, process positions, calls and losses. This balances position
and directed adjacency without pooling or replacing the original control.
