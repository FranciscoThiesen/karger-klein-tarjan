# Independent prospective analysis review

2026-10-16, reviewer `/root/packed_review`.

**PASS for source and declared arithmetic.** No analyzer import, test,
compiler, solver, capture or rendering was executed. This is not a runtime
gate or authorization to start a campaign.

Reviewed source SHA-256:

| File | SHA-256 |
|---|---|
| `analyze.py` | `682afe8e0f2b6915b456819d8d836ac2a154105a5648d4443a971bf694df751c` |
| `test_analyze.py` | `3e2f3bdf47cbe8f97ad7ab6822a9f4455f0f0f7120f4d6fef0a5dd45cdebc1f2` |
| `ANALYSIS.md` | `dd684fb9515fdcf2eeda1d50840753900d3eaee10f6c7ca669b5713121830f8f` |

The source diff against the reviewed packed analyzer leaves native time
summaries, paired ratios, separate median ratios, two-model fits, residuals,
endpoint growth, exclusive phase means and rational additive deltas unchanged.
Names now correctly compare composed to accepted packed reference, and include
the direct composed/unchanged-parent comparison when all policies are present.
All input sizes, both clocks, warmups in raw output and losses are retained.

The changed work contract is explicit and correct:

- Each policy's complete work dictionary must be identical across warmup and
  counted repetitions; booleans and negative counters are rejected.
- Old packed and reference agree on all 65 fields. Composed and reference agree
  on the other 64 fields. The extra vertex visits obey `0 <= delta <= V`, where
  V is reference summed contraction vertices, and the complete matrix needs a
  positive witness. This witness does not replace code-generation review or
  the focused helper's exact local n-or-zero oracle.
- The changed field always has blank shared-value columns, even for a valid
  individual zero delta. Explicit per-policy values, actual equality and
  bounds make those cases distinguishable from a global equality contract.
- Per-input and total tables preserve every delta and bound without claiming
  an exact aggregate eligibility count. Common contraction-edge counts remain
  valid for the separate minimum-loop normalization.

The CLI first invokes the installed strict runner loader. Its parent revision,
source/object hashes, raw records, native receipts, campaign bounds and process
cleanup remain prerequisites rather than checks reimplemented by arithmetic.
The prospective runner still rejects an unresolved accepted parent and wrong
worktree. The analyzer creates a new output directory, binds its own three
source/document files in addition to loader evidence, rechecks all bindings
before success, and records failures instead of passing partial calculations.
No schedule or native execution is introduced by the analyzer.

The ten synthetic groups cover the declared matrix, malformed identities,
both ratio definitions, old-parent comparisons, exact model examples, size
order separation, all work contracts, zero and upper-bound deltas, exact phase
additivity, and phase/work identity joins. These tests remain unexecuted.
Pure functions intentionally rely on the strict CLI loader for the exact
production field-name inventory; synthetic fixtures use placeholder names
for the remaining fields. They are arithmetic helpers, not standalone capture
validators.
