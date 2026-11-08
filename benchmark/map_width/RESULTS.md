# Narrow maps help modestly in one range

7 November 2026. **Keep the candidate experimental; do not promote it to the
default solver.** It gives a modest benefit around 32K vertices on dense graphs,
but no measured case meets the predeclared 10% practical screen, and the
large-input curve is not materially improved.

Production is frozen at `f5e75137949051c0ba6a0485d8d4a6e4a810503b`; the
[protocol](PROTOCOL.md) and all bound experimental source bytes remain unchanged.
Three entries in one binary share the selected configuration and verifier:
original `baseline`, `wide_refactor` (new helper organization, always `int`), and
`narrow` (the same organization with conditional `uint16_t`). Temporary source
overlays add one include and change one helper call; production files are not
edited. Narrow/original is the practical comparison; narrow/wide isolates the
incremental width policy, including its conversion and dispatch costs.

Conversion, allocation, old-map release and internal solver destruction are
inside timing. Returned-vector destruction is excluded equally across **all
three arms**. Every result must match the same certified vector exactly, in
order. No input-edge copy, vertex permutation or sampling change is introduced.

## Timings, including the controls

At **32,768 vertices**, the two graph seeds give these CPU ratios:

| Family | Forward narrow/original | Reverse narrow/original | Forward narrow/wide | Reverse narrow/wide |
| --- | ---: | ---: | ---: | ---: |
| Leaf hierarchy | 0.954–0.958 | 0.949–0.957 | 0.958–0.960 | 0.945–0.958 |
| Shuffled leaf weights | 0.958–0.959 | 0.959–0.965 | 0.956–0.958 | 0.961–0.968 |
| Random, density 32 | 0.946–0.954 | 0.945–0.972 | 0.954–0.962 | 0.953–0.953 |

Across these observations the full candidate is **2.8–5.5% lower in CPU cost**
than the original, and **3.2–5.5% lower** than forced-wide. Wall ratios closely
track CPU. These are descriptive per-case median ranges, not confidence
intervals or pooled campaign estimates.

At **1,048,576 vertices**, dense-family narrow/original CPU ratios range from
approximately **0.991 to 1.010** across the two campaigns. Sparse controls also
retain regressions. One forward 1M-star case is **1.083 CPU / 1.085 wall** versus
original, while forced-wide/original is **0.845 CPU**. Stars return before
map-width dispatch and convert zero labels: these differences cannot be a
16-bit-map benefit. Function organization, compiler output and measurement
variation remain visible in the controls.

All rows and observations remain in the separate
[forward analysis](../results/map-width-2026-11-07/analysis-forward01/SUMMARY.md),
[reverse analysis](../results/map-width-2026-11-07/analysis-reverse01/SUMMARY.md)
and [work analysis](../results/map-width-2026-11-07/analysis-work01/analysis.json).
JSON/CSV artifacts retain all three arms, both clocks, time per `n+m`, six-call
ranges and adjacent-size growth. No individual case passed the 0.90 ratio
screen on both clocks, hence none passes its stricter both-seed/both-order form.

## Where the policy applies

Work counters imply **37 narrow roots, 21 wide roots and eight terminal roots**.
This is an inference: children follow two contractions and cannot have more
first components than their ancestor, so a wide dispatch implies a wide root.

- Both leaf families narrow through 262K and fall back at 524K/1M. At 262K the
  first-component count is exactly 65,536, exercising valid label 65,535.
- Random graphs narrow through 128K. At 262K, seed 19000013 has 65,455 first
  components and narrows; the other seed exceeds the threshold and falls back.
  Its exact wide root count was not recorded. Both seeds fall back above that.
- Grid and hierarchical-path roots use wide maps at 262K/1M; stars never dispatch.

Smaller descendants can still narrow after a wide root. The policy halves one
map's payload, not the first minimum array, edge stream or every working set.
No PMU miss counts were collected, so the gain does not identify a specific
cache/TLB mechanism or establish an improved asymptotic wall-time bound.

## Validation and scope

The [build receipt](../results/map-width-2026-11-07/build01/BUILD.json) binds
source, overlays, commands and native arm64 binaries. Native, instrumented and
LLVM ASan/UBSan builds each passed **143 ordered quotient cases and 226 complete
solver triples** (678 solves), including 65,535/65,536/65,537 component boundaries,
inactive high labels, 32,768 final active labels, signed values and isolates.

Both native campaigns completed 66 cases: **2,772 calls including 396 warmups**,
with all exact-output/input/source/binary/clock gates passing. The 66-case work
matrix checks all **65 fields**: forced-wide equals original exactly; narrowing
adds only the converted-label charge to initialized slots and contraction
vertex visits. Converted labels never exceed `kkt_vertices <= 2n`; the largest
observed total is **1.411484n**.

The [independent checker](../../docs/output-refinement/check_map_width.py)
recomputed **10,476 exported values and 8,580 work equations** from raw records;
its [receipt](../../docs/output-refinement/MAP_WIDTH_CHECKS.json) passes.
Maximum recorded one-minute load is 26.2266 forward and 16.9673 reverse. Idle
cores, fixed frequency, affinity and cache residency are not certified. The
supported outcome is a modest, limited-range representation benefit—not a
large-instance scaling repair or a default implementation change.
