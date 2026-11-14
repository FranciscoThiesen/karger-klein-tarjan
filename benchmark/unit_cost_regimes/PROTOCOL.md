# Locality-preserving scaling controls

Declared 13 November 2026 before native captures. This is a bounded test of
whether favorable representations/families have approximately constant measured
instruction and execution costs per input item. A successful curve is evidence
for this regime, not a proof of the general implementation's unit-cost bound.
The existing dense-family results remain unchanged.

## Frozen solver and input matrix

Use production revision `5e0f009166cddae3f6bbecfc43c71ac0c6850725`, the same eight
selected macros and vector return contract as `benchmark/hardware_refresh`.
Assertions remain enabled; solver seed is 42. Native, separate work-instrumented
and ASan/UBSan builds are fresh, with frozen local harness dependencies and source
hashes. Copy the previously audited V6/timer/no-op boundaries unchanged.

Four families, four sizes (16,384; 65,536; 262,144; 1,048,576 vertices), two graph
seeds (19000013, 19000043): 32 inputs per campaign. Shuffle with 20261113; reverse
both the complete case schedule and each observed/plain pair in the second run.

- `local_grid`: square 2D grid with row-major vertex labels and edge records;
  globally distinct weight ranks are randomly permuted using the graph seed.
  Its edge count is `2n-2sqrt(n)` and its MST contains `n-1` edges.
- `permuted_grid`: a deterministic random vertex permutation of the same graph.
  Change endpoints only; preserve edge order, weights and original edge IDs.
- `tiled_forest256`: disjoint dense hierarchy tiles of 256 vertices and 2,048
  edges, built with the existing `leaf_hierarchy4` generator at density 8. Repeat
  one seeded base tile in contiguous vertex/edge blocks. Offset weights and IDs
  to make them globally unique. Thus `m=8n` and the forest has `n-n/256` edges.
  Call the ordinary full solver ONCE on the entire graph; do not externally
  split it into small solves. Random labeling/order inside a tile is retained.
- `permuted_tiled_forest256`: change only vertex labels globally, with all
  weights, edge IDs and edge-record order preserved.

The grid is a connected common family; the tiled forest is a deliberately
restricted replication control. Fixed component size bounds local graph
structure, not all globally allocated arrays or their measured memory costs.
Isomorphism does not imply identical internal work or instruction mix; measure
all work fields for each layout. No edge-order shuffle is introduced, since that
would also change which edges consume successive seeded sampling draws.

## Observation and correctness

Use one warmup per mode followed by six balanced measured calls per mode, and
bracketing no-ops. There are 896 recorded solves, including 128 warmups, plus
128 no-op observations across the two native campaigns. Untimed certified-order
reference solves are additional. Run the 32-input work matrix separately.

Every returned vector must match an independent unique-weight Kruskal oracle and
the seeded ordered reference, and preserve input. Check the exact forest size,
pairwise endpoint-permutation relationship, all weights/IDs/order, and equality
of sorted original MST IDs between twins. Self-tests exercise both layouts,
signed IDs/weights, empty/disconnected inputs and recursive cases.

Retain every counter snapshot, clock endpoint, failed/partial capture, host load,
source/binary hash and owned child PID. Use the audited identity, monotonicity,
P-subset and continuous-clock gates. No-op values are not subtracted. The wider
task-counter envelope includes counted kernel work; cycles/CPU time is not a
direct physical-frequency measurement. No cache/TLB miss attribution follows.

## Predeclared interpretation

Use coherent six-call sums and exact rational arithmetic as in the preceding
refresh: I/N, C/I, CPU/N, wall/N and C/CPU, with N=m+n. Keep all seeds and campaign
orders separate. Report every adjacent and endpoint ratio and full call ranges.

A family passes the practical flat-regime screen only when, for EVERY graph seed
and BOTH campaign orders, the maximum/minimum across ALL four sizes is:

- at most 1.05 for instructions/item;
- at most 1.10 for cycles/instruction;
- at most 1.15 for CPU time/item.

These are diagnostic tolerances, not confidence intervals or asymptotic tests.
Do not trim the size range, drop seeds or substitute a preferred curve fit.
Report plain-call timing growth as an observer control.

For a nontrivial recursive/filtering control, every work case must have multiple
KKT calls, positive sampling/verifier calls and queries, sampling visits and
verifier input edges each at least 5% of original m, and aggregate heavy removals
(`verifier_edges-filtered_edges`) at least 1% of m. Report actual fractions and
maximum recursion depth. A flat case that fails these gates is explicitly labeled
as limited coverage. Compare all 65 fields between layout twins without assuming
equality or attributing all CPI differences solely to addresses.

An independent checker reconstructs schedules, raw counter arithmetic, all screens
and cross-mode/cross-layout facts without importing the primary analyzer. This
single matrix is the entire campaign: retain a negative result rather than adding
families or revising tolerances after seeing it. No new Lean theorem is claimed.
