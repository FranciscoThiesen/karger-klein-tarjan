# Current-build all-solver frontier (2026-11-15)

This is a new common-input, native-output comparison. It does not splice timings
from historical configurations. Production code is unchanged. All measurements
use distinct positive edge weights and connected simple graphs; the original
Boruvka baseline does not terminate on disconnected input.

## Arms and boundaries

Eight arms: current eight-switch KKT with vector output; repository Kruskal,
Prim, original Boruvka; deduplicating `boruvka_step` continued to completion;
and retained-edge Boruvka using packed-only, packed+composed, and fused pairs.
The latter three share the exact contraction helpers available to current KKT.
No family-specific algorithm dispatch. Deduplicating continuation also returns
a vector, removing the historical final hash wrapper.

All receive the same tuple-vector input. Tuple-to-`problem` conversion,
internal copies, allocations, temporaries and owned-input destruction are timed
for KKT/contracting controls. Classical implementations retain their native
edge-tuple-vector outputs; KKT/contracting controls return ID vectors. Output
payloads differ. Output normalization, independent verification, and destruction
of returned results are outside both timers for every arm. This tests the same
MST task, not identical output serialization. Kruskal retains its comparison
sort and full edge scan; Prim retains its set frontier.

Each input has a separate independent comparison-sort/DSU oracle and a
binary-lifting cycle certificate, outside timing. Every measured output must
match the exact unique MST ID set; tuple outputs must also match original
endpoints and weights. Exact input equality is checked after each call. Raw
failing rows remain, followed by an error; no failed case is accepted.

One warmup per algorithm; eight timed repetitions. A seed-shuffled algorithm
order is cyclically rotated each repetition, giving every arm each position
once. Wall and process CPU clocks are recorded, with a continuous-clock guard.
Plain mode is the primary ranking. Optional V6 observations use a wider outer
envelope, preserve raw snapshots, and are analyzed separately from plain mode.
No cache flush or claim of cold input. Validation itself reads the input between
calls. Record machine load and swap state; this shared laptop is not certified
idle or pinned to one core. No cache-miss attribution follows from this study.

## Predeclared discovery

Before inspecting timings: `leaf_distance4` and matched `leaf_shuffled4`,
`n={65536,131072,262144}`, `m/n={16,24,32}`. Graph seed 35000011; KKT seed
350003. All 18 cases run, in order shuffled with seed 351115. Retain every loss.
These are synthetic leaf-attached cores with dyadic endpoint-distance weight
ranks; they are not Euclidean distances or application graphs. Shuffled controls
preserve topology, input order, labels, and weight multiset for each graph seed.

If discovery identifies leads or near-leads, independently confirm at most
three `(family,n,density)` locations with graph seeds 35000047 and 35000063,
KKT seeds 351113 and 351119 respectively, reversed base order, eight timed
repetitions and one warmup. Selection is reported explicitly; confirmation
results remain separate. A larger-size extension, if needed, is a new labelled
exploratory campaign rather than post-hoc alteration of discovery.

A case-wide all-control lead requires KKT's paired median ratio below 1 against
**each of seven** controls on both clocks in **each** graph/sampler stratum.
Report pooled and individual ratios, full ranges, and a separate 10% margin
criterion. These are descriptive observations, not a claim of statistical
significance or universal superiority. Finite-grid discovery does not prove an
asymptotic crossover or establish an unavoidable threshold for all future sizes.

## Reproduction

Build with `build.py`; keep compiler, source and binary receipts. Run native and
ASan/UBSan `--selftest` before timing. `run.py` records its declared cases before
launching them and refuses output reuse. `analyze.py` validates complete blocks,
identities, guards and output fingerprints before calculating paired ratios.
Only sources, small raw JSONL/receipts, summaries and static figures are intended
for version control; binaries and generated HTML stay out of Git.

## Smaller-size extension (declared before its timings)

The initial grid's completed ordered cases show leads, motivating a boundary
search, not an additional production optimization. Campaign `discovery2` uses
`leaf_distance4`, density16 at n=512,1024,2048,4096,8192,16384,32768 and density32
at n=1024,2048,4096,8192,16384,32768. Lower invalid simple-core capacities are
excluded by construction, not performance. Same discovery graph/sampler seeds,
binary, native outputs, eight rotations, one warmup. These are deliberately
smaller cases; timer resolution and host variation matter especially near parity.

Before this extension runs, refine confirmation selection to: on density16,
(1) the largest measured size that fails the all-control lead criterion,
(2) the smallest size with ≥10% paired-median lead over every control on both
clocks, sustained at all larger measured density16 sizes, and
(3) n=262144,density16. Deduplicate selected locations. If criterion(2) has no
qualifier, use the nearest observed all-control lead instead and say so. Each
location gets the two predeclared fresh graph/sampler seed pairs. This selection
can test a losing-to-winning bracket; it cannot prove permanence beyond the
measured range. Confirmation and discovery are never pooled as independent
validation of a selected claim.
