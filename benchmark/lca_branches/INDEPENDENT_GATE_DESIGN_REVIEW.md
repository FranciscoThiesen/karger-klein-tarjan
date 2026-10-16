# Independent focused test and wrapper review

2026-10-16, reviewer `/root/packed_review`.

**PASS for prospective source/design.** No compiler, import, test, solver,
capture or rendering was run. Native correctness, parser/runner implementation
and actual dispatch verification remain pending.

Reviewed SHA-256:

| File | SHA-256 |
|---|---|
| `focused_test.cpp` | `266560e4ff342f97d4acfb79d9a4503f3d3974bea71691d30083494809b6643d` |
| `diagnostic_wrapper.cpp` | `0b6c4c22359686414ddba014a873c189ce76c4e17472c007f214aad468789fec` |
| `RUN_DESIGN.md` | `05cf7f70e5074c19700e5552c43a91db99e3e0b34429ef2972331bb0d2447fa3` |
| `driver/diagnostic.cpp` | `bda8d363bfd127db4c3557dfdbc55fc9be378e6f67de469f66d6e90c825ab3ab` |

Small byte comparisons confirmed that the driver snapshot and before-depth
header equal their current frozen counterparts. This does not substitute for
the later full accepted-build inventory binding.

The driver includes fixture generators through the continuation and base graph
headers, work metrics, certificate, phase helpers and public solver declarations.
I inspected this include chain plus Kruskal and UnionFind. Fixture construction
does not invoke the private LCA. Kruskal uses sorting and UnionFind; the
certificate uses its own disjoint set, traversal and binary-lifting tables.
Only the two KKT calls enter the private depth implementation.

The wrapper requires canonical repetitions `1`. The unchanged original loop
then has exactly two successful solver calls, warmup 0 and counted call 1,
inside a single recorder scope. Original main success is required before the
sidecar is emitted. Exceptions, nonzero original exit and final stream failure
cannot produce a successful wrapper exit. Partial earlier raw output must be
rejected by the future runner. Family/numeric JSON fields have already passed
the original driver's restricted parser. The wrapper includes only the shared
recorder, avoiding a conflicting private depth class definition.

The planned reconciliation correctly compares whole-invocation sidecar totals
with the sum of both raw work rows, not one row. The rows must also match each
other and both accepted archived rows exactly on all 65 fields and graph
identity. Thus totals equal twice each per-call LCA count. Empty buckets,
zero-query branches and per-bucket middle histograms stay explicit. The rooted
Euler identities and bucket ranges are valid additional integer checks. None
of these aggregates promises exact per-LCA identities or two independent
observations after dividing by two.

Focused testing uses three distinct namespaces/classes with one shared work
and recorder definition. Both macro-off classes must leave a live recorder
zero. The instrumented class must equal an independent iterative Euler/block
oracle on every one of 1,536 fields and an independent parent-walk depth oracle
on each answer; all 65 work fields match all three classes. Default construction
and move assignment match the production use.

Manual coverage arithmetic confirms 25 sizes times six shapes times two
orders equals 300 trees. Small all-pair sizes total 16,358 queries per shape
and order; large sizes total 4,224 vertices and add 45,312 queries, yielding
740,040 pairs per policy. Two no-query cases separately cover construction.
The 42 negative cases include each counter-overflow position and exact error
paths; throwing checks remain enabled under NDEBUG. Middle levels 0 through 8,
all three branches and partial tails have explicit coverage requirements.
The actual test has not been compiled or run, so these are source conclusions.

The run design properly distinguishes the accepted packed source/object
inventory from its older pre-packed commit. It requires a separate source
overlay, preserves quoted-relative-include resolution, changes only the depth
header plus recorder, reuses only matching native objects, and fully rebuilds
sanitized profiles. Only the verifier TU receives the observer macro. Macro-off
control uses the original verifier object; real code review must verify both
dispatches before capture.

Later orchestration must enforce the declared owned groups, 300-second and
12-GiB per-child bounds, remaining campaign deadlines, explicit sanitizer
configuration, exclusive outputs, immutable bindings, complete matrices and
empty process groups. These are currently design requirements, not executed
or implemented runner guarantees. Root must serialize any future native work.
The diagnostic adds logarithmic loops and extra checks per query; all durations
remain unusable for timing, hardware-causality or asymptotic claims.
