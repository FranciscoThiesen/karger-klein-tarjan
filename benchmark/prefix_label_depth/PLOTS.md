# Prefix-label screen figures

Prepared source only. Root owns execution and visual review. The independent
prefix sibling uses composed/depth parent
`92ff6eb3e4cc33e1d082f0b05f1985465314aa23`. Install these reporting files outside
the frozen native build inventory; they do not alter source, flags or gates.
The renderer launches no compiler or solver. After installation and release:

```
python3 -m unittest discover -s benchmark/prefix_label_depth -p 'test_plot_results.py' -v
```

The producer takes `--timing <completed-analysis-directory>`, optional `--phase`
and `--control` directories, and `--output <new-exclusive-directory>`. It calls
the frozen runner's strict reload, reconstructs tables through the frozen
analyzer, and requires exact CSV headers/order/cells. Inputs and outputs are
hashed and rechecked. Failed attempts remain; rendering does not mark visual
review complete. Root must inspect all PNGs and preserve its review separately.

The four possible figures show runtime per N, timing ratios, direct unchanged
parent controls, and signed phase contributions. Both native clocks, all 24
inputs and complete min–max ranges stay visible. Ratios distinguish medians of
paired ratios from ratios of separate medians; control comparisons retain
prefix/reference, old_parent/reference and prefix/old_parent. Losses remain.
The x-axis is vertices n; normalization and custom fits use N=n+m. Four-size
screen fits (two control sizes) are explicitly not Google Benchmark results.
G1 ascending/G2 descending confounds graph seed with size order; figures state
this limitation and do not claim a crossover or universal dominance.

Signed phase groups are minimum scan, LCA construction, query gather, all other
collected phases, and outside-collector time. Exact rational groups sum to the
net total before float plotting. Every individual phase remains in exported
CSV. Construction includes both the retained depth helper and added labels:
its two sequential scope entries do not double `lca_calls`, and durations are
not halved or otherwise normalized by entry count. Query gather is not a direct
memory-latency measurement. Instrumented phase differences neither replace
uninstrumented timings nor establish a hardware cause. No legacy table elision
is implied: the candidate retains them and adds 16V bytes of logical label
payload, plus 8V bytes of constructor scratch.

Prepared tests cover strict CSV headers and exact cells, full input matrices,
signed grouping/zero parts, both-zero/undefined ratios and reload provenance.
No prepared test or rendering has been executed.
