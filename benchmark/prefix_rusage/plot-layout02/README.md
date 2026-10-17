# Counter figure layout revision 02

Root rendered the original figure and observed an overlap between the x-axis labels and the first footer line at original resolution. The original source package and `/private/tmp/kkt-prefix-rusage-figures01` remain untouched.

Exactly two presentation literals change: the canvas grows from 14.4 × 6.2 to 14.4 × 7.0 inches, and the axes bottom margin grows from 0.29 to 0.32. Data loading, complete matrix, exact arithmetic, 16K baselines, colors, styles, all points and all caption text are byte-identical. `after/README.md` is the unchanged operational companion read by the plotter.

Root's next render command uses an exclusive output:

```sh
python3 -B /private/tmp/kkt-prefix-rusage-plot-layout02-prep/after/plot.py --analysis /private/tmp/kkt-prefix-rusage-analysis01/analysis.json --output /private/tmp/kkt-prefix-rusage-figures02
```

This package is source-only. It has not imported the plotter or rendered an image. Root must inspect the new full-resolution x-axis labels, footer separation, legend and all points before declaring visual success.
