# Almost the same LCA query path, much larger tables

The measured query mix is already dominated by the middle-block path at
16,384 vertices: **97.78–99.08%** of queries take it. At 1,048,576 vertices,
that becomes **99.54–99.76%**. Over this 64× increase in input size, queries
per input unit rise only **1.04–3.23%**, while the query-weighted number of
sparse-table cells rises **56.77–67.71×**.

Thus a large change in the fraction of queries taking the middle branch is
absent over this measured range. The much larger change is in the dimensions
of the LCA structures serving those queries. **These counts do not show how
much either change contributes to elapsed time.**

This is the complete 24-input counts capture: three families, four sizes,
two graph seeds and sampling seed 3,001. G1 is 19,000,013; G2 is 19,000,043.
The tables below retain all six family/seed pairs. Each sidecar aggregates two
deterministic solver calls, including one warmup. `Q/(2N)` uses invocation
query count `Q` and input size `N=n+m`; the two calls are not independent
observations. For the leaf families `m=32n`; for `gnm_random`, `m=16n`.

| Family / seed | Same / adjacent / middle at 16,384 (%) | Same / adjacent / middle at 1,048,576 (%) | Q/(2N), start → end |
|---|---:|---:|---:|
| `leaf_hierarchy4` G1 | 0.241 / 0.695 / 99.064 | 0.205 / 0.250 / 99.544 | 1.103246 → 1.114950 |
| `leaf_hierarchy4` G2 | 0.269 / 0.655 / 99.076 | 0.205 / 0.220 / 99.575 | 1.103445 → 1.114893 |
| `leaf_shuffled4` G1 | 0.317 / 1.010 / 98.673 | 0.089 / 0.148 / 99.763 | 1.065644 → 1.088225 |
| `leaf_shuffled4` G2 | 0.337 / 1.008 / 98.655 | 0.089 / 0.181 / 99.730 | 1.073174 → 1.087552 |
| `gnm_random` G1 | 0.543 / 1.561 / 97.896 | 0.149 / 0.249 / 99.603 | 1.012168 → 1.030481 |
| `gnm_random` G2 | 0.203 / 2.018 / 97.779 | 0.139 / 0.245 / 99.615 | 0.998833 → 1.031075 |

The middle share increases monotonically across all four recorded sizes in
each of the six curves; the intermediate 262,144-vertex points are retained
in [inputs.csv](analysis01/inputs.csv). Between 16,384 and 1,048,576 the increase
is 0.48–1.84 percentage points. These are changes in branch proportions,
not estimates of the contribution of a branch to runtime.

The next table reports query-weighted means across **all** queries, rounded
to the nearest cell/vertex/entry. Each query contributes the dimensions of the
LCA instance it queried. Integer weighted sums are aggregated before division;
this is neither an average of bucket means nor an average over constructions.

| Family / seed | Mean LCA vertices, start → end | Mean Euler entries, start → end | Mean sparse cells, start → end | Sparse-cell factor |
|---|---:|---:|---:|---:|
| `leaf_hierarchy4` G1 | 2,337 → 148,474 | 4,673 → 296,947 | 7,818 → 527,731 | 67.50× |
| `leaf_hierarchy4` G2 | 2,331 → 148,560 | 4,662 → 297,120 | 7,799 → 528,044 | 67.71× |
| `leaf_shuffled4` G1 | 1,192 → 72,264 | 2,384 → 144,527 | 4,773 → 270,954 | 56.77× |
| `leaf_shuffled4` G2 | 1,173 → 72,376 | 2,345 → 144,751 | 4,697 → 271,379 | 57.78× |
| `gnm_random` G1 | 964 → 57,212 | 1,928 → 114,422 | 3,474 → 214,472 | 61.74× |
| `gnm_random` G2 | 904 → 57,134 | 1,806 → 114,267 | 3,256 → 214,171 | 65.78× |

The middle-level histograms move upward too. The most frequent selected sparse
level changes from 8→14 for the hierarchy family, 7→13 for shuffled leaves,
and 7→12 for random graphs, in both seeds. This is a **selected table level**,
not a count of levels visited: the production middle branch reads two sparse
entries directly at that level. It does not walk through all preceding levels.
See [the production query](../../../verifier/experimental_depth_queries.hpp#L114)
and [all 32 level bins per input](analysis01/middle_levels.csv).

The smaller endpoint matters. At 1,024 vertices the middle share is only
94.07–96.88%, and `Q/(2N)` grows 3.84–19.23% between that size and 1,048,576.
The full-range behavior is therefore less flat than the 16K→1M comparison.
Both endpoint ranges and all adjacent-size changes are preserved in
[endpoint_changes.csv](analysis01/endpoint_changes.csv) and
[interval_changes.csv](analysis01/interval_changes.csv); no seed or size was
discarded to obtain the narrower-range summary.

What this resolves: within the sampled 16K→1M range, original LCA query count
is nearly proportional to `n+m`, and the same middle-query path is already
used for almost every query. The original source has no level-walking loop
in that path. These observations narrow an explanation based on rapidly
growing query counts or a wholesale change in query branch selection.

What it does not resolve: cost per query, which individual loads are expensive,
assertion overhead, cache/TLB behavior, allocation costs, instruction count,
or the cause of the full solver's Google Benchmark fit. Query-weighted table
dimensions are not unique live cells, peak memory, a resident working set or
bytes transferred; object lifetimes were not recorded. The diagnostic itself
adds logarithmic recorder work, so none of its elapsed/CPU fields is usable
for performance inference. Layout, lookup and assertion hypotheses still need
separate correctness-gated, matched timing experiments. No complexity theorem
or crossover is established by this capture.

The 40-execution native/sanitizer gate, real linked-code review, all 24 count
children, strict capture reload and analyzer completed successfully under
root's execution. Six analyzer tests also passed. Exact execution references,
metadata hashes and the distinction between those executions and this
read-only interpretation are recorded in [EXECUTION_STATUS.json](EXECUTION_STATUS.json).
The authoritative rational values and complete zero-preserving tables remain
in [analysis01](analysis01/analysis.json); original sidecars are preserved there.
