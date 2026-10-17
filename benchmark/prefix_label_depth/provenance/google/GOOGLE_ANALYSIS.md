# Prefix Google analysis: conditional preparation

This is a source-only mechanical adaptation of the accepted packed-minimum
`analyze_google.py` and its five synthetic test groups, plus the standalone
`adjacent_growth.py` and its five synthetic test groups. The only Python-source
change is the literal replacement `packed` → `prefix`: policy names, emitted
column names, JSON schema and private import-module names. Formulas, matrix
checks, tolerances, all losses and both median definitions are unchanged. No
imports, tests, capture, analysis or native execution were performed during this
preparation. This document claims no prefix performance result or selected fit.

Install beside the prepared `google.py` under
`/Users/random_person/Desktop/kkt-prefix-label-depth/benchmark/prefix_label_depth/`.
The installed core runner binds composed parent
`92ff6eb3e4cc33e1d082f0b05f1985465314aa23`; the Google runner must bind its
accepted build and full prerequisites separately. This analyzer calls that
runner's strict `load()` before doing arithmetic. The five test groups retain
the repository's existing `benchmark/current_complexity/test_analyze_complexity.py`
synthetic fixture dependency. These scripts do not authorize installation or a
capture.

## Complete data and arithmetic

The declared matrix is three families × two graph seeds × two size orders × two
policies (`reference`, `prefix`) = 24 process curves. Each curve contains eleven
powers of two from 1,024 to 1,048,576 vertices, three callbacks per size and two
timed calls plus one warmup per callback: 2,376 total native rows, including 792
warmups and 1,584 timed calls. The normalization is `N = n + m`; densities are
`m = 32n` for the hierarchy families and `m = 16n` for random graphs. The analyzer
requires every native identity and checks input/topology fingerprints across
policies and size orders. It independently decodes the original CSV and joins
all rows to the strict loader's output.

Native elapsed and process-CPU observations are kept separate from the library's
manual and process-CPU observations. There are six native timed observations per
policy/input/order. Exact `Fraction` arithmetic preserves each paired ratio,
its median and the ratio of separate duration medians, including all losses.
The latter two summaries need not agree. Six calls nested within three callbacks
in one process are not six independent replications; orders reuse graphs and
carry machine history. No confidence intervals are fabricated.

For each library curve, the analyzer reconstructs its 33 callback observations
and all six zero-intercept models, using the same declared `N`:

- `(1)`, `lgN`, `N`, `NlgN`, `N^2`, `N^3`;
- coefficient `c = sum(x*y) / sum(x*x)`;
- normalized RMS `sqrt(sum((y-c*x)^2)/count) / mean(y)`.

It checks the library's actual CPU-selected model, CPU coefficient and normalized
RMS against that independent arithmetic. The manual-time coefficient is checked
using the same CPU-selected model. Manual callback durations must join the mean
of the corresponding two raw native elapsed durations. The library process-CPU
clock and the native solver process-CPU clock remain distinct observations. No
manual-clock refit relabels the library's selected model; coefficient ratios are
only reported when the two policies selected the same model. A finite model
winner is not an asymptotic proof.

The nine exported tables contain 1,584 exact native pairs, 264 native case
summaries, 528 native time points, 1,584 native callback means, 24 actual library
choices, 12 coefficient comparisons, 528 library points, 792 library callback
observations and 144 independent model checks. Every raw row is also preserved.
The optional plot-table check joins the declared identities, exact `n`, `m`, `N`,
selected model and numeric fields; it does not render plots.

The standalone `adjacent_growth.py` requires the passed prefix Google analysis
manifest and its hashed `native-times.csv`. It validates all 528 time points and
emits all 480 adjacent doubling intervals, with no selected size subset. For
each interval it preserves exact exported-decimal time and time-per-N ratios,
computes `alpha = log2(t(2N)/t(N))`, and shows linear and `N*log2(N)` reference
values at the actual `N` values. The output retains the inherited generic
`kkt_adjacent_growth_v1` schema; its input schema becomes the prefix-specific
Google schema. Five inherited pure groups cover exact linear/NlogN arithmetic,
complete matrices, malformed values, hash drift and duplicate fields. It binds
and rechecks its two upstream inputs and source, but does not independently
revalidate the native campaign. These are adjacent ratios of separate size
medians, not additional independent trials or new Google model selections.

`analysis.json` uses schema `kkt_prefix_google_analysis_v1`. It binds the analyzer,
Google validator, strict loader proof and original inputs, rechecks all hashes
before a pass, and hashes all emitted data files. Failure writes a failed record
and preserves partial artifacts rather than reporting success. No raw input is
modified. The output directory must be new.

After root authorizes the completed campaign and a quiet validation window, the
intended validation is the ten inherited pure test groups, the Google analysis
below, and then `adjacent_growth.py --analysis <new-analysis-directory>/analysis.json
--output <new-adjacent-directory>`:

```text
python3 benchmark/prefix_label_depth/analyze_google.py \
  --capture <complete-prefix-google-capture.json> --output <new-analysis-directory>
```

The exact captured paths and acceptance decision remain unresolved here.
