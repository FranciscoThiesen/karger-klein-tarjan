# Independent Google capture source review

PASS, source review only. Reviewed `google.py`, `GOOGLE_PROTOCOL.md`, and
`test_google.py`, plus the original native-row parser and library-schema
validator they reuse. This reviewer ran no Google process, compiler, solver,
or synthetic test during the native capture window.

| Reviewed file | SHA-256 |
|---|---|
| `google.py` | `4c7c82fb1da92995b8ae95978a372d4072bb1242dd1b5bc0a4c4ebff031da529` |
| `GOOGLE_PROTOCOL.md` | `c1cf920d3875fc1f43ff619f85da1e189be20b621a80071f8fb19175e8c0a7d1` |
| `test_google.py` | `9c5d3786eee6da130810b6b80bb361335055256f8eecdd5d2f429e94aa46ce1c` |

The declared 24 curves cover every policy/family/graph-seed/size-order tuple,
with all eleven sizes, three callbacks and two timed calls per callback.
The resulting 2,376 native rows, 792 warmups, 1,584 timed rows, 792 certificates
and 24 actual BigO/RMS pairs are consistent. Each graph seed appears in both
orders; all ascending curves still precede descending curves, so elapsed
machine history is not randomized. Policy pairs alternate launch order.

The copied native CSV parser retains the original field, type, integer,
clock, repetition, fingerprint and diagnostic checks. Its schedule predicate
now uses the new declaration rather than the historical seed/order coupling.
The unchanged actual-library validator supports either declared size order,
retains all 68 reports per curve, independently reconstructs the CPU-selected
model, and verifies both coefficients and the CPU-only RMS. It does not replace
the observed choice with a desired model. Native elapsed/process CPU and
library manual/process CPU remain separate quantities.

The common main and timing harness are byte-checked against the completed
parent experiment. The pinned Google library proof and archive hash, exact
parent build archive, native compiler/SDK, schema smoke and prior compile/link
receipts are rechecked without relocating prior artifacts or pooling old
timing observations. New executables link exactly eight fresh uninstrumented
production objects plus one common main and the pinned library. The diagnostic
main is not linked. The current candidate build validator establishes that only
the KKT production object differs between policies.

This package adds the explicit correctness-gate build path/hash and no-running
join that was missing from the frozen native prerequisite loader. Captures
also require the smoke/work gates; a supplied full-work gate is validated
through the expanded prerequisite set. Each child has a known successful
native exit, empty process group, retained stdout/stderr and bound output
artifacts. The 600-second per-curve cap is reduced by remaining campaign time;
reload checks that child groups do not overlap and lie within the declared
14,400-second campaign. Failed attempts remain exclusive artifacts.

Reviewed synthetic tests cover the full schedule, every raw/library row,
missing proof, fingerprint loss, altered BigO, late or unknown exits, RSS
violations, exact gate identity and declaration tampering. Their pass result
was reported separately by the author; this review does not claim a rerun.
Successful actual builds, captures and strict reloads remain execution gates.
