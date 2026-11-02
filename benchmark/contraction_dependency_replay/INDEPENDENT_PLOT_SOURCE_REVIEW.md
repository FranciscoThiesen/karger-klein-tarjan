# Independent plot source review

SOURCE PASS for the held plot source; no import, rendering or native execution by this reviewer. The source requires a completed accepted analysis and its exact analyzer hash, binds all five exports, and verifies the full 720-call / 144-aggregate / 180-comparison / 900-round-comparison domains. Forward and reverse are separate invocations.

The dense figure derives each CPU/edge point from four measured CPU totals divided by 4m and checks the actual four-call minimum/maximum. The placement figure checks padded/dense coherent CPU ratios against those aggregates and independently joins every round ratio to original CPU fields. All 3 families × 4 kernels × 2 seeds × 3 sizes = 72 points and 24 curves remain in each figure. Warmups remain in retained inputs but are excluded explicitly from measured ranges. The range bands are observations, not confidence intervals.

Padded/dense orientation is consistent with parity1. Predecoded is labeled a no-map negative control with distinct setup history; the matrix also retains the other kernel contrasts even though these two figures focus on dense cost and placement. Each figure shares one linear y axis across families, starting at zero and covering all observed upper ranges. Kernel colors and seed line/marker styles are stable; all three sizes are shown on the log2 x axis. Footer/legend margins are separated in source, but actual legibility requires root pixel QA.

No new fit, timing subtraction, seed/campaign pooling, cache-level inference or whole-solver claim is introduced. This source review does not certify host quietness or rendered visual quality.
