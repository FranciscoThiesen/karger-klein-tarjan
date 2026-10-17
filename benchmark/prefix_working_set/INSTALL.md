# Later installation and execution

This six-file reporting package is source-only and separate from the frozen
native inventory. Root owns installation and execution after independent review.
Copy only these new files into
`/Users/random_person/Desktop/kkt-prefix-label-depth/benchmark/prefix_working_set`:

- `analyze.py`
- `test_analyze.py`
- `plot_results.py`
- `test_plot_results.py`
- `REPORTING.md`
- `INSTALL.md`

Check all six destination paths are absent first. Preserve this complete prep
directory and independent source review under a new provenance directory. Never
overwrite `run.py`, `parser.py`, `test_run.py`, `PROTOCOL.md` or the C++ sources.
The standalone analysis source deliberately names the installed frozen runner;
the helper unit tests do not import or launch that runner.

After a root-released quiet window:

```
python3 -m unittest discover -s /path/to/report/package -p test_analyze.py -v
python3 -m unittest discover -s /path/to/report/package -p test_plot_results.py -v
python3 /path/to/report/package/analyze.py --capture /absolute/completed/capture.json --output /new/analysis01
python3 /path/to/report/package/plot_results.py --analysis /new/analysis01/analysis.json --output /new/figures01
```

Use the exact completed working-set capture path explicitly; no directory scan,
latest-run inference, partial capture, timing substitution or historical pooling
is supported. The actual installed capture is expected under
`benchmark/results/prefix-working-set-2026-10-16`, but is not selected by this
preparation. The output directories must not exist. Preserve failed tests,
analysis attempts and renders; use a new directory for a corrected attempt.

After rendering, root visually reviews all three PNGs (and any figure needing
native-resolution inspection), then binds that QA note to `figures.json` and the
actual image hashes. The source package makes no claim that those future steps
have passed or that any measured effect has a particular hardware cause.
