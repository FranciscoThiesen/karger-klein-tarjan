# Independent arithmetic review of the LCA counts

Result: **PASS**. This review recomputed the completed capture with standalone
Python standard-library reads and exact rational arithmetic. It did not import
the analyzer or experiment runners, execute the solver, or infer timing from
the diagnostic. Reviewed analysis manifest SHA-256:
`cf78907ac68038970115699847a1da5c922588c0eb82f3a6f9aca391dc0da2a0`.

All 24 original stdout files were read through the sidecar provenance records.
Each contained the warmup row, measured row and whole-invocation sidecar. The
original sidecars matched the archived copies and their recorded hashes.
The two raw work rows agreed on all 65 counters and graph identities. Their
summed construction/query counters reconciled exactly with the sidecars.
The explicit matrix was three families × four sizes × two graph seeds, with
sampling seed 3,001; `m=32n` for both leaf families and `m=16n` for random.

Independent aggregation matched the complete `inputs.json` and **64,056 CSV
cells** across 24 input rows, 72 branch rows, 768 size-bucket rows, 768
middle-level rows, 18 adjacent-size changes and 12 endpoint changes. Exact
fractions were checked after aggregating integer numerators; normalization is
`Q/[2(n+m)]`, including one warmup and one measured call. The branch/bucket/
level key sets were additionally checked for uniqueness and completeness,
including every zero bin. All endpoint/interval key sets, differences, ratios
and total-variation calculations were checked.

The six 16K→1M curves reproduce these ranges:

| Quantity | Independent result |
|---|---:|
| Middle-query share at 16K | 97.7793–99.0758% |
| Middle-query share at 1M | 99.5443–99.7634% |
| Increase in `Q/[2(n+m)]` | 1.0375–3.2279% |
| Query-weighted mean sparse-cell factor | 56.7710–67.7095× |

All six middle shares increase across all four recorded sizes. The unique
modal middle level moves 8→14 for hierarchy, 7→13 for shuffled leaves, and
7→12 for random, in both seeds. The rounded branch shares, query densities,
vertex/Euler/sparse means and factors in `INTERPRETATION.md` agree with the
exact exports. Its full-range caveat is also correct: the 1K middle shares
are 94.07–96.88%, and 1K→1M query-density growth is 3.84–19.23%.

These are operation counts and query-weighted instance dimensions. A selected
sparse level is not a number of loop iterations: the source performs two
direct sparse reads at that level. Neither these arithmetic checks nor the
diagnostic establish cache misses, live memory, time per load, or the cause of
the solver's finite-range fitted curve. The two invocation calls are
deterministic repeated work, not independent observations.
