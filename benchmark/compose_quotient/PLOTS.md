# Compose screen figures

Source prepared; no rendering has been performed. Root reported three pure
test groups passed for the archived plot-preparation01 sources. The current
CSV-header hardening and caption follow-up require a fresh test run; the
preparation agent has not imported or executed either version.
These new plotting files are outside the frozen native build inventory. Run
only in a quiet window after the required captures and analyses complete.

```
python3 -m unittest discover -s benchmark/compose_quotient -p 'test_plot_results.py' -v
python3 benchmark/compose_quotient/plot_results.py --timing benchmark/results/compose-quotient-2026-10-16/timing-analysis01 --phase benchmark/results/compose-quotient-2026-10-16/phase-analysis01 --control benchmark/results/compose-quotient-2026-10-16/control-analysis01 --output benchmark/results/compose-quotient-2026-10-16/figures01
```

`--phase` and `--control` are optional until completed. `--timing` is required.
Every input uses strict original `run.load` validation, exact captured raw-row
identity, frozen analyzer source, recomputed arithmetic and byte-equivalent
CSV cells. Input sizes n, m and N=n+m are checked with the timing data. All
supplied captures must come from the same exact build. Files are rehashed
before completion; original ignored build objects are still required for
strict verification. A metadata archive alone cannot replace them.

The script produces PNG and SVG plus exact source tables in a fresh exclusive
output directory. It shows all 24 cases and both native clocks, per-policy
median time/N with the three-call range, and both ratio-of-medians and
median-of-paired-ratios with every trial-ratio range. Separate-process pairing
and graph-seed/size-order confounding are stated on the figures. The optional
control figure retains all three comparisons against the unchanged parent.
Warmups remain in the input evidence and are excluded from timed summaries.

Phase stacks show signed composed-minus-packed mean ns/N for minimum scan,
other contraction work, query gathering, other collected phases, and time
outside the collector. The exact rational sum equals the total diamond before
conversion for plotting. All individual phases, all 24 cases, both graph seeds,
and negative contributions remain in exported CSV files. Grouping the other
phases does not discard them. This describes the instrumented calls, not
hardware causality or the uninstrumented timing difference.

The complete screen-fit and residual tables are copied from freshly recomputed
analysis. These are custom two-model, through-origin N/Nlog2N fits using all
four screen sizes (two for the control); no figure presents them as actual
Google Benchmark output, asymptotic proof or a confidence interval. There is
no bootstrap over calls or new performance acceptance gate.

`figures.json` retains source/data/output hashes, matplotlib version, all table
counts and failure status. `visual_review` remains `pending`: the root must
inspect the rendered images for clipping, legends and legibility before
using them in the report. No diagram or chart is claimed rendered by this
preparation.
