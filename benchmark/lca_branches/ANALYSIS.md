# Interpreting the private LCA branch counts

This analyzer is separate from the frozen runtime package and introduces no
collector changes, native builds or additional performance gates. Preparation
and source review are not execution results. Root runs tests/analysis only in
an appropriate quiet window.

```sh
# From benchmark/lca_branches:
python3 -m unittest test_analyze

# From the accepted worktree, after all 24 count children complete:
python3 benchmark/lca_branches/analyze.py --capture CAPTURE_JSON --output NEW_EXCLUSIVE_DIRECTORY
```

`run.load()` is the mandatory entry point. It revalidates the complete capture,
owned receipts, exact build/source prerequisites, focused/smoke/codegen gates,
both original raw records, all 65 archived work fields and fingerprints.
The analyzer then rereads the bound original stdout for dimensions and count
joins. It verifies that the third raw line equals the checked sidecar, preserves
each original sidecar byte for byte, and rechecks bound inputs and outputs
before declaring success. Failed attempts retain a failed manifest. A
metadata-only archive cannot replace the original full local verification.

Exports retain all inputs and zero bins:

| File | Rows | Contents |
|---|---:|---|
| `inputs.csv`, `inputs.json` | 24 | Input identity, n/m/N, construction totals, query totals, all branch counts/shares and query-weighted dimensions |
| `branches.csv` | 72 | Three branches per input, including zero branches |
| `buckets.csv` | 768 | All 32 vertex-log2 buckets per input, including zero buckets; branch shares conditional on this bucket and shares of all input queries |
| `middle_levels.csv` | 768 | All 32 middle sparse levels per input, summed over buckets; zeros retained |
| `interval_changes.csv` | 18 | Three adjacent-size changes for each family/graph seed |
| `endpoint_changes.csv` | 12 | Both 1,024→1,048,576 and 16,384→1,048,576 for each family/graph seed |
| `sidecars/`, `sidecar_provenance.json` | 24 | Exact original sidecars, including every per-bucket middle-level histogram, with original raw paths and hashes |

Counts cover the complete invocation: **two solver calls, including one
warmup**. They are one aggregate observation per input. Let `Q` be an invocation
query count and `N=n+m`; `queries_per_call_per_N` is exactly `Q/(2N)`. Counts
are not divided into two independent samples. The deterministic calls are
already required to agree on all original work counters.

Shares are exact rational strings, and defined means divide aggregated integer
numerators by aggregated counts. A query-weighted vertex mean is
`sum(query_count_for_LCA * LCA_vertices) / sum(query_count_for_LCA)`.
It is neither an average of bucket means nor the construction-weighted mean.
The same definition applies to Euler entries and sparse cells, separately for
each branch and for all queries. Undefined ratios are JSON `null` or empty CSV
cells, never zero. `buckets.csv` branch `*_share` is conditional on that bucket;
`*_share_of_input_queries` uses all queries in the input.

The descriptive comparison separates branch proportions from table dimensions.
`branch_total_variation = sum(abs(end_share - start_share))/2` summarizes the
mixture change without an arbitrary significance threshold. Endpoint exports
also retain every signed branch-share change, query density change and
query-weighted dimension ratio. All four sizes remain available, with adjacent
changes exposing reversals that an endpoint summary could hide. Graph seeds
remain separate. No bootstrap or fitted complexity curve is produced.

An almost unchanged mixture together with larger query-weighted dimensions
would describe similar branch proportions on larger LCA structures. A changing
mixture would identify an additional change in the executed query paths. These
counts alone do not rank their contribution to elapsed time. In particular,
query-weighted sparse cells are **not** unique live cells, peak memory, a
resident working set, bytes transferred or cache misses. No object lifetimes
were recorded. The diagnostic adds logarithmic recorder work, so its retained
clock fields are deliberately excluded from all tables and conclusions.

The six prepared synthetic test groups cover matrix/zero-bin completeness,
normalization by both calls, weighted arithmetic, undefined ratios, separate
mixture/table-size changes, rejected malformed joins, and a mock checked-loader
path with exclusive outputs, preserved sidecars and a failed tampered-input
attempt. They do not substitute for native correctness or a real capture.
