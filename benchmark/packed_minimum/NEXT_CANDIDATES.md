# Qualitative order for the next isolated experiments

Source review and existing phase/work evidence only, 2026-10-16. None of the
unapplied candidates below has a native speed result. First resolve the active
old-source/reference control; do not combine candidates to hide attribution.

| Priority | Candidate | Main opportunity | Main risk or limitation |
|---:|---|---|---|
| 1 | Compose quotient IDs once per vertex | One extra vertex pass removes two dependent compact-map reads per emitted crossing edge | Adds real eligible-n vertex work; can lose when few edges survive |
| 2 | Flat, level-major depth sparse table | Removes row pointers and can colocate the levels repeatedly queried | Bundles allocation/layout/transpose effects; microtable chains remain; current gathering share does not isolate LCA |
| 3 | Eight-byte depth/request records | Colocates two checked endpoint metadata accesses without larger payload | Mask-only/depth-only passes become wider strides; offset/rank/value dependency remains |
| 4 | Shorter temporary ownership lifetimes | Reduces simultaneously live storage and may improve allocation reuse | Live storage is not the same as actively accessed working set; memory benefit need not become a timing benefit |
| 5 | Cache packed successors | Reuses a dead word to remove two selected-edge endpoint fetches per incident vertex | Added stores and only vertex-scale opportunity in an edge-heavy contraction phase |
| 6 | Split cost/index minimum state | Narrows the common minimum comparison span | More initialization/allocation; minimum scan is now only 6.7–9.0% of largest packed diagnostic time |

The root selected quotient-map composition as the next priority. Its focused
oracle checks the exact eligible-n counter increase; the authorized full
solver check is 64 exact fields plus a bounded exceptional delta, with explicit
codegen/dispatch verification. Successor caching instead expects all 65
existing fields to remain exactly equal. These are different work contracts.

The current largest G1 work records report aggregate LCA vertices of 243,134,
89,407 and 70,168 for ordered hierarchy, shuffled hierarchy and random,
respectively. Aggregate sparse-table cell counts are 858,708, 333,967 and
262,700; maximum compressed path heights are 7, 7 and 6. These are totals across
recursive instances, not peak simultaneously live tables or independent
hardware working-set measurements.

Level-major sparse storage can matter beyond the eliminated row-pointer
lookup: queries that repeatedly use a small set of levels may access a smaller
useful region of the flattened table instead of fetching scattered rows that
also contain unused levels. That is a layout hypothesis, not a measured cache
result. A later flat block-major ablation would separate pointer/allocation
removal from transposition; it should not be silently included in the first
candidate's claim.

The small observed path heights make dense answers tempting, but do not prove
a constant-height graph-family guarantee. An unchecked n-by-height initialized
table introduces Theta(n*h) work. Fixed caps/fallback can bound the cost, but
constitute a different policy with substantial memory constants. The
[request-metadata proposal](QUERY_METADATA_PROPOSAL.md) explains why unchanged-
payload packing is the cleaner first experiment for that part of the verifier.

This ranking is a prioritization of plausible mechanisms and validation cost,
not a forecast of speedups. Promote or reject each candidate from its own
correctness gates, fresh controls, complete graph matrix and phase evidence.
