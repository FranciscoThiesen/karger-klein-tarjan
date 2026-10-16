# Primary figures: visual review

Accepted 2026-10-16 after the completed primary and phase captures.

`figures-primary01` is retained as the first rendering. Its ratio figure's
title was clipped at the top, and the upper panel titles needed more space.
The source fix lowers the six-panel title and subtitle, explicitly aligns
them at the top, and reserves more space above the panels. No plotted values,
curve selection, ranges or axis definitions changed.

`figures-primary02` was generated from the same completed analysis directories
by `/usr/bin/python3 -B benchmark/packed_minimum/plot_results.py`. The rendering
process completed with actual exit zero. All three plotted CSVs were verified
byte-identical to the first rendering.

The reviewer inspected the actual PNGs, including the native time/N figure at
original detail. The root reviewer separately accepted the corrected ratio
figure. Titles, family labels, clock labels, legends, explanatory captions and
all loss ranges are legible without clipping. The report embeds these three:

- `figures-primary02/native-time-per-N-screen.png`
- `figures-primary02/native-ratios-screen.png`
- `figures-primary02/minimum-scan-per-edge.png`

Each has an SVG counterpart. The immutable [render manifest](figures-primary02/figures.json)
records exact input/output hashes; its machine-written `visual_review: pending`
field predates this separate acceptance note and has not been rewritten.
The figures show four-size screening observations, not an eleven-size fit or
an actual Google Benchmark result.
