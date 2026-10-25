# Why a small global RMS can coexist with a 16K prediction error

Confirmed from the twelve untouched raw Google JSON files. The **actual exported N log N CPU coefficients overpredict the mean 16K callback CPU time by 13.21605937796968–21.25355835270515%**, while the exported global normalized RMS is **1.5504502027250633–2.424814630272186%**. The reported lower endpoint 13.216059377969657% agrees within 2.4×10⁻¹⁴ percentage points (floating-point arithmetic order); there is no material discrepancy.

This calculation uses `N=n+m`: 278,528 for random at n=16,384, and 540,672 for either leaf family. The mean is the three raw library callback CPU observations at that size; each callback already averages two native solver calls. The prediction is the **exported** coefficient times `N log2(N)`, with the pinned Google implementation's `1.44269504088896340736 × N × log(N)` evaluation. No native or other clock was substituted. All twelve raw full-range models are N log N.

| Curve | Family | Seed | Order | 16K mean CPU ms | Predicted ms | Overprediction % | Global RMS % |
| ---: | --- | ---: | --- | ---: | ---: | ---: | ---: |
| 0 | gnm_random | 19000043 | ascending | 7.610833 | 8.908275 | 17.047304 | 2.234820 |
| 1 | leaf_hierarchy4 | 19000013 | ascending | 15.121333 | 17.956905 | 18.752128 | 1.976620 |
| 2 | leaf_shuffled4 | 19000013 | ascending | 13.659000 | 16.156438 | 18.284194 | 1.550450 |
| 3 | leaf_hierarchy4 | 19000043 | ascending | 14.782167 | 17.923903 | 21.253558 | 1.567009 |
| 4 | leaf_shuffled4 | 19000043 | ascending | 14.148000 | 16.017808 | 13.216059 | 1.679987 |
| 5 | gnm_random | 19000013 | ascending | 7.714333 | 8.784940 | 13.878151 | 2.128769 |
| 6 | gnm_random | 19000013 | descending | 7.643167 | 8.771257 | 14.759459 | 2.147662 |
| 7 | leaf_shuffled4 | 19000043 | descending | 13.747500 | 15.963320 | 16.117983 | 1.749231 |
| 8 | leaf_hierarchy4 | 19000043 | descending | 14.820333 | 17.767536 | 19.886212 | 2.424815 |
| 9 | leaf_shuffled4 | 19000013 | descending | 13.625833 | 16.026300 | 17.617028 | 1.869829 |
| 10 | leaf_hierarchy4 | 19000013 | descending | 14.740000 | 17.787060 | 20.672051 | 1.895587 |
| 11 | gnm_random | 19000043 | descending | 7.578667 | 8.767821 | 15.690816 | 2.073622 |

The source formula fits through the origin using absolute duration errors, then normalizes RMS by the **global mean duration** across all 33 observations:

```
a = sum(g(N_i) T_i) / sum(g(N_i)^2)
e_i = T_i - a g(N_i)
R = sqrt(sum(e_i^2)/33) / mean(T_i)
R^2 = mean((e_i/T_i)^2 × (T_i/mean(T_i))^2).
```

It is not the RMS of percentage errors, and it is not a bound on any individual size's percentage error. The 16K means are only 5.6524–6.0464% of the global mean. Thus a 13–21% local bias is much smaller when divided by the global mean; its three observations also contribute only three of 33 squared residual terms. The three-point **mean-bias component alone** contributes about 0.2409–0.3622% in RMS units, before adding within-size variation and all other sizes in quadrature. A visually small global RMS therefore does not imply uniformly accurate predictions at small sizes.

There is a related, distinct coefficient-weight effect. For the **linear model** g(N)=N,

```
a = sum(w_i × (T_i/N_i)),  w_i=N_i²/sum(N_i²).
```

With eleven dyadic sizes and three equal repetitions per size, the largest-size group has exactly `1048576/1398101 = 75.0000178813977%` of the coefficient weight, and the two largest groups have `1310720/1398101 = 93.75002235174712%`. The finite correction matters: these are approximately 75% and 93.75%, not exactly those limits. The common factor in N=n+m and the repetition count cancel.

**Those two percentages belong to the linear coefficient, not the selected N log N coefficient.** In the general identity, weights are g(N_i)²/sum(g(N_i)²) applied to T_i/g(N_i). For the actual N log N fits here, the largest-size group weighs 76.981008–77.058975%, and the two largest weigh 94.720053–94.757356%; the small family difference comes from log(n+m). None of these coefficient weights is a residual share, a confidence weight or evidence that the smaller sizes can be removed.

The independent [derivation](derive.py) reconstructs each selected coefficient and global RMS directly from the 396 raw library CPU observations and checks them against the exported values. [CALCULATIONS.json](CALCULATIONS.json) binds every raw/source hash; [calculations.csv](calculations.csv) preserves all twelve predictions and weights; [residuals.csv](residuals.csv) preserves all 396 original CPU observations with both local and global-normalized residuals. Final input hashes were rechecked. No analyzer import, workload, native command, new fit selection, existing-artifact edit or rendering was performed. This explains the finite fit's interpretation; it does not establish an asymptotic law or hardware mechanism.
