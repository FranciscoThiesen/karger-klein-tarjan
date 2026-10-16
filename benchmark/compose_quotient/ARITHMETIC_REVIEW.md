# Independent compose arithmetic review

Prepared source only; no execution or result is claimed. The root may run
these stdlib-only checks in a quiet window after control completes:

```
python3 -m unittest discover -s benchmark/compose_quotient -p 'test_verify_arithmetic.py' -v
python3 benchmark/compose_quotient/verify_arithmetic.py --work benchmark/results/compose-quotient-2026-10-16/work-analysis01 --timing benchmark/results/compose-quotient-2026-10-16/timing-analysis01 --phase benchmark/results/compose-quotient-2026-10-16/phase-analysis01 --control benchmark/results/compose-quotient-2026-10-16/control-analysis01 --output benchmark/results/compose-quotient-2026-10-16/independent-arithmetic01
```

The implementation imports no experiment runner or analyzer and launches no
commands. It reads original stdout, receipt/capture/analysis/build metadata
hashes and exported CSVs. It independently reconstructs the declared input
matrix and checks raw identities, warmups, repetitions and fingerprints across
policies. All four campaigns must reference the same build and agree on typed graph
identities for shared inputs, including fingerprints. Capture schemas, policy
variants, original raw-case types and fingerprint uint64 domains are checked. This is an
arithmetic check, not a replacement for the original runner's full source,
object, ownership, certificate and sanitizer verification.

Checked exports: work/composition_deltas/composition_totals; timing and control
times/pairs/cases; phase_times/phase_deltas. The complete 65-field schema is
literal and validates integer domains in all policies. Old/reference match65;
composed/reference match64 with the one existing aggregate visit bound. Every
timing input, both clocks, all three control comparisons, paired exact ratios,
separate medians, ranges, means, normalization and win/tie/loss counts are
recomputed. Phase sums include every phase and outside-collector residual,
with exact rational additivity and both positive and negative differences.
The instrumented total and the contraction phase remain distinct.

The reviewer does not recheck the custom fit/residual/endpoint tables or the
optional minimum-scan-per-edge table; these omissions are explicit in its
manifest. No Google fits, historical timing pool, bootstrap or performance
acceptance criterion is introduced.

Outputs preserve every case comparison, every trial loss, cases losing under
either median definition with separate flags, all phase differences and outcome
counts. Graph size n,m,N and policy/clock identity remain present. Exact ratio
and phase numerator/denominator columns accompany float display values. A new
exclusive output directory retains input/output hashes and failure status.
Source tests include distinct-median arithmetic, all-policy work-domain/bound
corruptions, normalization/schema errors, typed cross-campaign identity joins, and signed
phase sums/undefined ratios from raw calls.
