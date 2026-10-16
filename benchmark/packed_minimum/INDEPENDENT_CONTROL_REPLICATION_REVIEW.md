# Independent six-order control review

**Arithmetic PASS, 2026-10-16.** Independently parsed all eighteen raw stdout
files from the completed `control-replication01` capture. Their 72 records
match the retained raw export exactly. Recomputed all 36 process/clock
summaries, 36 block/comparison/clock summaries and six balanced summaries
directly from the original integer nanoseconds; all results agree.

The repeated units are six fresh processes per policy. Each process contains
one excluded warmup and three retained timing calls on the same graph. Neither
54 timed calls nor the six orders are independent graph samples.

The original 5.5% elapsed reference penalty is not consistently reproduced.
Old/reference ratios of process medians span 0.9596205–1.0459962 elapsed and
0.9599323–1.0450764 CPU. Two blocks favor reference and four favor old source.
The ratio of separate medians over six process medians is 0.9960909 elapsed
and 0.9958367 CPU; median block ratios are 0.9864669 and 0.9890307. These distinct
statistics must not be conflated or called formal equivalence evidence.

Packed/old separate-process-median ratios are 0.8081418 elapsed and 0.8079004
CPU. Packed/reference ratios are 0.8049827 and 0.8045368. Packed wins against
both references in all six blocks and all eighteen matched trial pairs on
each clock. All position/block variability remains in the published tables.

## Qualified expansion assessment

The prospective protocol's no-unexplained-reference-regression criterion
initially stopped expansion. The balanced replication does not prove equal
baseline performance, but shows the fixed 5.5% penalty does not persist
consistently. The roughly 19% packed gain survives the exact unchanged parent
in every block. Together with the complete primary screen and independently
verified targeted phase reduction, this supports the root's qualified release
of the predeclared 24 actual-Google curves.

Keep the original control and replication as separate observations. Report
future labels for the exact freshly measured configurations and preserve the
baseline caveat. The fixed balanced order cannot uniquely assign variation to
frequency, temperature, allocation, cache effects or code layout. No hardware
cause, zero-effect equivalence test or population confidence interval follows.
