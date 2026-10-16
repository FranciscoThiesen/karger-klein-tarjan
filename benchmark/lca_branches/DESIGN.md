# Untimed LCA branch-frequency diagnostic

Prepared source only while Google measures; no compilation, import, test or
capture. No current worktree source/inventory is changed. The after copies and
diagnostic.patch are a prospective diagnostic overlay, not an optimization.
No runner or native authorization is supplied.

## Question and scope

Does increasing query-gather time per counted query coincide with a changing
mix of same-block, adjacent-block and middle-block queries? These paths do
different bounded amounts of work. A count can show whether their proportions
change; it cannot prove a cache or hardware cause, nor assign a measured cost
to a branch. Query gathering also registers compressed requests afterward.

The patch adds `KKT_DIAGNOSTIC_LCA_BRANCHES` observation hooks only to the
private depth LCA. Every original query still takes its original path and
returns the same expression. Same-block queries are counted immediately before
their existing early return; middle queries are counted inside the existing
middle guard after the exact old level lookup; its complementary adjacent
case is counted separately. Construction is counted after preprocessing.
All domain assertions and all 65 WorkStats charges are unchanged.

With the macro off, helper inclusion and every observer call disappear. There
are no added class fields, allocation, public API changes or regular-build
counter charges. The same-block return gains a syntactic brace block; the
macro-off behavior is unchanged. Verify actual macro-off object identity or
instructions before any later claim about its code generation.

The helper uses a separate namespace and C++17 inline thread-local active
pointer, with an explicit scoped recorder. Only the dedicated diagnostic
verifier TU receives the macro; the diagnostic main includes the helper to
create/read Stats. No experiment timing or Google binary may link this
instrumentation. It deliberately performs extra integer operations/checks
per query, so **none of its durations support performance claims**.
In particular, bucket and sparse-cell calculations use logarithmic shift
loops per query. This extra diagnostic work can materially affect runtime;
any later capture needs its own bounded deadlines. Its duration establishes
no bound on the regular solver's work.

## Bounded aggregation, without object-lifetime bookkeeping

There are 32 fixed buckets by floor(log2(LCA vertex count)), covering the
represented positive int domain on this host. Each bucket contains:

- Construction count and sums of LCA vertices, Euler entries and sparse cells.
- Same/adjacent/middle query counts.
- For each branch, query-weighted sums of LCA vertex count, Euler entries and
  sparse cells. Dividing by query count gives the average structure size seen
  by that branch, when the count is nonzero.
- A 32-entry histogram of the actual middle-query sparse level.

The state contains 1,536 uint64 fields (12 KiB of counter payload) and allocates
no heap storage. Counts reject arithmetic overflow. Construction/query records
use current object sizes directly, so moves/default construction need no
pointer registry or per-object ID. Empty buckets and zero-count branches must
remain explicit. The recorder must surround the complete solver call on the
same thread; nested recorders are rejected.
Both macro-on hooks reject a missing recorder rather than silently omitting
observations. Every instrumented solver invocation, including any correctness
warmup, must therefore have an explicit recorder scope.
Vertices, Euler entries and sparse-block counts must all be positive. A
rejected addition may leave partially filled counters; any exception discards
the whole failed child and prevents a passing diagnostic artifact.

These are size strata, not exact recursion positions or per-LCA identities.
Different trees in one bucket remain aggregated. The weighted sums reveal
changes hidden by overall branch fractions but do not encode cache residence,
query ordering, table-cell addresses or the full distribution within a bucket.
If that resolution proves inadequate, a separately declared per-LCA capture
can follow; do not infer an exact root/subcall label from bucket size.

## Required later checks

Use the exact accepted parent and a separate diagnostic source/build. Preserve
the current uninstrumented sources/evidence. Native validation must establish:

1. Same output edge IDs and input/topology fingerprints for the same family,
   n, graph seed and sampling seed; all 65 original work fields identical.
2. Sum of all construction counts/vertices/Euler entries/sparse cells equals
   lca_calls/lca_vertices/lca_euler_entries/lca_sparse_cells respectively.
3. Sum of three branch counts equals lca_queries; sum of middle-level counts
   equals middle queries within every bucket. Empty-query constructions remain.
4. Focused same/adjacent/middle and self/root/partial-tail trees match an
   independent parent-walk oracle. An independent first-visit/block computation
   checks branch counts and actual level histograms. Single-tree tests check
   weighted totals exactly as count×size. Repeat under ASan/UBSan.
5. Missing recorder, nonpositive domain, invalid level/branch, nested recorder
   and counter overflow cannot silently produce a passing diagnostic artifact.
   A macro-off binary must produce no diagnostic counts.

The existing work build can provide the exact 65-field comparison; this new
diagnostic adds sidecar fields, never changes their schema or pretends these
operations occurred in the prior work capture. Preserve existing graph
generation, MSF certification and all sizes. A useful first matrix is the
completed 24-input screen; extending to all 66 identities from the Google
curves is a separately declared counts-only capture, with bounded owned jobs
and no timing claims. Root selects and runs any such matrix after Google.

## Intended interpretation

Compare all three branch proportions by input size and LCA-size bucket, while
retaining counts and zero denominators. If middle-query fractions and their
size strata are stable while query-gather ns/query rises substantially, this
particular branch-mix explanation is weakened. If they shift materially,
the mix is a concrete additional explanation to investigate. Neither outcome
isolates memory cost: compressed-request work, branch behavior within each
case, component mixtures and other effects remain. Do not multiply fractions
by invented per-branch nanoseconds.

Current status: source prepared, independent source review requested. No
focused test or full runner has been implemented or executed for this overlay.
