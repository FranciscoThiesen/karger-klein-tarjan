# Compose quotient IDs once: unapplied candidate

Prepared 2026-10-16 from the exact current packed parent. No production or
frozen-runner files were changed, and no compiler, test, sanitizer, solver,
disassembler or benchmark was launched. This package contains source-level
checks and estimates from the completed parent work capture, not candidate
correctness or timing results. It does not include the successor-cache,
split-cost or lifetime candidates.

The candidate composes vertex→component→compact-vertex into the existing
vertex map once. Output edges then use one lookup per endpoint. Its cost is
one additional vertex pass; its opportunity is removing two dependent mapping
loads from every retained output edge.

## Exact intervention and control

`retain_parallel_step_compose_quotient_map` is a new, separate helper. The
accepted template helper and shared false-policy wrapper remain byte-identical.
The header's definitions do not depend on the policy macro. Only the two KKT
calls select this helper under `KKT_EXPERIMENT_COMPOSE_QUOTIENT_MAP`, which
requires the existing packed-minimum flag and its retained-parallel flag.

The packed minimum scan, selected IDs, successor walks and component numbering
remain unchanged. The original degree/count pass establishes the exact number
of crossing edges and which components are active. The original increasing-
component pass builds the same compact-ID map. The same output vector reserves
exactly the same crossing-edge count at the same point relative to all existing
operations. Immediately after that reserve, the candidate performs:

```text
for each input vertex v:
    component[v] = compact[component[v]]
```

The output loop then reads these final IDs directly, skips equal endpoints,
and appends the same normalized endpoints, cost and external ID in input order.
There is no extra allocation, graph pass, input mutation or RNG consumption.
The proposal adds a vertex pass, not an edge pass. No density/family/size/weight
heuristic chooses whether to execute it.

Removing the new pass/counter and restoring the two output lookups recovers
the parent's complete continuation, starting at selected-ID construction,
byte-for-byte. The separate helper deliberately duplicates code to keep the
packed comparator stable for an isolated experiment. Consolidating it later
would be a separately validated change. A byte-identical comparator body can
still get a different layout in a fresh object; retain the accepted packed
binary as a layout/source control and measure fresh pairs rather than assuming
identical source implies identical time.

## Why collapsing inactive components to zero is safe

Let C(v) be the original component ID and f(c) its compact ID. The existing map
initializes inactive components to zero; active components receive distinct
IDs 0,1,…. Thus f is not globally injective, and global equality of component
IDs would not survive an arbitrary mapping. What matters is equality for
**endpoints of actual input edges**.

For any input edge (u,v):

* If C(u)=C(v), then f(C(u))=f(C(v)), so an internal edge remains internal.
* If C(u)≠C(v), the unchanged degree pass counted this very crossing edge at
  both endpoints. Both components therefore have positive degree. The compact
  map is injective on positive-degree components, so f(C(u))≠f(C(v)). The edge
  remains crossing, with exactly the same final IDs as before.

No crossing edge can touch an inactive component. Several inactive components
may collide with each other and with the first active component at compact
zero without changing any edge predicate. This also handles graphs with
multiple components but no crossing edges: the n-pass executes, all internal
edges remain discarded, and the output stays empty.

The assignment reads `super_node_new_id`, a separate vector, while overwriting
`super_node_id`; earlier assignments cannot change later mapping-table reads.
All entries are assigned nonnegative component IDs before this stage, and no
later operation needs the original IDs. Self-loops remain internal. Ties,
parallel edges, reverse orientations and external IDs are unaffected. Both
endpoint predicates and final IDs agree for every record, so the exact reserve
count, output order/metadata, subsequent graph trajectory and RNG sequence agree.

## Honest work accounting

The new pass charges `contraction_vertex_visits += n` when reached. It does not
charge initialized slots: these are overwrites of an already initialized
vector. The original early return at at most one component remains ahead of
the new pass; such calls add zero visits. Calls with more than one component
add n, including zero-edge input/quotient cases. Do not invent extra terminal
work to make the formula more convenient.

For one helper call the independent BFS oracle knows its component count,
so its additional charge is checked **exactly** as n or zero. Every field is
checked against the corresponding expected count, not merely exempted.

For a full solver invocation define E as the sum of input n over helper calls
that reach composition and V as the existing `contraction_vertices`. Then:

```text
candidate.contraction_vertex_visits = packed.contraction_vertex_visits + E
0 <= E <= V
```

All other **64 fields must match exactly**. The existing aggregate 65-field
schema does not reveal E exactly, so a future full-solver gate using the last
bound is a linear-work bound, not an exact E witness. In particular, zero
lies in the interval; that check alone would accept accidentally dispatching
the packed helper. The focused exact oracle and mandatory source/codegen
checks must verify both KKT calls select the new body and its n-pass executes
before the simplified output loop. No artificial work or synthetic counter
witness is added. Native versus sanitizer output must match exactly within a
policy; IDs, graph fingerprints and result certificates remain exact across
policies.

## Opportunity in the completed work capture

`WORK_OPPORTUNITY.json` contains all 24 completed family/size/seed rows, derived
from the parent `work-analysis01/work.csv`. The script verifies the CSV's hash
against its analysis manifest and requires all 65 values to agree across
policies and repetitions. It does not relaunch any solver.

