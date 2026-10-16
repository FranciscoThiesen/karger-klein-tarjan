# Prospective bounded branch-count capture

Prepared source only, 2026-10-16. Do not compile, import, execute, or install
while the current Google campaign runs. Root chooses the release window. No
runner is implemented by this package; this document specifies the required
later orchestration and gates.

## Source audit and wrapper boundary

`driver/diagnostic.cpp` is an exact copy of the current accepted-experiment
driver, `benchmark/scaling_investigation/diagnostic.cpp`. The wrapper renames
its main during inclusion; its text and solver loop are unchanged.

Before the solver loop, the driver generates a fixture, runs Kruskal, and
certifies that reference. `kruskal.cpp` uses sorting and UnionFind. The
certificate owns its own disjoint set, adjacency traversal, and binary-lifting
tables; it never invokes repository LCA or verifier code. The fixture headers
construct graphs and do not call the solver or private LCA. Only `kkt(input,s)`
in the driver's loop reaches the private depth helper in this invocation.

The wrapper requires exactly the driver's five arguments with a canonical
repetitions argument `1`. The original `rep = 0; rep <= reps; ++rep` loop thus
performs exactly two successful solver invocations: one warmup and one counted
call, each with a fresh problem and the same solver seed. A single recorder
scope surrounds the entire original main, covering both calls. This avoids
copying or changing its loop. It observes no private-LCA work in fixture or
certificate construction.

The wrapper never includes the private depth class, only the common recorder
definition. On success it appends a third JSON line with schema
`kkt_lca_branch_sidecar_v1`, all 32 buckets, explicit `solver_calls=2`,
`warmups=1`, `repetitions=1`, and `timing_usable=false`. It labels its own status
`observed`, not a validated campaign. A failed original main returns its
nonzero status and emits no sidecar; partial earlier driver lines cannot form
a passing capture. A failed final stream returns nonzero as well.

This is bounded aggregate output, roughly a few thousand integer values per
input, with no per-edge or per-query logging. The runner archives the original
stdout intact and separates its third record into a sidecar artifact. The
driver's elapsed/CPU fields are retained only as raw provenance and never used
as performance observations. The diagnostic deliberately adds per-query
logarithmic loops and overflow checks.

## Focused oracle

`focused_test.cpp` defines three separately named private classes in one TU:
the untouched header, the overlay with its macro off, and the overlay with its
macro on. Its shared recorder and WorkStats definitions are included once.
The test controls the observer macro locally and rejects an external setting.

Coverage is fixed at 25 sizes times 6 shapes times 2 label/child orders:
300 trees. Shapes are chain, star, binary, four-ary, broom, and seeded random.
Sizes straddle powers of two from singleton through 1,025 vertices. For sizes
at most 65, every ordered pair is checked; otherwise there are root/self pairs
for every vertex plus 4,096 seeded pairs. This is 740,040 pairs per policy,
2,220,120 actual query executions across the three classes. Two further
single-tree cases construct a singleton and a 65-node chain without any query,
so successful construction counts cannot be inferred only from query counts.

An independent iterative traversal computes first Euler visits and length.
It uses explicit frames instead of the helper's recursive DFS. A division
oracle derives block width, count, and actual middle sparse levels; it never
reads the helper's private arrays or calls its diagnostic functions. A parent
walk independently determines the expected numeric LCA depth. Every field of
all 32 expected buckets, including query-weighted sizes and all 32 middle-level
bins, must match. Every one of the 65 original work fields must match all three
policies. Both macro-off policies must leave an active recorder entirely zero.
Default construction followed by move assignment is exercised as in production.

The expected query-count arithmetic is explicit: the 16 small sizes contribute
16,358 all-pair queries per shape/order; the 9 large sizes sum to 4,224 vertices
and contribute `2*4,224 + 9*4,096 = 45,312`. Thus
`(16,358 + 45,312) * 12 = 740,040`. The star root-to-all schedule exercises
middle levels 0 through 8; every branch and a partial tail must occur.

Forty-two caught `logic_error` cases check exact rejection messages: missing
recorders; zero logarithm; invalid blocks/vertices/Euler counts; nested scopes;
invalid branch values and level domains; direct checked-add overflow; overflow
in each of four construction counters and each query counter/weight, including
the middle histogram. Successful uint64 boundary additions and the maximum
positive-int scalar sparse formula are also checked. Scope restoration during
exception unwinding is checked. Partial rejected counters are discarded, never
treated as complete observations.

