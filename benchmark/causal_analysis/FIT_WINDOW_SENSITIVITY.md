# Predeclared Google CPU fit-window sensitivity

This optional arithmetic stage accepts only a complete `analyze_google.py` output. It does not inspect an active capture or launch a native command. It binds the completed analysis/export hashes, source formula and published capture. It does not repeat the original runner validation; the strict completed analysis is its prerequisite.

Before any results are read, the design includes **every contiguous interval containing at least five of the eleven dyadic sizes**: 7 five-size windows, 6 six-size windows, 5 seven-size windows, 4 eight-size windows, 3 nine-size windows, 2 ten-size windows and 1 full eleven-size window, totaling 28. Every one of the twelve original curves remains separate. There are 2,016 model rows (12 × 28 × 6) and 336 window-choice rows. Both `N` and `N log N` RMS values appear in every choice row alongside the rest of the menu.

The observations are the actual library process-CPU callback means: three per size, with each callback timing two native solves. Fits retain original callback order, seconds internally, `N=n+m`, the pinned Google Benchmark v1.5.2 six-model menu, through-origin least squares and its strict less-than tie rule. No native-clock or instruction alternative is used to choose a better-looking window. The full eleven-size reconstruction must agree with the actual exported library CPU label, coefficient and RMS; that actual label is preserved as a separate field in every row. Window choices do not replace it.

For the linear model `T=aN`, differentiating `sum((T_i-aN_i)^2)` gives

```
a = sum(N_i T_i) / sum(N_i²)
  = sum(w_i (T_i/N_i)),  where w_i=N_i²/sum(N_i²).
```

Thus equal weight on absolute duration residuals gives large sizes much greater influence on the fitted linear time-per-item coefficient. With eleven dyadic sizes and three observations at each size, the largest size contributes `3145728/4194303`, approximately **75.000018%**, of `sum(N²)`; the two largest together contribute `3932160/4194303`, approximately **93.750022%**. The graph-family multiplier in `N` and the three repetitions cancel. These are coefficient weights, not fractions of the residual sum of squares, confidence weights or proof that smaller points are irrelevant to model selection. Each window exports its own exact largest/two-largest weights and verifies the weighted-mean coefficient identity.

This tests finite-range model sensitivity without choosing a winning interval. All overlapping windows reuse observations and are strongly dependent; they are not independent votes or new experiments. No asymptotic, causal, significance, cache or frequency conclusion follows from the preferred labels. No interval or clock may be substituted after seeing these results.

After root releases a complete analysis, the intended command is:

```sh
/usr/local/opt/python@3.14/bin/python3.14 -B benchmark/causal_analysis/fit_window_sensitivity.py \
  --analysis benchmark/results/causal-google-2026-10-24/analysis02/analysis.json \
  --output benchmark/results/causal-google-2026-10-24/window-sensitivity02
```

Preparation is source-only. No current Google capture or result has been read by this preparation.