For V summed helper input vertices, E ≤ V eligible composition vertices, R
retained output edges, and A incident vertices across calls:

| Operation | Parent | Candidate |
|---|---:|---:|
| Component→compact lookups in output | 2R | 0 |
| Extra component→compact lookups in composition | 0 | E |
| Extra sequential vertex-map reads/writes | 0 | E each |
| Output's vertex→ID endpoint lookups | Unchanged | Unchanged |

The net mapping-read reduction is 2R−E ≥ 2R−V. Counting only 4-byte scalar word
accesses in this changed portion gives 8R−12E ≥ 8R−12V fewer bytes accessed.
That is source-level access accounting: it is **not saved DRAM traffic**, cache
misses or bandwidth measured by hardware counters. Read hits, write allocation,
writeback, compiler reuse/vectorization and prefetch behavior are not modeled.

At n=1,048,576, graph seed 19000013 and sampling seed 3001:

| Family | V | R | Output map reads removed, 2R | Successor edge fetches targeted, 2A | Ratio of sites |
|---|---:|---:|---:|---:|---:|
| Hierarchy | 1,815,964 | 77,406,385 | 154,812,770 | 3,631,928 | 42.63× |
| Shuffled | 1,481,913 | 75,568,967 | 151,137,934 | 2,963,826 | 50.99× |
| Random | 1,445,747 | 37,009,120 | 74,018,240 | 2,891,494 | 25.60× |

The extra mapping reads number at most V. The corresponding conservative
scalar-access reductions are about 569.8, 559.6 and 265.8 MiB per invocation.
They are not physical-memory savings. The comparison with successor caching
counts different operations with different latencies and widths; its ratios
rank the number of opportunities, not predicted speedups. Across all 24 rows,
the site-count ratio ranges from about 23× to 51×. This strongly favors trying
the edge-scale composition before the vertex-scale successor proposal on this
particular retained-edge workload.

The existing packed listing provides concrete instruction evidence for the
removed dependency: `0x28cc`/`0x28d4` load the original component IDs;
`0x28e4`/`0x28e8` then load compact IDs indexed by those values. These are object
addresses from the already generated `codegen01/packed.stdout`, not new
candidate assembly. A new build must verify their replacement and unchanged
minimum scan. The output still streams input/output edge records and performs
vector appends. The degree pass, component walks, allocations and verifier
remain; neither the whole residual contraction phase nor the site-count ratio
is a realizable total-time speedup estimate.

The extra sequential pass can lose on small or low-retention graphs. A small,
hot compact-ID table may make the original loads cheap; added stores can
increase traffic and alter cache residency. Preserve such cases and losses.
The current counts justify an experiment, not a win or an asymptotic change.

## Focused oracle and next gates

The prepared focused test compares six kernels per contraction round: original
pre-template index helper, shared wrapper, explicit false policy, explicit
packed policy, the exact frozen parent packed policy, and composed helper.
The independent lexicographic argmin/BFS/quotient oracle retains its logic and
now exposes the eligible input n as an additional expected value. All kernels
check input immutability, selected-ID sequence, all quotient records/order,
vertex count, metadata and all 65 correctly adjusted counters.

The declared initial matrix is **13,011 graphs and 784 key-pair comparisons**.
Four added fixtures in three orders cover inactive components before/between/
after active ones, many inactive IDs colliding with active zero, nonterminal
zero-crossing output, terminal one-component return, and reversed/parallel
crossing records. The existing exhaustive ties, signed extrema, isolates,
self-loop compatibility and generated multigraph matrix remain.

Output includes dynamic `compose_calls` and `compose_vertices`. Require
13,011 ≤ compose_calls ≤ 101,481, kernel_calls = 6 × compose_calls, and exact
cross-profile outputs. The upper bound comes from the source's n+2 per-graph
round guards, not a claimed executed count. Includes require root and root/kkt
paths plus the before/original headers. Source checks alone are not native
coverage.

Before timing, root should run the focused native/ASan/UBSan gate and full
solver certificate/edge-view/retention checks under the same compiler, depth
policy and ownership/resource limits. Use the exact per-helper delta and the
explicit full-solver bound above; preserve all 64 exact fields and IDs. Inspect
both KKT dispatch sites, the new vertex pass and simplified output loop in
actual timed code. Then screen fresh balanced end-to-end pairs and separate
phase diagnostics on the unchanged graph matrix, keeping an accepted packed
control. No native launch is authorized by this preparation document.

## Source hashes

`SOURCE_CHECKS.json` records the full prepared source inventory.

| Artifact | SHA-256 |
|---|---|
| Parent header | `67848070e9732aeedea6a437c3a8023897245432db06b9d1032c4766a41911bb` |
| Parent kkt.cpp | `5ee519e26876ba11cf07d13d114854a884f191a801e9d34329d4008f15b57a85` |
| Prepared header | `68ad802cfdffbd45e1cac3f9aba919222be729405a9b0b266c454ed638d857f0` |
| Prepared kkt.cpp | `116aecc3a5cf86b7d785fa6a7770c5bd002db882a86634b005d9bc85583d6194` |
| Patch | `8c4b8adaab6253e0efd94b191d3a78479cb57ad1bb790d5f020d79555d4ec957` |
| Focused test | `f09ed18df90c1638cd0fa00c5a4e66b87f151ce8dd9ffdc3ec6a989587c2788c` |
