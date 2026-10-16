# Independent layout-correction source review

Source PASS; reviewer `/root/packed_review`. No renderer, prepared-module import,
test or native command was executed. This review does not replace actual-image
visual QA.

The byte-exact diff is restricted to the phase figure's height/bottom margin
and explicit shared y limits. The extents include zero, every complete negative
stack, every complete positive stack and every net diamond across all three
panels. The shared y axis receives their global range plus 5% padding (a small
positive fallback for an all-zero range). Thus neither cancellation nor a
later panel's larger signed stack is lost through autoscaling. Bar values,
phase grouping, colors, data tables, additivity checks and all native sources
are unchanged. Increased canvas height and bottom margin create more space
between axes, legend and four-line footer; actual rendered layout must still
be visually inspected at full resolution.

The archived patch exactly reconstructs current plotting source from the
archived original. CHANGE.json hashes for before/after/patch and all four
listed native harness files were independently checked.

- `CHANGE.json`: `74f645cd3ae84a47b0dbcc113a43c6f1ed2b7a3bffbfbfe5a25688e682aa1308`
- `render.patch`: `06d46e956ae311baf5cab10c125dd3ae116d9543b7756f674dae8cfdf9dc62da`
- `before_plot_results.py`: `da9d3a014e0076cc045e9fc39d075266c1b6bc50c03d3a9011de4a25538125b6`
- `../plot_results.py`: `64c7fd5088a3e3dfafd1cb6acef46b81efb18029e447469bc2c885da30efcf6b`
