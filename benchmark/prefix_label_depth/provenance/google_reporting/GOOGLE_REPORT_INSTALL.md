# Install and run the Google reporting companions

Source-only preparation; root owns installation and every execution. Preserve
the frozen source package and review notes before installation. No existing
native or Google runner, analyzer, protocol or result is replaced.

Target directory:

`/Users/random_person/Desktop/kkt-prefix-label-depth/benchmark/prefix_label_depth/`

Copy only these six operational/document files after verifying that **every**
destination is absent: `review_google_arithmetic.py`,
`test_review_google_arithmetic.py`, `plot_google.py`, `test_plot_google.py`,
`GOOGLE_REPORTING.md` and `GOOGLE_REPORT_INSTALL.md`. Keep the untouched
package (including preparation metadata and independent notes) under a distinct
provenance directory. All six destination names were absent during preparation;
root must recheck all six at install.
No parent revision or campaign path is rewritten by the copy.

Prerequisites are the installed prefix `google.py`, `analyze_google.py` and
`adjacent_growth.py`; a complete accepted Google capture; its passed analysis;
and the passed complete adjacent-growth analysis. Source bindings in those
records remain intact. Reporting files stay outside the frozen native build
inventory, with their own source/provenance hashes. Matplotlib is needed only
for the render command.

In a root-authorized quiet window, run the two pure test files first, retaining
their command/output/exit evidence. They must be executed without Python
optimization. Then use explicit actual paths and new output directories:

```text
python3 benchmark/prefix_label_depth/review_google_arithmetic.py \
  --capture <complete-capture.json> --analysis <passed-google-analysis.json> \
  --adjacent <passed-adjacent-analysis.json> --output <new-arithmetic-directory>

python3 benchmark/prefix_label_depth/plot_google.py \
  --capture <same-complete-capture.json> --analysis <same-google-analysis.json> \
  --adjacent <same-adjacent-analysis.json> --output <new-figures-directory>
```

The checker emits `review.json` plus `normalized-endpoints.csv`. The plotter
performs a fresh strict native-artifact reload and independent numeric check,
then emits nine PNG/SVG pairs, all seven plotting tables and `figures.json`.
It does not launch solver/native subprocesses. Root must complete original-size
visual QA; never overwrite a failed or visually rejected artifact directory.
A successful arithmetic/render command is not proof that the measured
implementation is asymptotically linear.

