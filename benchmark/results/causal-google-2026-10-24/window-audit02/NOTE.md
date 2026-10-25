# Independent raw Google fit-window audit

PASS. Recomputed all 2,016 fits and 336 window choices directly from the 396 original library process-CPU callback reports, using an independently written stdlib formula and no analyzer/library imports. All **61,488 CSV cells** match, and both reconstructed CSV files are byte-identical to the completed window exports. All twelve actual full-eleven-size labels, coefficients and RMS values also match the raw Google reports within the declared floating-point reconstruction tolerance. Every bound input hash was rechecked before audit publication.

The complete twelve-curve campaign remains separate from the rejected earlier attempt. There is no filtering, averaging across seeds/orders, clock substitution, or replacement of Google's actual full11 selection. The native certificates, main four-clock analysis and ownership checks have their separate audits; this audit concerns original library CPU reports and the window arithmetic.

The fixed 28 intervals are every contiguous subset with at least five of eleven dyadic sizes. Each curve supplies three observations per size, each already averaging two native solves. The independent formula uses N=n+m, original callback order and seconds; coefficient=sum(N-model-value × time)/sum(model-value²), normalized RMS=sqrt(SSE/count)/mean(time). All six source-ordered models are evaluated with strict less-than tie replacement. No project code was executed.

Across all 336 curve-window choices, **322 select N log N and 14 select N**; none selects constant, log N, N² or N³. These are descriptive counts of strongly overlapping views, not independent votes or a significance result. The 14 N choices are confined to three low-size intervals: 1K–16K (8 of 12 curves), 1K–32K (3), and 2K–32K (3). Every other interval, including every interval ending at 64K or above, selects N log N for all twelve curves. All 28 intervals are listed below; zero-count alternatives remain in the CSV/AUDIT.

| Window n | Sizes | N choices | N log N choices |
| --- | ---: | ---: | ---: |
| 1K–16K | 5 | 8 | 4 |
| 1K–32K | 6 | 3 | 9 |
| 1K–64K | 7 | 0 | 12 |
| 1K–128K | 8 | 0 | 12 |
| 1K–256K | 9 | 0 | 12 |
| 1K–512K | 10 | 0 | 12 |
| 1K–1M | 11 | 0 | 12 |
| 2K–32K | 5 | 3 | 9 |
| 2K–64K | 6 | 0 | 12 |
| 2K–128K | 7 | 0 | 12 |
| 2K–256K | 8 | 0 | 12 |
| 2K–512K | 9 | 0 | 12 |
| 2K–1M | 10 | 0 | 12 |
| 4K–64K | 5 | 0 | 12 |
| 4K–128K | 6 | 0 | 12 |
| 4K–256K | 7 | 0 | 12 |
| 4K–512K | 8 | 0 | 12 |
| 4K–1M | 9 | 0 | 12 |
| 8K–128K | 5 | 0 | 12 |
| 8K–256K | 6 | 0 | 12 |
| 8K–512K | 7 | 0 | 12 |
| 8K–1M | 8 | 0 | 12 |
| 16K–256K | 5 | 0 | 12 |
| 16K–512K | 6 | 0 | 12 |
| 16K–1M | 7 | 0 | 12 |
| 32K–512K | 5 | 0 | 12 |
| 32K–1M | 6 | 0 | 12 |
| 64K–1M | 5 | 0 | 12 |

The predefined largest-five-size interval is 64K–1M. All twelve curves select N log N there. N normalized RMS is 3.6523–4.9483%, versus 0.9390–1.5761% for N log N; the N/N-log-N RMS ratio is 2.8093–4.4177. Mean CPU/N increases at every adjacent sampled size in this interval for all twelve curves. Its endpoint increase is 27.0986–39.2868%. This does **not support an observed CPU/N plateau over the sampled upper interval**. It neither proves an asymptotic N log N law nor rules out a different regime or eventual plateau beyond 1M.

| Curve | Family | Seed | Order | N / N log N choices across all 28 | Upper-five N RMS % | Upper-five N log N RMS % | CPU/N 1M ÷ 64K |
| ---: | --- | ---: | --- | ---: | ---: | ---: | ---: |
| 0 | gnm_random | 19000043 | ascending | 3 / 25 | 4.9483 | 1.4484 | 1.361857 |
| 1 | leaf_hierarchy4 | 19000013 | ascending | 1 / 27 | 4.5731 | 1.2484 | 1.285720 |
| 2 | leaf_shuffled4 | 19000013 | ascending | 1 / 27 | 4.1484 | 0.9390 | 1.355185 |
| 3 | leaf_hierarchy4 | 19000043 | ascending | 1 / 27 | 4.1397 | 0.9526 | 1.270986 |
| 4 | leaf_shuffled4 | 19000043 | ascending | 2 / 26 | 3.6523 | 1.0572 | 1.365478 |
| 5 | gnm_random | 19000013 | ascending | 0 / 28 | 4.7500 | 1.3960 | 1.373516 |
| 6 | gnm_random | 19000013 | descending | 0 / 28 | 4.5544 | 1.4058 | 1.387384 |
| 7 | leaf_shuffled4 | 19000043 | descending | 3 / 25 | 3.9449 | 1.0819 | 1.376015 |
| 8 | leaf_hierarchy4 | 19000043 | descending | 1 / 27 | 4.4277 | 1.5761 | 1.285373 |
| 9 | leaf_shuffled4 | 19000013 | descending | 1 / 27 | 3.7322 | 1.1765 | 1.358615 |
| 10 | leaf_hierarchy4 | 19000013 | descending | 1 / 27 | 4.5469 | 1.1920 | 1.278766 |
| 11 | gnm_random | 19000043 | descending | 0 / 28 | 4.8135 | 1.3380 | 1.392868 |

Even the final doubling, 512K→1M, increases CPU/N by 3.1320–6.1763% across the twelve curves. This is descriptive adjacent arithmetic, not an independently estimated exponent. Original all-size CPU/N means remain in AUDIT.json, including lower-size irregularities; no curve was chosen as representative.

The coefficient-weight identity is also verified in every window. For the N model,

```
a = sum(N_i*T_i)/sum(N_i²)
  = sum((N_i²/sum(N_i²))*(T_i/N_i)).
```

The full-eleven-size largest weight is exactly 1048576/1398101 = 75.0000178814%; the top two total 1310720/1398101 = 93.7500223517%. For the largest-five-size window these are 256/341 = 75.0733137830% and 320/341 = 93.8416422287%. Common family density and three repetitions cancel. These are weights in the linear coefficient, not residual shares, confidence weights or grounds for discarding smaller observations.

Original library reports contain the actual full11 result; all twelve actual labels are N log N. Subwindow selections are offline reconstructions only. A smaller RMS within a fixed six-model menu does not isolate a cache mechanism or establish asymptotic complexity. Repeated callbacks share processes, opposite size orders share a machine, and overlapping windows reuse the same observations. No CI, p-value, hardware independence or corrected timing claim is made.

Artifacts: [AUDIT.json](AUDIT.json), [independent script](audit.py), [raw library CPU observations](raw-library-cpu-observations.csv), [all window counts](window-choice-counts.csv), [recomputed fits](recomputed-model_fits.csv), [recomputed choices](recomputed-window_choices.csv). No native execution, graph generation, experiment imports or rendering occurred.
