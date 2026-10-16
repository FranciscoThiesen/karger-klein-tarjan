# Counts analyzer: independent source review

Reviewer `/root/packed_implementation`, 2026-10-16. **PASS, no blocker.**
Source review only while the 24-input capture was active: no analyzer/test
import, test execution, native process, or rendering was performed. This note
is outside the runtime runner's explicit frozen `PACKAGED` inventory.

Reviewed source SHA-256:

| File | SHA-256 |
|---|---|
| `analyze.py` | `b99ab7a2c784b151d69e004228e5c1dc5eb37fd8d3b8f2e4f59e323f45a1c8a0` |
| `test_analyze.py` | `d7f81da12e3a31f7e21f382aebd919a3779361296fa29b9e376348c736e617ae` |
| `ANALYSIS.md` | `4e90c3268e671ed26918ce7c01c4b650e2b134d2d742c59a0b949c27239ef6af` |

The production entry point calls the real `run.load()` before arithmetic.
That loader revalidates the full capture declaration and owned campaign,
accepted/diagnostic build and source identities, correctness and codegen
prerequisites, original work rows, all 65 counters and fingerprints, and
derived sidecars. `build_tables()` explicitly operates on already validated
records; it is not presented as a substitute parser or metadata-only gate.

The analyzer separately binds its own source, tests and documentation, merges
the full loader bindings without conflicting digests, and rechecks those
inputs before success. Its ordinary JSON reread is acceptable here because
the exact stdout and sidecar bytes have already passed the strict loader,
their hashes are checked before reading, and all bindings are checked again
at completion. Raw third-line, saved sidecar and checked sidecar must agree.
Copied sidecars retain exact original bytes and hashes; outputs receive their
own hashes. The output directory is exclusive and an analysis exception leaves
the manifest failed, not passed. No frozen runtime identity is replaced by a
new analyzer-only source inventory.

Arithmetic correctly treats each invocation as **two solver calls**. For input
N=n+m, query density is Q/(2N), with Q reconciled against the sum of both raw
rows. The rows have repetition 0/1, warmup true/false, identical dimensions,
work and identity. Construction totals likewise join the two original rows.
Weighted means sum integer numerators before division by total queries;
construction-weighted means divide vertices/Euler/sparse totals by builds.
Neither operation averages bucket means or treats the warmup as an independent
replicate. All defined ratios/differences are exact reduced `Fraction` strings.
Zero-denominator ratios remain `None`/JSON null/empty CSV cells; a zero numerator
with a positive denominator is the defined ratio zero.

Completeness is explicit: 24 family/size/graph-seed inputs, 72 branch rows,
768 ordered vertex-bucket rows, 768 middle-level rows, 18 adjacent-size changes,
and 12 declared endpoint changes. All zero branches, buckets and levels remain.
Every input's full per-bucket level histogram also survives in its copied
sidecar. The complete input matrix and fixed-density m values are checked;
the two graph seeds remain separate. Signed branch-share changes, total
variation, query density and weighted table-dimension changes are computed
without introducing a significance threshold or selecting a winning subset.

The six prepared synthetic groups are consistent by inspection: normalization
uses 67,584 units for n=1,024/m=32,768 and six invocation queries; weighted
aggregation yields 23/5 rather than an average of bucket means; zero-query
cases preserve construction counts and undefined means; mixture changes are
separate from table-size changes; corrupt joins/matrices are rejected; and
the mocked loader path checks exclusive outputs, 32 hashed artifacts, exact
sidecar preservation and a failed tampered-input attempt. They remain unrun
in this review and do not replace the real loader or native gates.

The exported arithmetic excludes retained wall/CPU clocks. Documentation
correctly describes aggregate query mixtures and query-weighted dimensions,
not live/peak memory, cache misses, elapsed-time attribution, asymptotic fits,
or a hardware causal diagnosis. The diagnostic's added work is acknowledged.
