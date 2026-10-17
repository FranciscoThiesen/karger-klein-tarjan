# Instructions versus cycles: one descriptive-fit figure

Source preparation only. Root renders and checks the resulting pixels. No figure or new native result is claimed here.

The predeclared main view is the full four-size interval (1K, 16K, 256K, 1M) with eight individual measured-call observations per curve. The two panels show instructions and cycles, with the same six family/seed rows and paired N / N log N bars. Every bar has a four-decimal RMS-percent label, including the small instruction N residuals. Both linear x-axes start at zero; their different upper limits are written explicitly. Colors identify models consistently. There are no uncertainty bars.

The plotter requires the completed, independently reviewed `analysis.json` hash. It verifies both complete export matrices (576 fits and 96 choices), hashes, model choices/tie order, and all choice-to-fit joins before selecting the fixed 24 bar values. It consumes existing results and does not refit data or replay native gates. `plotted.csv` retains the original decimal cells and an exact Fraction interpretation of each plotted RMS-percent cell; this is exact preservation of the exported numerical value, not a claim that logarithms are rational. CPU, wall, the later interval, size means and all six candidate models remain in the original report/CSV evidence.

Root-only command with a fresh output directory:

```sh
/usr/bin/python3 -B /private/tmp/kkt-prefix-retired-fit-plot-prep/plot.py --analysis /private/tmp/kkt-prefix-retired-fit01/analysis.json --output /private/tmp/kkt-prefix-retired-fit-figures01
```

Outputs are one PNG/SVG/PDF, `plotted.csv`, and `render.json` with exact input/source/output hashes. The render status remains pending root pixel QA. Matplotlib is imported only when this command is executed.

The caption preserves the diagnostic scope: selected experimental assertions-on prefix KKT, host quietness unverified, offline use of the frozen Google Benchmark formula, no new Google run, and no confidence interval or hardware-causal claim. Seed and order are confounded; two calls within one process are not independent process repetitions. The fit uses raw totals, N=n+m, no intercept and equal observation weights.
