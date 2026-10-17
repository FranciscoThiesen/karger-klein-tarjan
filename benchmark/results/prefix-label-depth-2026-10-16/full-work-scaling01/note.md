# Prefix full-work scaling: selected-count audit

This independent stdlib audit read 132 original stdout files (264 warmup/timed rows), the completed capture/declaration metadata, and its bound 65-field work registry. It checked the exact 66-graph matrix, typed identities and fingerprints, identical work between the two calls, all 63 unchanged prefix/reference fields plus +3V initialization and +2V LCA scan visits, and the exact registry-defined work proxy. Every reported count is per solver invocation, after equality of both calls was established.

The original full-work strict reload already passed under root (3a9477/98c7cd). This selected arithmetic audit does not replace its build, correctness, certificate, owned-process, deadline, or full provenance verification. It does not replay those gates, open object files, import experiment modules, execute native work, or fit time.

All fractions use N = n + m. `allpoints.csv` retains all 1,452 selected-counter points (132 input/policy positions × 11 fields), including raw counts, exact fractions, input fingerprints, and original raw-file hashes. `endpoints.csv` retains all 264 comparisons (both policies × six family/seed curves × 11 fields × two low endpoints), with exact ratios and each interval's adjacent rise/fall/equality counts. A zero starting count yields an undefined ratio, never infinity or a replacement denominator.

The table gives the minimum–maximum normalized endpoint ratio across the six family/seed curves. R/F/E counts describe exact endpoint increases/decreases/equalities; they are not a tolerance-based classification or a monotonicity claim.

| Field | Policy | 1K→1M ratio range; R/F/E | 16K→1M ratio range; R/F/E |
|---|---|---|---|
| `kkt_edges` | reference | 1.005487–1.020496; 6/0/0 | 1.000256–1.005216; 6/0/0 |
| `kkt_edges` | prefix | 1.005487–1.020496; 6/0/0 | 1.000256–1.005216; 6/0/0 |
| `contraction_edge_visits` | reference | 1.014600–1.068849; 6/0/0 | 1.002104–1.011333; 6/0/0 |
| `contraction_edge_visits` | prefix | 1.014600–1.068849; 6/0/0 | 1.002104–1.011333; 6/0/0 |
| `contraction_vertices` | reference | 0.977744–1.008188; 3/3/0 | 0.994182–1.004442; 3/3/0 |
| `contraction_vertices` | prefix | 0.977744–1.008188; 3/3/0 | 0.994182–1.004442; 3/3/0 |
| `kkt_edge_visits` | reference | 1.020257–1.092117; 6/0/0 | 1.005508–1.016641; 6/0/0 |
| `kkt_edge_visits` | prefix | 1.020257–1.092117; 6/0/0 | 1.005508–1.016641; 6/0/0 |
| `verifier_queries` | reference | 1.038408–1.192304; 6/0/0 | 1.010375–1.032279; 6/0/0 |
| `verifier_queries` | prefix | 1.038408–1.192304; 6/0/0 | 1.010375–1.032279; 6/0/0 |
| `path_binary_search_steps` | reference | 1.009742–1.719656; 6/0/0 | 0.563109–1.098311; 3/3/0 |
| `path_binary_search_steps` | prefix | 1.009742–1.719656; 6/0/0 | 0.563109–1.098311; 3/3/0 |
| `lca_sparse_cells` | reference | 0.674066–1.097756; 1/5/0 | 0.895066–1.047668; 3/3/0 |
| `lca_sparse_cells` | prefix | 0.674066–1.097756; 1/5/0 | 0.895066–1.047668; 3/3/0 |
| `lca_block_scan_visits` | reference | 0.771444–1.085422; 1/5/0 | 0.898218–0.987039; 0/6/0 |
| `lca_block_scan_visits` | prefix | 0.794385–1.114661; 1/5/0 | 0.908595–0.999027; 0/6/0 |
| `initialized_slots` | reference | 1.050128–1.171270; 6/0/0 | 1.011718–1.030259; 6/0/0 |
| `initialized_slots` | prefix | 1.049493–1.171325; 6/0/0 | 1.011284–1.030235; 6/0/0 |
| `edge_materializations` | reference | 1.034312–1.080817; 6/0/0 | 1.005427–1.016695; 6/0/0 |
| `edge_materializations` | prefix | 1.034312–1.080817; 6/0/0 | 1.005427–1.016695; 6/0/0 |
| `work_proxy` | reference | 1.035280–1.123613; 6/0/0 | 1.008039–1.021990; 6/0/0 |
| `work_proxy` | prefix | 1.035192–1.123660; 6/0/0 | 1.008015–1.021993; 6/0/0 |

## What these counts show

Over 16K→1M, the edge-related counts per N change modestly: recursive `kkt_edges` rises 0.026–0.522%, contraction edge visits 0.210–1.133%, KKT edge visits 0.551–1.664%, and edge materializations 0.543–1.670%. Contraction vertex volume is mixed and stays within −0.582% to +0.444% at the endpoints. These are approximately stable finite-range intensities, not exact constants or asymptotic bounds.

Verifier query volume per N rises 1.038–3.228% in all six curves. Prefix initialized slots rise 1.128–3.024%, and its overlapping logical work proxy rises 0.802–2.199%. Thus there is some real logical-work growth, but these aggregate counts do not show a broad logarithmic increase over this interval. This audit does not measure the cost of an event or explain elapsed-time curvature by itself.

The remaining preprocessing/search fields vary differently. Both policies' LCA sparse cells per N are mixed (−10.493% to +4.767%); prefix LCA block-scan visits fall in all six curves (−9.141% to −0.097%). Binary-search steps are also mixed (−43.689% to +9.831%). Their absolute scale is small in these records: across all retained prefix points from 16K onward, binary-search steps range from 0.001678 to 0.006405 per N, versus 22.643–24.815 for the proxy. These heterogeneous events have different costs, so this is a scale comparison, not a runtime contribution estimate.

The 1K endpoint changes are often larger: prefix proxy/N rises 3.519–12.366%, while binary-search steps/N rises as much as 71.966%. Every 1K comparison remains visible; starting at 16K is an explicitly reported second range, not removal of a troublesome observation. Endpoint directions do not imply monotonic curves, and the CSV records all intermediate reversals.

## Interpretation limits

`kkt_edges` and `contraction_vertices` are cumulative input-volume summaries, whereas the named visit/step fields count their instrumented logical operations. The work proxy sums overlapping event types: visiting and materializing the same edge may both count. It is not an instruction count, byte count, cache-miss estimate, or exact runtime model. Likewise, initialized slots mix element types and cannot be converted to bytes with one factor.

These finite counts can identify increasing logical work per N in the measured instances; they cannot prove asymptotic complexity. The KKT sampling seed is fixed at 3001, and only two graph seeds represent each family. G1 was collected in ascending size order and G2 descending, although these deterministic work counts matched across warmup/timed calls. The 16K start avoids attributing every small-instance transition to the large-size trend. All intermediate reversals remain in the exact table.

This audit does not relate these whole-solver counters to the separate fixed-H22 working-set diagnostic. That diagnostic exercises a deliberately large single helper; neither its footprint nor its slowdown can be substituted for the actual solver's many helper sizes, event costs, or total elapsed time.
