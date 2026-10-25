# Actual Google capture analysis

`analyze_google.py` is prepared for a complete new 12-curve capture. It has not
been run during preparation. It accepts only a published `capture.json`, calls
the frozen `causal_google/run.py` read-only `check()` once, and rejects failed or
partial campaigns before creating outputs. It never invokes capture, build,
workload, profiler or clock-reading entrypoints.

Root command, only after complete capture and guard acceptance:

```sh
/usr/local/opt/python@3.14/bin/python3.14 -B /Users/random_person/Desktop/kkt-fused-boruvka-rounds/benchmark/causal_analysis/analyze_google.py --capture /Users/random_person/Desktop/kkt-fused-boruvka-rounds/benchmark/results/causal-google-2026-10-24/capture02/capture.json --output /Users/random_person/Desktop/kkt-fused-boruvka-rounds/benchmark/results/causal-google-2026-10-24/analysis02
```

The closed, rejected first campaign's `00.benchmark.json` was read only for its
keys, types and 68-report shape. Its measurements are not accepted, analyzed,
pooled or used to choose a new model/range. Preparation does not read capture02.

The source-pinned validator reconstructs Google's actual selection from 33
callback observations per curve (11 sizes, three repetitions). Each callback
has two timed native calls and one separate warmup. Actual Google v1.5.2 uses
library process CPU to select its model; its manual-time coefficient uses that
same selected model. The JSON exports CPU RMS only. The report will preserve
the exported coefficients/RMS alongside reconstructed values and explicitly
label reconstructed manual RMS.

The outputs preserve all 12 curves independently, with their original curve
index and ascending/descending size order:

| Output | Rows | Meaning |
| --- | ---: | --- |
| `native_calls.csv` | 1,188 | Every call: 396 warmups and 792 timed calls |
| `observations.csv` | 396 | All four clock means per two-call callback |
| `library_selection.csv` | 12 | Actual exported CPU-selected model/coefficient/RMS and manual coefficient |
| `size_times.csv` | 528 | Each curve × 11 sizes × four clocks, arithmetic mean and T/N |
| `adjacent.csv` | 480 | Each curve × ten dyadic size intervals × four clocks |
| `model_fits.csv` | 288 | Each curve × four clocks × all six original models |
| `model_choices.csv` | 48 | Full11 descriptive choices; only library CPU is Google's actual selection |
| `residuals.csv` | 9,504 | Every one of 33 callback observations for each full-menu fit |

Contexts and all parser clock flags are retained as JSON. Original ordinary
library aggregate rows remain in the hash-bound raw files; they are not fit
inputs. No warmup enters an observation, size mean or fit. Native size means
are exact six-call totals divided by six. Library size means average the three
exported two-call means; native CPU and library CPU have different boundaries.
Minima, maxima and medians describe callback means, not six individual calls.

Adjacent comparisons use sizes sorted numerically even for descending runs:
`log(T(2N)/T(N))/log(2)` and `(T(2N)/(2N))/(T(N)/N)`. These are finite differences,
not estimated asymptotic exponents. All 11 sizes remain; no interval is chosen
after seeing its values. Native normalized means/ratios also export exact
fractions. Library values retain their decoded floating-point precision.

The offline comparison uses the pinned Google formula and original model order:
`(1), lgN, N, NlgN, N^2, N^3`. It fits through the origin, weights each callback
equally, minimizes absolute squared residuals, and divides RMS by mean time.
The exported full menu includes the requested N versus N log N comparison and
every residual. Fitting preserves actual report order and internal seconds.
Other-clock choices are descriptive, not additional Google-selected labels.

Two timed calls and three repetitions share a process. Opposite size orders
share a machine and are not independent hardware samples. There is no pooling,
confidence interval, cache/TLB attribution, frequency estimate or asymptotic
proof. This unchanged Google executable has no V6 instruction/cycle counters.
Continuous-guard acceptance does not establish host quietness, and gaps between
campaigns are unmonitored. A failed campaign remains failed; this analyzer has
no retry or filtering policy.
