# Prefix-label screen analysis

Prepared source only. analyze.py first uses strict run.load to revalidate the
exact build, parent, native/sanitizer/codegen gates, receipts, fixtures and every
raw row. Sources, original raw rows and artifact hashes remain bound; no timing
from another experiment is pooled.

Work keeps65 rows per input. Old_parent/reference are exact on65 fields;
prefix/reference are exact on63, with initialized_slots +3V and
lca_block_scan_visits +2V. Both changed common-value columns remain blank even
forV=0; explicit policy values and distinct expected deltas are retained.
prefix_deltas and prefix_totals preserve every charge and its normalization.
The complete matrix must have a positive V witness; lca_calls is unchanged.

word_path_bound reports the source-derived sufficient
ceil_log2(input_n)+2*path_max_height bound from these exact matched work rows.
With lca_calls>0 and bound<=64 the status is guaranteed_by_bound; a larger bound
is bound_inconclusive, and zero calls yield no_helpers. This is neither measured
label width nor observed fallback frequency, and it adds no acceptance gate or
standard counter. Correct word/fallback dispatch requires the separate oracle
and actual codegen evidence.

Timing retains both native clocks, all repetitions and both median definitions,
including losses. Control includes prefix/reference, old_parent/reference and
prefix/old_parent. N=n+m throughout. The inherited through-origin N/Nlog2N
fits, residuals and endpoint curves retain every declared size, but they are
finite descriptive screen statistics, not Google Benchmark fits or asymptotic
proof. No crossover claim follows from this screen alone.

Phase exports preserve all phases, residual and exact signed total. In strict
capture/reload, prefix lca_build calls are twice reference calls while other
phase call counts are equal, including warmups. Both scopes contribute to the
reported lca_build time; they are not divided out. Original phase call counts
remain in all_raw_rows.json. Extra construction and query savings must stay
separate; neither is a direct memory-latency or cache measurement. The optional
matched-work minimum-scan diagnostic remains inherited and is secondary here.
