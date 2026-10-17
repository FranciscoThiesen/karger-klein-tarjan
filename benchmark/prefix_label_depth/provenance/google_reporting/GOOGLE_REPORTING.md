# Prefix Google reporting companions

Prepared source only. No import, synthetic test, native experiment, arithmetic run,
plot rendering or visual QA has been performed by this preparation. The exact
future capture and analysis paths are explicit command arguments; no campaign
or acceptance decision is selected here.

The independent checker starts from the accepted packed-minimum
`benchmark/packed_minimum/review_google_arithmetic.py`. It preserves the
zero-intercept fit formulas and exact native ratio arithmetic. The visual idiom
comes from the Google-only portion of that package's `plot_results.py`; these
companions have separate names and do not replace the native-screen plotter.

## What the independent check covers

`review_google_arithmetic.py` imports only Python's standard library, never the
experiment runner or analyzer. It reads the original CSVs and library JSON,
checks their hashes against the passed capture, and independently rejoins the
passed analysis and adjacent-growth exports. Duplicate JSON keys/CSV headers,
incomplete or duplicated identities, wrong dimensions/fingerprints, hash drift
and altered numeric fields fail the check. Its inherited assertion oracle
explicitly refuses Python `-O`, so validation cannot silently disappear.

The complete matrix is three families × two graph seeds × two size orders × two
policies = 24 process curves. Each has 11 sizes, three callbacks per size, and
one warmup plus two timed calls per callback: 2,376 raw rows, 792 warmups and
1,584 timed rows. There are 66 distinct family/seed/size graphs, observed in two
orders: **132 input/order positions per clock**. Nothing is removed or selected
after seeing the result.

The checker verifies:

- All 528 native policy/clock/position medians and ranges; all 1,584 same-label
  policy ratios; all 264 clock/position case summaries, both median definitions
  and every win, tie and loss. Fractions derive from original integer durations.
- All 24 actual library CPU-selected models, CPU and manual coefficients, and
  CPU normalized RMS values, plus every score in the 144-row six-model menu.
  Every library manual callback joins the mean of its two native elapsed calls.
- All 12 policy coefficient comparisons. If the actual models differ, the
  numeric ratio fields must be empty and marked
  `different_models_not_comparable`. No common-model refit is substituted.
- All 480 adjacent intervals across sizes, clocks, policies, seeds and orders:
  exact time/rate ratios, local log₂ exponent and linear/NlogN reference values.
- Both predeclared endpoint ranges, 1K→1M and 16K→1M, for all families, seeds,
  orders and clocks: **48 comparisons**. It emits rates, each policy's normalized
  growth, the low/high ratios of separate policy medians, and the exact identity
  `growth_prefix/growth_reference = ratio_high/ratio_low`.

The fit bases are `1, log₂N, N, Nlog₂N, N², N³`, with `N=n+m`.
Coefficient `c=sum(x*y)/sum(x*x)`; normalized RMS is
`sqrt(sum((y-c*x)^2)/count)/mean(y)`. The independent implementation retains
`math.fsum` and checks the actual library output within declared tolerances;
it does not relabel the library's result. Small coefficients use an absolute
tolerance of 1e-30, avoiding a loose absolute tolerance that could accept zero
for higher-degree models. Other numeric comparisons use relative 3e-10 and
absolute 1e-12, apart from the sub-nanosecond manual callback join.

CPU chooses the library model. Its manual coefficient uses that same basis.
Library process CPU, native solver process CPU, native elapsed time and manual
callback time remain distinct channels. The independent check does not replay
native receipts, validate compiler/object identity, or add a correctness gate:
the campaign's strict runner owns that proof. Callback-mean and library-point
export tables are outside this small check's direct table scope; the original
library observations that determine every actual fit are checked directly.

## Figures and limits

`plot_google.py` first calls the installed Google runner's strict `load()`,
then reruns the independent arithmetic check. It merges and rechecks both
provenance maps, exports every plotting table and renders nine PNG/SVG pairs:

1. Time/N, one six-panel figure per size order: all native clocks, families,
   seeds and policies, with six-call median and complete min–max range.
2. Prefix/reference ratios, one figure per order: paired-median lines, separate
   median crosses and all six same-label ratios' range. Every loss is visible.
3. Actual CPU fit menu error, one figure per order: all six model errors for
   both policies and graph seeds. Stars show the actual exported CPU choice.
4. Adjacent normalized growth, one figure per order: all ten intervals for
   both clocks/policies/seeds, with linear and NlogN mathematical references.
5. Both predeclared endpoint ranges: all 48 relative-growth comparisons, with
   exact absolute-rate and ratio fields in the associated CSV.

The output tables contain 528 time points, 264 case summaries, 1,584 paired
ratios, 24 choices, 144 menu scores, 480 adjacent intervals and 48 endpoints.
The plotter does not clip losses or signed growth changes to emphasize wins.
All source data and exact fraction columns accompany the plots. No inference
depends on an image alone.

Six calls are nested in three callbacks within one process curve; they are not
six independent runs. Ascending and descending orders reuse graphs and carry
different machine histories. Pairing means matching invocation/iteration labels
in separate policy processes, not simultaneous observations. Ranges are
descriptive, not confidence intervals. Neither a menu winner, a favorable
endpoint nor a flatter finite time/N curve establishes asymptotic complexity,
a general crossover, or hardware causality.

Matplotlib is imported only during rendering. Pure input tests require no
Matplotlib and launch no native jobs. Output directories must be new; exceptions
preserve a failed manifest and any partial artifacts. A successful render still
has `visual_qa: pending`; root must inspect all nine figures at original
resolution before publishing them.

## Report outline after actual results

Lead with the actual library choices and the finite range/configuration. Then
show time/N and both ratio definitions, including counts and every nonwinning
case. Explain the discrepancy between actual model selection and adjacent
growth using all sizes rather than choosing a favorable suffix. Show both
predeclared endpoint ranges, keeping their distinct meaning clear. Tie any
mechanistic statement to source/codegen/work evidence from the prefix native
report; these timing plots alone do not identify cache misses or a cause.

The last completed packed Google result must remain the latest actual result
until the new prefix capture, strict reload, analysis and independent check
have all passed. This preparation contains no prefix Google outcome.

