# Independent compose-figure source review

Result: **PASS, source only**. Reviewed `plot_results.py`,
`test_plot_results.py` and `PLOTS.md`; no imports, tests or rendering were
performed by this reviewer. The earlier three-test execution reported by root
applied to the archived pre-refinement source. The current files still need a
fresh test run and rendered-image inspection before publication.

Each supplied analysis is joined to the strict original capture loader and
the exact build, source and raw-row identities. Canonical JSON comparison
distinguishes integer, float and boolean substitutions. Every plotted table
is recomputed and compared with the archived CSV, including exact column
names/order; the follow-up duplicate-column and reordered-header negatives
close the DictReader header-collapsing case. Input/output hashes are retained
and input bindings are rechecked after rendering. Original native artifacts
remain prerequisites; a metadata-only archive cannot substitute for them.

The figures retain all 24 primary inputs, both native clocks, both policies
and every declared size/seed. Time is divided by n+m; warmups remain archived
but are excluded from timed summaries. Three-call min/max ranges are described
as ranges, not confidence intervals. Ratio-of-medians and median-paired-ratio
markers remain distinct; all trial ratio extrema and losses remain visible.
The optional unchanged-parent control includes all three policy comparisons
at both endpoints. Separate-process pairing and the G1/G2 seed/order
confounding are stated, including on the separately shareable timing-ratio
and phase figures after the caption refinement.

The phase grouping is an exact signed partition before float rendering:
minimum scan, other contraction, query gathering, other collected phases and
outside-collector residual sum to the total diamond. Positive and negative
contributions are stacked separately. All original per-phase rows are also
exported, so grouping does not discard observations. Instrumented attribution
is explicitly distinguished from uninstrumented runtime and hardware causes.
Custom screen-fit/residual tables retain all four primary sizes or both
control sizes; nothing labels them Google Benchmark output or asymptotic
proof.

The three synthetic test groups check signed arithmetic and complete matrices,
normalization/schema corruption, strict JSON, raw-row types, analyzer/capture
joins and hash-updated arithmetic corruption. Source expectations are
coherent. Matplotlib is imported only in the render function. Figure metadata
leaves visual review pending; clipping, footer/legend spacing and actual
legibility cannot be certified from source.

| Reviewed file | SHA-256 |
|---|---|
| `plot_results.py` | `3b0647307e3529e457335f8947fd036729d553a0183e3fe92688fa1c217681b6` |
| `test_plot_results.py` | `362d8fbb95b22a93a24b20f8a2efc35df3e96d96bdecbfc1831edc8e013eb668` |
| `PLOTS.md` | `80dcdc5e966c43077504828812bd172704d6aadd2de39e02081e938d5b01d776` |
