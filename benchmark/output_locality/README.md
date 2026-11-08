# Whole-solver degree-packing experiment

The [protocol](PROTOCOL.md) declares the policy, fixed matrix, complete timed
cost boundary and acceptance screen. This opt-in candidate is implemented in
[`experimental_vertex_layout.hpp`](../../kkt/experimental_vertex_layout.hpp).
It does not change KKT's default policy or any older comparison benchmark.

The native harness uses the new `kkt_edge_ids` vector API for all three arms.
It compares direct solve, identity-copy-plus-solve, and
degree-pack-plus-solve. The latter includes degree counting, mapping, copying,
relabeling, allocation and temporary-input destruction. The public result is
validated outside the measured interval against an independent exact MST.

Build and validate (fresh destinations are required):

```sh
python3 benchmark/output_locality/build.py \
  --binaries .build/output-locality-fresh \
  --receipt /tmp/output-locality-build-fresh
```

Run the two selected-policy campaigns sequentially on the same host, with other
benchmark jobs stopped. Replace every example destination with a fresh path:

```sh
python3 benchmark/output_locality/run.py \
  --build /tmp/output-locality-build-fresh/BUILD.json \
  --output /tmp/output-locality-selected-forward \
  --order forward --config selected
python3 benchmark/output_locality/run.py \
  --build /tmp/output-locality-build-fresh/BUILD.json \
  --output /tmp/output-locality-selected-reverse \
  --order reverse --config selected
```

Use `--config default` for the separately labeled 64K-size default-policy
confirmation. Add `--work` for a separate untimed pass through an instrumented
binary; do not overlap that pass with another timing job. Instrumented fields
cover solver work only. The preprocessor's explicit linear passes are described
in the protocol.

For each native capture independently:

```sh
python3 benchmark/output_locality/analyze.py \
  --capture /tmp/output-locality-selected-forward \
  --output /tmp/output-locality-selected-forward-analysis
python3 benchmark/output_locality/growth.py \
  --analysis /tmp/output-locality-selected-forward-analysis/analysis.json \
  --output /tmp/output-locality-selected-forward-growth
```

`summary.csv` is figure-ready. `analysis.json` retains every call, warmup,
clock, load observation, exact-oracle status and aggregate. `growth.json`
computes adjacent-size changes within each graph seed and arm; finite-range
slopes are descriptive, not asymptotic proofs. Results from configurations or
campaigns must not be pooled.

The retained [build validation](validation/build01/BUILD.json) checks all six
default/selected × native/work/sanitizer binaries. Each executes 16 fixtures
and 192 exact-ID solver checks. The sanitizer compiler version is recorded
separately in [the sidecar](validation/build01/sanitizer-compiler-version.txt).
