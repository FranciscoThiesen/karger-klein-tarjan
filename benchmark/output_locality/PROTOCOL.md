# Does degree packing improve the complete solver?

Protocol frozen before timing on 7 November 2026. This is a new opt-in
representation policy, not a replacement for an existing benchmark. The earlier
map-only hot-set experiment excluded encoding costs. This experiment includes
degree counting, allocation, relabeling, edge copying and destruction of the
temporary input before stopping each observation.

## Candidate and controls

`pack_vertices_by_degree` counts incident endpoints, stably places vertices with
degree at least `ceil(2m/n)` first, and stably places all other vertices after
them. It returns an edge copy with renamed endpoints. Original edge order,
costs and IDs are unchanged. It uses no fixture metadata, sorting or hashing.
It performs two edge passes and a constant number of vertex passes, taking
`O(n+m)` work and `O(n+m)` space. The preprocessor is opt-in and applied once at
the public root; every recursive call uses the unchanged solver.

Three arms use the **same vector-returning solver contract** in the released
binary:

- `original`: solve the caller's input directly.
- `identity_copy`: copy the input, solve that copy, destroy the copied input.
- `degree_packed`: build the renamed copy, solve it, destroy it.

All solver temporaries and candidate preparation/destruction are timed. The
returned result's destruction is excluded equally from all arms. Fixtures,
reference MST computation, validation and printing are outside observation.
The identity copy diagnoses allocation/source-address effects; the practical
comparison is always the full candidate against `original`, not against the
more expensive copy control.

Packing may change selected-vector order and the numbering/order of later
quotients, hence random-sampling trajectories. This is not the controlled
same-instruction kernel intervention. Separate untimed instrumented binaries
report all existing solver work fields per arm. Those fields exclude the
preprocessor; its explicit passes are documented rather than hidden in solver
work. The reference MST is unique on all measured inputs.

## Fixed matrix and order

Main selected configuration uses explicit retained-parallel, packed-minimum,
composed-map, eighth-sampling, compressed-query, depth-query, prefix-label and
two-round-fusion macros. It does not add EDGE_VERIFIER_VIEW, matching the
configuration in the previous output-boundary witness rather than claiming
identity to every historical benchmark binary. Assertions remain enabled.

Families: `leaf_hierarchy4`, `leaf_shuffled4`, `random_32`, `grid2d_random`,
`star`, `hierarchical_path`. Sizes: 16,384, 65,536, 262,144 and 1,048,576. Graph
seeds: 19000013 and 19000043. Solver seed: 42. Attachment and random families
have `m=32n`; the others remain naturally sparse. Results are never pooled
across families or configurations. Default-policy confirmation uses the same
families and seeds at 65,536 vertices; it is labeled separately.

Each child starts with one warmup per arm, then six measured rounds containing
all six arm permutations: ABC, BCA, CAB, CBA, ACB, BAC. Thus each arm appears
twice in each position. The second campaign reverses child order and each
round's arm order. A fixed seed shuffles child order in the first campaign.
Every child has 21 calls, including three retained warmups. No measured case
is removed because it loses or changes the curve fit.

Report per-case CPU and wall medians, every measured observation, candidate and
copy ratios, per-item `time/(n+m)`, and adjacent-size growth within a family and
seed. Ranges across two seeds are not confidence intervals. A speedup needs a
lower absolute cost; a flatter curve obtained by slowing small cases is not an
improvement. The predeclared practical screen is candidate/original <=0.90 on
both clocks in both graph seeds and both campaigns at a size; all reversals
remain visible. This screen is not a universal optimization acceptance rule.

## Gates and provenance

Native and ASan/UBSan self-tests compare exact selected IDs against a separate
Kruskal/DSU oracle across empty graphs, isolates, disconnected multigraphs,
negative costs, signed boundary IDs and six graph families. Every relabeled
edge is decoded against an independently constructed bijection. Every timed
call checks its complete sorted ID result against the reference and checks the
original-input fingerprint. Small tests also compare the complete input vector.

The native observation records process CPU, steady wall and continuous clocks.
It rejects a steady/continuous discrepancy over 10 ms plus 1% of elapsed wall
time, a coarse suspension guard rather than a proof of constant CPU frequency.
The driver bounds each child to 900 seconds, records exit status and never
overwrites an existing capture. Load average is retained per call. Host
quietness, core pinning, cache residency and PMU miss counts are not certified.
The instrumented work build is separate and contributes no timing claims.

All build commands, source hashes, binary hashes, host observations and raw
stdout/stderr are retained. A changed compiler or source after build invalidates
the capture. Native binaries and generated plots are local build outputs.
