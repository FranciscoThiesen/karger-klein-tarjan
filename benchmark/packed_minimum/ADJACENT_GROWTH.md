# Adjacent-size growth, prepared only

This standalone stdlib script consumes a completed `analyze_google.py`
`analysis.json` and its hashed `native-times.csv`. It imports no experiment
runner, launches no native work, modifies no input, and keeps every family,
graph seed, order, policy, clock and adjacent size interval.

After root validates the complete Google capture and its analysis:

```sh
python3 -B benchmark/packed_minimum/test_adjacent_growth.py
python3 -B benchmark/packed_minimum/adjacent_growth.py \
  --analysis /path/to/completed-google-analysis/analysis.json \
  --output /path/to/new-adjacent-growth-directory
```

Both commands are **prepared, not executed**. The output directory must not
exist. A passing output manifest is written only after all 528 input rows,
480 intervals, hashes, dimensions and fingerprint joins validate and the two
inputs plus script remain unchanged.

For each doubling, `time_ratio=t(2N)/t(N)`,
`rate_ratio=(t(2N)/(2N))/(t(N)/N)=time_ratio/2`, and
`local_alpha=log2(time_ratio)`, with `N=n+m`. Linear references are 2, 1, and 1.
The `N log N` references use `N*log2(N)` at those same graph-element counts;
their rate ratio and exponent depend on the starting size. They are reference
values, not fits or Google model labels.

The medians are parsed with `Fraction(str(median_ns))`. Their ratio fields and
input medians are preserved as exact rational strings, alongside decimal
ratios. This is exact arithmetic on the exported decimal medians; exponents
and logarithmic reference values are ordinary floating point. The script also
checks the source's exported median/N summary within floating-point tolerance.

Each median covers six timed calls nested inside three callbacks within one
process curve. Adjacent ratios compare separate size medians; they are not
ratios of paired calls. Both size orders reuse the same graphs and carry their
own machine histories. No confidence intervals, independent-repetition claim,
causal interpretation, subset selection or asymptotic classification is added.
The provenance scope is the already-passed analysis and selected hashed CSV;
this small script does not revalidate all original native artifacts.

## Completed execution

After the 24-curve Google campaign completed, all five synthetic test groups passed (quiet-tests01). The actual adjacent-growth01 analysis passed for all 528 median points and all 480 intervals; independent raw arithmetic agreed. Neither labels nor observations were adjusted.
