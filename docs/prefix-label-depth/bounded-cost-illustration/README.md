# Why a linear runtime can receive an N log N label

This is a mathematical illustration, **not a KKT measurement, a new Google
Benchmark run, or a fitted model of this computer**.

Consider the deliberately simple function

```
T(N) = N + 2 max(0, N − 65,536).
```

For every positive N, `N ≤ T(N) ≤ 3N`. Its asymptotic complexity is therefore
Θ(N), without needing measurements. Below the threshold each item costs one
unit. Above it, the average cost rises towards three; it never grows without
bound. The constants are illustrative, not inferred from the KKT results.

Now apply the through-origin least-squares rule used by the pinned
[Google Benchmark implementation](https://github.com/google/benchmark/blob/73d4d5e8d6d449fc8663765a42aa8aeeee844489/src/complexity.cc).
Each model receives its best single multiplier; the smallest normalized RMS
error wins. The arithmetic script retains all six model scores and exact
rational coefficients/SSE values. It does not call the library or measure CPU
time. At the power-of-two sample sizes used here, each basis is an integer.

| Synthetic range | N error | N log₂ N error | Lowest-error model of all six |
|---|---:|---:|---|
| 1K–1M | 12.3802% | 6.8503% | N log₂ N |
| 1K–2M | 7.1728% | 3.9924% | N log₂ N |
| 1K–4M | 4.0939% | 4.2626% | N |
| 1K–8M | 2.3077% | 5.0449% | N |
| 1K–16M | 1.2867% | 5.5688% | N |

The function never changed its asymptotic class. Its fitted name changed as
the observation window expanded. Every window retains every earlier point;
no warmup, sample, loss or real benchmark was removed to produce this example.
Above the threshold the function is exactly affine, `3N−131,072`, which the
one-coefficient model menu does not represent directly.

![A provably linear synthetic function and its changing finite-range fit](render02/bounded-linear-cost.png)

[Download the vector figure](render02/bounded-linear-cost.svg). All six model scores are in [the CSV](render02/all-six-model-scores.csv).

This explains a logical possibility in the real investigation. Bounded
changes in cost per operation can make linear work look superlinear in a
finite timing fit. Memory access, scheduling and instruction behavior could
contribute such changes; this illustration does not establish any of them
for KKT. Nor does its synthetic 4M fit crossover predict a KKT crossover.

The real implementation should be judged by certified answers, measured work,
time per input element, comparable fresh controls, and wins and losses across
families. A more favorable complexity label is useful supporting evidence,
not a substitute for those results.
