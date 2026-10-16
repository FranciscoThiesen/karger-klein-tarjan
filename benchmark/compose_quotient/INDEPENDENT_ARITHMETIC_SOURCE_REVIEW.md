# Independent arithmetic verifier: source review

Source review PASS, 2026-10-16. This review read the verifier, its five test
groups, the original driver, export definitions and counter registries. It did
not import modules, run tests, read timing results or launch native work.

The checker reconstructs the complete declared matrices: 24 inputs each for
work, timing and phase, and six control inputs. It retains the warmup records
while excluding them from timing statistics. Its direct stdout joins require
typed case identities, the expected policy variant, passed integer exit status,
hash agreement, complete repetitions and uint64 fingerprints. Shared inputs
must agree across the four campaigns, which must use the same build. Raw and
selected exported files are rehashed at completion.

The arithmetic is independent of the runner and analyzer: sorted rational
medians, integer sums divided by observation count, and rational paired ratios.
The median of paired ratios and ratio of separate medians remain distinct.
Both clocks, every timing input and all three control comparisons are checked;
all 84 case comparisons and every losing trial are retained. CSV schemas,
normalization by `N=n+m`, exact ratio numerators/denominators and displayed
values are checked against the raw calls.

The literal 65-field work inventory matches `benchmark/work_metrics.hpp`.
Old/reference equality covers all 65 fields; composed/reference equality
covers 64, with the remaining visit increase bounded by summed contraction
vertices. A positive increase is required somewhere in the complete work
matrix. The aggregate bound is correctly distinguished from the focused
oracle's exact per-helper eligibility rule.

All 20 exclusive phase names match `common/phase_stats.hpp`. The checker
includes the outside-collector residual and total, uses differences of means,
preserves positive and negative parts, and proves their rational sum equals
the total difference. The revised synthetic fixture exercises negative and
positive parts, both-zero and zero-denominator ratios. Other source fixtures
cover distinct median definitions, work-domain/bound violations, typed graph
joins, schema errors and corrupted normalization.

Scope is explicit: this is an arithmetic audit, not a second implementation of
native ownership, compiler, certificate or sanitizer gates. Custom fit,
residual and endpoint tables and optional minimum-scan-per-edge exports are
excluded in both documentation and the result manifest. Tests and actual-data
execution remain pending at the time of this review; no performance conclusion
follows from source review alone.

Reviewed SHA-256 bindings:

| File | SHA-256 |
| --- | --- |
| `verify_arithmetic.py` | `65f6405c502724ade810fdee210a7cd3e99107c26433fe5ba198d4c64d5e0336` |
| `test_verify_arithmetic.py` | `9b01be843af24466f5c4f8d4bc727300e70c90e76a1f596183f438117e1f1984` |
| `ARITHMETIC_REVIEW.md` | `6df04e9ea60c6910a5b5a743015522c264ba10799fca41ef19b9b4742475d8c8` |
