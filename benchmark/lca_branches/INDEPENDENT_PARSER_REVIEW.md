# Independent prospective parser review

2026-10-16, reviewer `/root/packed_review`.

**PASS for source.** No parser import, synthetic test, native job or rendering
was executed. The runner, process receipts and dispatch gates remain separate
requirements; this pure parser does not validate them.

Reviewed SHA-256:

| File | SHA-256 |
|---|---|
| `parser.py` | `6a1b70a4ec390ea1e9497d4464f70b74e0a166c1136829393740619f131f2443` |
| `test_parser.py` | `7aa0921cef26f26a049731b2e98a86a8ed63cf64faeaec2a2ce930fba12defab` |

The literal work-field inventory matches the 65 fields in the accepted
`benchmark/work_metrics.hpp`. Raw records have an exact field inventory,
positive clocks, zero work-profile phase/allocation state, declared input
identity, proper repetition/warmup flags and unsigned integer counters. JSON
duplicate keys and nonfinite constants fail. Booleans cannot pass integer
checks. The stdout must contain exactly two raw records and one final sidecar.

Each raw row is joined against its corresponding previously source/receipt-
validated archived raw row on dimensions, seeds, fingerprints, all 65 work
fields and work proxy. Both calls must also agree with each other. The caller
must provide original raw records, not loader-augmented objects containing
policy or case-index fields. Any projection must happen only after strict
archive validation, using the exact raw field inventory.

The sidecar requires the whole-invocation, two-call, one-warmup scope and
explicitly unusable timing. All 32 ordered buckets and all 48 uint64 counts
per bucket are mandatory. The positive signed-int domain, zero upper bucket,
construction and query-weighted Euler identities, size-bucket ranges and
conservative sparse-cell ranges are checked. Zero-query weighted fields must
be zero through those same inequalities. Each middle-level histogram sums to
its branch count. Unobserved buckets and undefined fractions are preserved.

Observer-on construction and query totals reconcile against the sum of both
validated work rows. They are never accidentally compared to one call. Macro-
off requires every one of the 1,536 count fields to be zero and reports
undefined branch fractions. Exact rational strings retain weighted means and
fractions without floating-point rounding.

The parser deliberately does not prove a per-LCA distribution from an
aggregate bucket or infer branch counts from work alone. The focused oracle,
source/linked dispatch review, positive-observer smoke coverage, matching
native/sanitizer observations, owned successful child receipt, empty stderr,
complete matrix and immutable source/build identities remain caller gates.
An all-zero valid LCA workload alone cannot prove observer dispatch.

The nine prepared synthetic groups cover positive/macro-off summaries, stdout
cardinality, duplicate/nonfinite JSON, strict raw and sidecar domains, all
major reconciliation failures, both archive joins and focused completion
markers. Their source is coherent; actual pass status is still pending.
