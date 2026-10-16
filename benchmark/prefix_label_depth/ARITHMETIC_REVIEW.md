# Independent prefix-label arithmetic review

Source prepared only; no execution or result is claimed. This stdlib-only
companion imports no experiment runner/analyzer and launches no commands.
After installation and root release, the pure checks are:

```
python3 -m unittest discover -s benchmark/prefix_label_depth -p 'test_verify_arithmetic.py' -v
```

The reviewer takes `--work`, `--timing`, `--phase` and `--control` completed
analysis directories plus `--output <new-exclusive-directory>`. It reads
original raw stdout, receipt/capture/analysis/build hashes and exports, then
reconstructs fixed matrices, typed graph identities, warmups, repetitions,
clock values and fingerprint joins within and across campaigns. All four must
use one exact build. This arithmetic does not replace the native runner's
source/object/ownership/certificate/sanitizer verification.

The four work exports are `work.csv`, `prefix_deltas.csv`, `prefix_totals.csv`
and `word_path_bound.csv`. All 65 counter names and uint64 domains are literal.
Old-parent/reference remain exact on 65 fields; prefix/reference remain exact
on 63 fields. Initialization increases by exactly `3*reference.lca_vertices`;
block-scan visits increase by exactly `2*reference.lca_vertices`. Both changed
rows retain all policy values and blank common-value columns even when V is
zero. Warmup work equals measured work, and the full matrix must contain a
positive construction witness. V is cumulative helper vertices, not graph n
or cumulative Euler entries. Each distinct delta, normalization and total is
checked against the installed analyzer's exact export schema.

The source-proved sufficient word-path bound is independently reconstructed as
`ceil_log2(input_n) + 2*path_max_height`. Helpers must be present before reporting
a sufficient guarantee at values at most 64. Larger values are inconclusive;
zero-helper inputs are separate. The audit exports all input bounds to
`sufficient-word-path-bound.csv`. These are neither measured maximum label
widths nor observed fallback frequencies, and are not a performance gate.

Timing/control tables retain all 24/six inputs, both clocks and every control
comparison. Exact trial ratios, distinct median definitions, ranges, means,
losses and N=n+m remain. All phase rows including warmups require doubled
candidate `lca_build` entry counts and unchanged other phase counts. This is
separate from unchanged work `lca_calls`. Phase durations are never divided by
entry counts: both sequential construction scopes contribute their full cost.
Every phase, residual and total is reconstructed with exact signed additivity
and explicit both-zero/zero-denominator cases. A query reduction does not by
itself establish a total uninstrumented improvement.

The audit does not independently check custom fit/residual/endpoint or optional
minimum-scan-per-edge tables; its manifest records these omissions. It adds no
Google fit, historical timing pool, bootstrap or acceptance gate. Outputs keep
every case comparison, every trial loss, losses under either median definition,
all phase differences, outcome counts and file hashes. Failed attempts remain.
Prepared tests cover exact 3V/2V charges, reject boundary 2E/2E and first-visit
2V/V substitutions, check all-policy domains, bound edge cases, distinct
medians, typed joins, scope-count errors and signed/undefined phase arithmetic.

Install only the six operational files listed in PREPARATION.json into
`/Users/random_person/Desktop/kkt-prefix-label-depth/benchmark/prefix_label_depth`
after source review and root release. The exact parent is composed/depth
`92ff6eb3e4cc33e1d082f0b05f1985465314aa23`; actual build identity comes from the
completed captures, never HEAD. Reporting files stay outside the frozen native
build inventory. All four completed analyses are required for the audit.
