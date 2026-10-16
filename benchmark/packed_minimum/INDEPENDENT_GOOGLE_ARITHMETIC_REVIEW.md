# Independent completed-Google arithmetic review

2026-10-16, reviewer `/root/packed_review`. **PASS.** This check ran only
stdlib arithmetic on completed small artifacts after root released the quiet
window. It imported no experiment code and launched no compiler or solver.

[`review_google_arithmetic.py`](review_google_arithmetic.py) completed with
actual exit 0 in 0.248 s (tool receipt `4cd0b7`). It independently decoded the
24 original native CSV files and actual Google JSON files, checked their
capture-bound hashes, and reconstructed:

- All 2,376 native rows, including 792 warmups, and all 528 six-call medians.
- All 1,584 same-label paired ratios and 264 case median-ratio/count summaries,
  preserving separate-medians and median-of-paired-ratios definitions.
- All 24 actual library model choices, CPU/manual coefficients and CPU RMS
  values, plus all 144 six-model scores from the 33 callback means per curve.
- All 480 adjacent intervals directly from original native medians, including
  exact ratio fractions, dimensions/fingerprints, local slopes and linear and
  NlogN reference values at the actual `N=n+m`.

The checked result is archived in
[`INDEPENDENT_GOOGLE_ARITHMETIC_RESULTS.json`](INDEPENDENT_GOOGLE_ARITHMETIC_RESULTS.json),
including every fit, losing position, largest-input comparison, final packed
interval and selected input hash. This arithmetic review does not repeat the
root's native ownership, object, sanitizer or certificate validations. The
root's strict completed-capture check remains their authority.

## Findings

All twelve reference and all twelve packed curves select **NlogN**. Packed
CPU coefficients are lower in all twelve paired schedules, by 11.3606–29.1395%.
Manual coefficients are also lower. CPU residuals improve in eleven pairs;
random G2 ascending worsens from 7.4975% to 9.3384%. Hierarchy G2 descending's
reference RMS is 29.5785%, so its unusually large speedup needs that caveat.

| Native clock | Winning case medians | Trial wins | Ties | Losses |
|---|---:|---:|---:|---:|
| Elapsed | 121/132 | 706 | 0 | 86 |
| Process CPU | 121/132 | 710 | 1 | 81 |

Both median definitions agree on the eleven losing positions on each clock.
Ten are hierarchy positions, and one is random G2 ascending at n=1,024. Their
largest n is 65,536; they are not confined to the smallest point. The random
loss is 2.760156x elapsed and 2.757576x CPU by ratio of separate medians. Every
losing position and both ratios remain in the JSON result and upstream CSVs.

At n=1,048,576, all twelve case medians and all 72 trial ratios win on each
clock. Elapsed median reductions span 11.6227–35.8360%; CPU reductions span
11.8683–34.5911%. The same-input orders and seed curves are dependent
observations, and this range is not a confidence interval or isolated causal
effect. The original primary/control results remain separate evidence.

Across the final doubling, all twelve packed CPU time/N ratios exceed one:
growth is 2.6840–19.7800%, with local slopes 1.038212–1.260387. Elapsed growth
is 2.6731–20.2200%. All 480 intervals, including small-size declines and large
anomalies, were checked; the last-interval summary does not replace them.
These slopes are descriptive, not a new fit or asymptotic classification.

## Report cross-check

A second independent small check completed with actual exit 0 in 0.054 s
(`3ac383`). Every displayed coefficient and RMS in the twelve paired report
rows matches the checked actual values at the stated rounding. The report's
11.4–29.1% coefficient range, unique RMS regression, 121/132 counts, eleven
loss positions, largest-input reductions and 72/72 wins, and final CPU
time/N growth of 2.7–19.8% all agree. Visual QA was performed by root; this
review checks numerical statements, not a separate rendering.

| Reviewed artifact | SHA-256 |
|---|---|
| Review script | `cdc3b51b79feec273aebfc91b8db155364e3c32465d3e23092d74464aedafa18` |
| Review result JSON | `41448fa913b7afab7be7a4eadc9ac8ac62ea44855a5d001ddaf12fda6a51da6e` |
| `docs/packed-minimum/RESULTS.md` at review | `7645c57a62a5d88ba8968150d99e2d13b644b5de0b8fa3f44f807fb1dbf48e79` |
| `google01/capture.json` | `0af109fda48a44db08c8a4c89c65a0131126c26105df7f21cc6ead30bf2db884` |
| `google-analysis01/analysis.json` | `8f8bcc6af355ada9dd8aa115af3ad1ef69e3dc757dd9f5d1b47afc1fa56e0ace` |
| `adjacent-growth01/analysis.json` | `4e3b5af123488c7a104624de4b7dfc42a7ff16f68d71b1ad77b92ce216d2191e` |
