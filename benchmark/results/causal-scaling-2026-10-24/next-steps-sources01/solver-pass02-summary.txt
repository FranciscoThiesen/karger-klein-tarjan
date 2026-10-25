# Causal scaling: second guarded pass

Complete analysis SHA `0420b3e7f9aa3d8e6f7d2716adf05e74782c00d15b0be41faf309ce658a68778`. All 144 calls remain (48 warmups, 96 measured); 24 paired comparisons use coherent two-call totals with N=n+m.

Fusion reduces I/N, C/N and CPU/N on all 24 cases; wall/N falls on 23. CPI rises on all 24. The sole wall loss is shuffled G1/1K: wall 1.006454, CPU 0.997989 and cycles 0.973567. No case is removed.

| Family | Seed | n | I/N ratio | C/I ratio | C/N ratio | CPU/N ratio | Wall/N ratio |
|---|---:|---:|---:|---:|---:|---:|---:|
| Hierarchy | G1 | 1024 | 0.901672 | 1.005507 | 0.906638 | 0.911392 | 0.910613 |
| Hierarchy | G1 | 16384 | 0.901281 | 1.052314 | 0.948431 | 0.949267 | 0.952214 |
| Hierarchy | G1 | 262144 | 0.910173 | 1.046002 | 0.952043 | 0.952893 | 0.952904 |
| Hierarchy | G1 | 1048576 | 0.914210 | 1.070747 | 0.978888 | 0.975920 | 0.976122 |
| Hierarchy | G2 | 1024 | 0.906048 | 1.022813 | 0.926718 | 0.951289 | 0.951867 |
| Hierarchy | G2 | 16384 | 0.893184 | 1.015365 | 0.906908 | 0.904624 | 0.904660 |
| Hierarchy | G2 | 262144 | 0.909908 | 1.051274 | 0.956563 | 0.959719 | 0.957993 |
| Hierarchy | G2 | 1048576 | 0.911032 | 1.066386 | 0.971512 | 0.971505 | 0.971691 |
| Shuffled | G1 | 1024 | 0.892269 | 1.091113 | 0.973567 | 0.997989 | 1.006454 |
| Shuffled | G1 | 16384 | 0.909543 | 1.054409 | 0.959030 | 0.959006 | 0.959024 |
| Shuffled | G1 | 262144 | 0.912228 | 1.058530 | 0.965621 | 0.961717 | 0.961815 |
| Shuffled | G1 | 1048576 | 0.910480 | 1.064806 | 0.969485 | 0.965030 | 0.965327 |
| Shuffled | G2 | 1024 | 0.897760 | 1.010265 | 0.906976 | 0.904358 | 0.904076 |
| Shuffled | G2 | 16384 | 0.897851 | 1.013241 | 0.909739 | 0.929661 | 0.928981 |
| Shuffled | G2 | 262144 | 0.908797 | 1.059659 | 0.963014 | 0.962979 | 0.962911 |
| Shuffled | G2 | 1048576 | 0.909779 | 1.068904 | 0.972466 | 0.959380 | 0.959533 |
| Random | G1 | 1024 | 0.907753 | 1.051494 | 0.954497 | 0.953947 | 0.951506 |
| Random | G1 | 16384 | 0.903976 | 1.037378 | 0.937765 | 0.975368 | 0.974195 |
| Random | G1 | 262144 | 0.905664 | 1.045305 | 0.946695 | 0.947831 | 0.948051 |
| Random | G1 | 1048576 | 0.906792 | 1.063073 | 0.963986 | 0.963912 | 0.963837 |
| Random | G2 | 1024 | 0.894792 | 1.023896 | 0.916174 | 0.903002 | 0.905625 |
| Random | G2 | 16384 | 0.904395 | 1.045820 | 0.945834 | 0.942021 | 0.941243 |
| Random | G2 | 262144 | 0.905482 | 1.061799 | 0.961440 | 0.965278 | 0.965777 |
| Random | G2 | 1048576 | 0.905448 | 1.062288 | 0.961846 | 0.957816 | 0.957779 |

All six 1M cases improve: C/N 0.961846–0.978888, CPU/N 0.957816–0.975920 and wall/N 0.957779–0.976122. P-time share is at least 99.9435% and P-cycle share at least 99.9652% on these largest cases. This bounds one composition confound, not all frequency/core/cache-state differences.

Reference 16K→1M I/N changes by 0.987531–1.020280 while CPI grows 1.432747–1.540498 and C/N 1.414882–1.562869. Fused I/N grows 1.000650–1.021467, CPI 1.506812–1.598279 and C/N 1.512438–1.614749. Fusion retains the cost-per-instruction scaling issue.

Every instruction fit chooses N and every cycles/CPU/wall fit chooses N lg N, for both policies and both declared spans. These three/four-size fits use the fixed Google Benchmark 1.5.2 no-intercept absolute-residual formula, not a new Google Benchmark execution or proof of asymptotic complexity. Individual calls share a process; model choice and residuals are descriptive, not independent statistical samples.

Sampled one-minute host load spans 5.782–8.447 on 16 logical CPUs; no child crosses that simple busy threshold, which does not prove a quiet machine. Largest within-process instruction spread is 4.0568%, and cycle spread 13.2798%, both reference hierarchy G2/16K. No clock or counter is adjusted.

Full tables: [calls](calls.csv), [cases](cases.csv), [pairs](pairs.csv), [curves](curves.csv), [fits](fits.csv), [choices](choices.csv), [residuals](residuals.csv), [summary JSON](SUMMARY.json). See the separately preserved [two-pass comparison](../comparison01/SUMMARY.md); no observations are pooled.