Compile and run the focused test in native and ASan/UBSan profiles, both with
assertions and with `NDEBUG`. Require exact successful output, empty stderr,
all four executions' identical count output, actual zero exit, and owned-group
cleanup. Its domain rejection checks are explicit exceptions and must remain
effective with `NDEBUG`.

## Immutable source and object provenance

Use the already accepted packed build's exact source inventory and object
hashes as the diagnostic parent after root validates the completed Google
campaign. A new production commit is not required solely for this diagnostic.
Record any available full commit SHA separately and accurately: the earlier
experiment's parent `b97eece...` is the pre-packed source parent, not by itself
an identity for the accepted packed source bytes. Do not label a modified
verifier as the original source inventory.

Bind all of these before any build:

1. The existing packed `build.json`, its complete source inventory and object
   hashes, compiler/SDK/profile and original build receipts; accepted native
   correctness/work records; and the completed Google campaign's validation.
2. The original depth-header snapshot, original driver snapshot, new helper,
   overlay header, focused test, wrapper, this design and the independent
   source-review record. Check every snapshot against the accepted inventory.
3. A new source-overlay inventory containing the byte-identical copied verifier
   `.cpp` and required headers, plus only the two declared modifications: the
   private depth header and added recorder header. Archive the exact copy and
   compile commands. Keep the frozen worktree untouched.

Quoted relative includes in `verifier_v2.cpp` mean that adding an `-I` flag
alone cannot replace its neighboring header. Compile an exact source copy in
a separate overlay tree with unchanged verifier headers, common headers, and
`lca/lca.hpp` at their original relative paths. Prefer copying the full small
native source/header inventory and the required benchmark headers, then prove
only the two declared overlay paths differ. Use the overlay include directory
before the accepted root include directory. The wrapper's driver copy remains
unchanged; resolve its benchmark dependencies from the bound accepted headers.

For the native diagnostic, reuse the accepted `packed-work` objects for the
seven solver sources other than `verifier/verifier_v2.cpp`. Compile only the
overlay verifier and wrapper main. Link those nine objects; do not also link
the original diagnostic main or original verifier. Apply the accepted work
flags to every new TU; add `KKT_DIAGNOSTIC_LCA_BRANCHES` only to the overlay
verifier TU. The already accepted KKT object retains its packed dispatch.
The wrapper does not need or define the observer macro.

Build a macro-off wrapper control from the same wrapper object, the seven
accepted solver objects, and the original accepted verifier object. This
control emits a zero recorder without changing the original solver. Do not
mix differently macro-defined depth classes within either program.

Native flags, AppleClang arm64 target, SDK and link inputs must match the
accepted build. Link every runnable binary with the existing 512 MiB stack.
For sanitizer profiles, rebuild every solver TU and the wrapper with the same
consistent work/policy macros; never mix sanitized and native objects.
Use Clang 22 arm64, `-O1 -g -fsanitize=address,undefined
-fno-sanitize-recover=all -fno-omit-frame-pointer`, the matching SDK, and the
same stack. Set `ASAN_OPTIONS=detect_leaks=0:halt_on_error=1:abort_on_error=1`
and `UBSAN_OPTIONS=halt_on_error=1:print_stacktrace=1` explicitly, binding those
settings. Leak checking is disabled explicitly, not silently claimed as passed.

## Correctness gate before the matrix

Run the four focused profiles above. Then run native and sanitized, macro-on
and macro-off wrappers on all six 1,024-vertex family/graph-seed inputs listed
below, each with one warmup and one call. Require:

- Exact driver schema and exactly two raw records followed by one sidecar;
  repetitions 0/1 and warmup true/false; independent driver certification pass;
  exact input/topology fingerprints, dimensions and seeds.
- All 65 work fields identical between both calls, between on/off controls,
  between native/sanitizer profiles, and the accepted archived work record for
  the same identity. Time, process and allocation metadata are not compared as
  deterministic values and are never analyzed for this diagnostic.
- All diagnostic fields identical between native and sanitizer macro-on runs.
  Both macro-off variants must report zero for all 1,536 fields. Positive
  construction/query counts in the macro-on smoke matrix must establish that
  recording actually happened; an all-zero workload is not a dispatch test.
