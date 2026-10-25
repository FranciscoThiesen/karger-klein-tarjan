# Contraction section and figure review

PASS for the current report opening, actual-contraction section, and `contraction-address` figure. No report or plotting-source changes were made.

All 12 largest-case table values match the exact paired exports. The six dense 16K→1M CPU/edge factors are 2.491543649–3.038268717; instructions/edge decrease by 0.115337607–0.239503617%. All 18 padded/dense comparisons increase cycles, CPU time and wall time. All 36 aggregates and all 180 calls have P-subset task-time share exactly one. The largest map has 4 MiB useful payload under both mappings, 64 MiB allocated backing under both, and spans 4 MiB versus 64 MiB minus 60 bytes.

The plotting source selects all 36 aggregates once, with 36 coherent CPU/edge centers and 72 observed-range endpoints, all three sizes, both seeds, both conditions and a shared y-axis. Original-resolution PNG inspection finds the labels, footer, ranges and curves legible without clipping. The source's units and dense/padded mappings agree with the data.

The source and protocol support the stated invariant logical operation sequence: one emitted degree kernel, unchanged original edge order/component values/crossing decisions/degree updates, address encoding and reset outside observation, independent ordered-quotient and per-call complete-degree checks. This is conditional placement sensitivity for the first contraction, not a decomposition of all recursive contraction time. The report explicitly preserves cache-line/page/indexing and setup-state confounds, and does not infer a TLB miss count, cache level, new optimization or whole-solver speedup. P-share equality rules out measured E-core mixture for these calls, not changing rate, contention or other costs.

Optional wording precision: add “over the measured range” to the opening's conclusion about no extra logarithmic instruction volume. The measured-range and model limitations are already stated elsewhere; this is not a numerical or scope blocker.

Scope: closed CSV/receipt/source reads, exact-fraction arithmetic and existing-image inspection only. This is a report/plot join, not a replacement for the separately completed raw arithmetic audit. No native work, rendering, experiment imports or active Google data reads. The new Google-failure paragraph is outside this review's new numerical scope.
