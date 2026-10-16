# Independent source review of branch-count analysis

2026-10-16; reviewer `/root/packed_review`. **Source-review PASS.** No imports,
tests, native commands, real-capture analysis or rendering were run for this
review. Native gate/capture and subsequent analysis results remain separate.

The analyzer calls the existing strict `run.load` entry point, whose return
shape is `(info, sidecars, bound)`. It then rereads each bound original
three-line stdout, checks the two original records and observed sidecar, and
copies the separately bound sidecar bytes exactly. Input bindings and output
hashes are rechecked before success. Output directories are exclusive; failures
retain a failed manifest. This source does not replace the stricter parser or
attempt to accept arbitrary unvalidated sidecars through the command line.

Arithmetic and completeness reviewed:

* Exactly 3 families × 4 sizes × 2 graph seeds, with sampling seed 3001. Both
  deterministic calls, warmup 0 and measured-slot 1, must agree on identities
  and all 65 original fields. Five aggregate constructor/query fields reconcile
  against the **sum of both calls**. Normalization is Q/[2(n+m)], not Q/(n+m).
* Integer weighted numerators are summed before division. Overall and per-
  branch query-weighted means are distinct from construction-weighted means.
  Ratios and changes are exact Fractions rendered as reduced strings; absent
  denominators become null/empty rather than zero.
* All 32 vertex buckets and all 32 aggregate middle levels are retained per
  input, including zeros. Bucket-conditional shares and shares of all input
  queries have distinct column names. The middle histogram reconciles within
  every bucket; all original per-bucket histograms remain in copied sidecars.
* Exports have 24 input rows, 72 branch rows, 768 bucket rows, 768 middle-level
  rows, 18 adjacent-size changes and 12 endpoint changes. Both endpoint starts
  (1,024 and 16,384) remain, and graph seeds are not pooled. Total variation is
  exactly half the sum of absolute branch-share differences. Signed changes,
  reverse trends, zero changes and undefined ratios are retained.
* None of the exported arithmetic uses CPU/wall clocks. Query-weighted table
  size is explicitly not peak/live memory, unique cells, bytes transferred or
  cache misses. Diagnostic duration is unusable as solver timing. Branch mix
  and structural-size changes do not alone quantify their runtime effects.

The six prepared synthetic groups are coherent by inspection: fixture totals
give Q=6 and Q/(2N)=1/11264 at the first input; mixed-bucket weighted means
23/5 overall and 17/3 for the same-block branch are correct; the larger-table
fixture preserves branch mix while changing weighted size; undefined values,
matrix/joins/counter failures, exclusive output, exact sidecar copying and
tampered-input failed artifacts are checked. Mock loader tests are explicitly
not a substitute for the real strict loader or native proof.

Reviewed SHA-256:

| File | SHA-256 |
|---|---|
| `analyze.py` | `b99ab7a2c784b151d69e004228e5c1dc5eb37fd8d3b8f2e4f59e323f45a1c8a0` |
| `test_analyze.py` | `d7f81da12e3a31f7e21f382aebd919a3779361296fa29b9e376348c736e617ae` |
| `ANALYSIS.md` | `4e90c3268e671ed26918ce7c01c4b650e2b134d2d742c59a0b949c27239ef6af` |