- Failed-wrapper tests for wrong argument count, repetitions other than `1`,
  and a family rejected by the original main. Require the intended nonzero
  status, expected diagnostic message, and no sidecar. A merely truncated or
  nonzero process cannot satisfy a positive gate.

The unchanged driver compares the exact returned set of MST edge IDs with an
independently certified Kruskal result. Its API is an unordered ID set; it
does not promise output traversal order. The focused oracle checks arbitrary
tree shapes and numeric depth semantics. Existing accepted full-solver and
positional verifier suites remain bound prerequisites; they are not renamed
as freshly executed overlay tests.

Before capture, archive a real source/linked-code dispatch review that binds
the overlay verifier object, wrapper object, binaries, tool output and notes.
Verify all three query paths and construction hooks are in the macro-on
binary, no observer is present in the macro-off solver path, and both binaries
use the accepted packed KKT object. A symbol substring or caller-provided
boolean alone is not the dispatch gate.

## Counts-only 24-input matrix

Use all combinations of these existing declared inputs, without retuning:

- Families `leaf_hierarchy4`, `leaf_shuffled4`, `gnm_random`.
- Vertex counts 1,024; 16,384; 262,144; 1,048,576.
- Graph seeds 19,000,013 and 19,000,043; solver seed 3,001.

Invoke the macro-on native wrapper once per identity, with repetitions `1`.
Use the existing G1 ascending/G2 descending schedule for transparent identity
matching; this order is not a randomized timing study. Each successful input
thus contributes exactly two solver calls. Reconcile its raw work fields and
fingerprints against both corresponding archived accepted packed-work rows,
not merely against a row selected by graph size or one policy label.

For every input, validate and export integer counts with all empty buckets and
zero-query branches explicit. Reconcile sidecar sums against the **sum of both
validated raw work rows**:

| Sidecar aggregate | Sum of original per-call field |
|---|---|
| Construction count | `lca_calls` |
| Construction vertices | `lca_vertices` |
| Construction Euler entries | `lca_euler_entries` |
| Construction sparse cells | `lca_sparse_cells` |
| All three branch counts | `lca_queries` |

Because the two raw work rows must match exactly, each table total also equals
twice that per-call field. Do not accidentally compare whole-invocation
sidecar totals with one row. The aggregate is authoritative; a divided result
must be labeled a per-call average, not an additional independent observation.

Within each bucket, middle histograms must sum to middle queries. Zero query
counts require zero query-weighted sums. Vertex-weighted sums must respect the
bucket's integer range. For rooted trees, the additional exact identities
`construction_euler = 2*construction_vertices - constructions` and, for each
branch, `weighted_euler = 2*weighted_vertices - query_count` must hold. Keep all
arithmetic exact and reject booleans/floats where integer counts are required.
Never infer an exact per-tree distribution or recursion position from a bucket.

## Ownership, deadlines and completion

Use the existing owned-process launcher and strict receipt validation, with a
clean toolchain environment, arm64 native target, maximum 300 seconds and
12 GiB sampled owned-group RSS per child, 512 MiB stack, and confirmed empty
owned process groups afterward. A later runner should declare a 3,600-second
correctness campaign and 7,200-second matrix campaign; each child timeout must
be capped by the remaining campaign deadline. Compile/link commands are also
owned, bounded and receipt-bound. Root serializes them with other native work.

Use a new exclusive output directory. Write a running record before work and
mark pass only after the complete expected command/input matrix, exact stdout
parsing, unchanged bindings, all reconciliation, dispatch review and process
cleanup pass. Any exception, timeout, RSS breach, sanitizer report, missing
sidecar, duplicate/extra identity, mutation or surviving group leaves a failed
artifact. Do not salvage a partial 23/24 matrix as success. Positive and
expected-negative child exits have separate explicit receipt expectations.

The result should expose branch proportions and query-weighted structure sizes
by input and size bucket, with zero denominators explicit. It can strengthen
or weaken a branch-mix explanation. It cannot identify cache misses, estimate
per-branch nanoseconds, isolate compressed-request registration, or validate a
new asymptotic runtime fit.

Current status: test and wrapper prepared, source review requested, nothing
compiled or executed. The future runner/parser/receipt tests remain to be
implemented after root releases the execution window.
