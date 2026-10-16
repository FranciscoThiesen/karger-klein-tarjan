# Independent adjacent-growth source review

2026-10-16, reviewer `/root/packed_review`.

**PASS for source.** No imports, tests, native jobs or rendering were executed.

| File | SHA-256 |
|---|---|
| `adjacent_growth.py` | `972f8dcdbc94b045646dc26d38deffdf5cde7b8d2dbf92509957d4797e3d3ba4` |
| `test_adjacent_growth.py` | `b771de654f8cc8fd97c802f52c838471dd4451e07dd3e1eafa8a55ae301ff301` |
| `README.md` | `18105d72fbda7c5fe59934f92d5c9ed6dbbaf54f6fa74b68f0c37915c9a17548` |

I checked the native table's actual field construction and manifest fields in
the current `benchmark/packed_minimum/analyze_google.py`. The proposed parser
matches that schema and expects a passed non-native analysis with 2,376 raw
rows, 792 warmups and 528 native-time rows, with no removed or adjusted rows.
It binds the exact selected CSV hash and rejects duplicate CSV headers and
JSON keys. Its stated scope is this already-validated analysis, not a fresh
validation of all native artifacts.

The full matrix has 3 families x 2 graph seeds x 2 size orders x 2 policies x
2 native clocks x 11 sizes = 528 points. Every key is required exactly once;
all corresponding graph fingerprints agree across policies, clocks and
orders. Density, sampling seed, six observations, integer dimensions and
`N=n+m` are checked. Ten adjacent intervals per 48 curves yield all 480 rows.
There is no size subset, fit-driven selection or pooling of size orders.

For each declared doubling, the formulas are correct:

- Time ratio is `t(2N)/t(N)`.
- Time-per-N ratio is exactly half that ratio.
- Local power slope is `log2(t(2N)/t(N))`.
- Linear reference values are 2, 1 and 1.
- The NlogN reference ratio is `2*log2(2N)/log2(N)` and its slope is the
  logarithm of that ratio. It uses graph-element N, not the vertex-only axis.

Ratios use exact fractions of the exported median decimal strings. Median
serialization in the upstream table is floating point; the documentation
properly limits the exactness claim to those exported values. Logarithms are
ordinary floating point. The source's median/N field is cross-checked within
a tight floating-point tolerance and the raw min/max bounds are retained as
validation. These are ratios of separate size medians, not paired trial
ratios. Six nested calls and both orders do not become independent samples.

The script binds its own source and both selected input files, requires a new
output directory, rechecks before and after writing, and retains failed status
on errors. It makes no model-selection, confidence-interval, hardware-cause or
asymptotic claim. The five prepared test groups cover complete linear and
NlogN arithmetic, rational medians, matrix/value corruption, hash mutation,
manifest state and duplicate-header/key failures; execution remains pending.
