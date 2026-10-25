# Causal scaling: first guarded pass

Complete pass01 analysis: `7a0d3d7f9cca6f0b86a4b56d472a37f0156e9d4d9be384574d75135e1ded64b7`. All 144 raw calls remain, including 48 warmups; each of the 48 policy/input processes contributes its two measured calls. The 24 comparisons use ratios of coherent two-call totals, with N = n + m.

Fusion uses fewer instructions on all 24 inputs (ratio 0.892144–0.912745). Cycles, CPU time and wall time each fall on 23/24; CPI rises on every input. The sole loss is random G1 at 1K, the first AB pair: cycles 1.019112, CPU 1.087457, wall 1.091092. Its counted cycles/CPU-ns ratio is 0.937152; these counter and clock boundaries differ, so this is not a direct frequency measurement.

All 24 paired ratios (fused/reference):

| Family | Seed | n | I/N | C/I | C/N | CPU/N | Wall/N |
|---|---:|---:|---:|---:|---:|---:|---:|
| Hierarchy | G1 | 1024 | 0.900721 | 1.000992 | 0.901615 | 0.909296 | 0.908730 |
| Hierarchy | G1 | 16384 | 0.910104 | 1.044894 | 0.950963 | 0.958674 | 0.958751 |
| Hierarchy | G1 | 262144 | 0.910970 | 1.060237 | 0.965844 | 0.979867 | 0.980036 |
| Hierarchy | G1 | 1048576 | 0.910018 | 1.050744 | 0.956196 | 0.963274 | 0.962729 |
| Hierarchy | G2 | 1024 | 0.905234 | 1.016758 | 0.920404 | 0.898399 | 0.898581 |
| Hierarchy | G2 | 16384 | 0.892144 | 1.030161 | 0.919051 | 0.917566 | 0.916960 |
| Hierarchy | G2 | 262144 | 0.911650 | 1.041303 | 0.949305 | 0.941389 | 0.941084 |
| Hierarchy | G2 | 1048576 | 0.912745 | 1.049570 | 0.957990 | 0.959833 | 0.960073 |
| Shuffled | G1 | 1024 | 0.892242 | 1.026662 | 0.916031 | 0.917560 | 0.915678 |
| Shuffled | G1 | 16384 | 0.907782 | 1.044987 | 0.948620 | 0.975750 | 0.974533 |
| Shuffled | G1 | 262144 | 0.908412 | 1.045277 | 0.949542 | 0.949273 | 0.949177 |
| Shuffled | G1 | 1048576 | 0.908617 | 1.053033 | 0.956804 | 0.956363 | 0.956437 |
| Shuffled | G2 | 1024 | 0.898577 | 1.033591 | 0.928761 | 0.926526 | 0.926017 |
| Shuffled | G2 | 16384 | 0.907184 | 1.041297 | 0.944648 | 0.965800 | 0.965796 |
| Shuffled | G2 | 262144 | 0.909030 | 1.061058 | 0.964534 | 0.965167 | 0.965191 |
| Shuffled | G2 | 1048576 | 0.909090 | 1.063880 | 0.967163 | 0.964442 | 0.964760 |
| Random | G1 | 1024 | 0.905501 | 1.125467 | 1.019112 | 1.087457 | 1.091092 |
| Random | G1 | 16384 | 0.906798 | 1.035966 | 0.939411 | 0.943353 | 0.943115 |
| Random | G1 | 262144 | 0.902120 | 1.046900 | 0.944430 | 0.948281 | 0.948068 |
| Random | G1 | 1048576 | 0.904940 | 1.090598 | 0.986926 | 0.981399 | 0.981555 |
| Random | G2 | 1024 | 0.893640 | 1.028109 | 0.918760 | 0.936451 | 0.940044 |
| Random | G2 | 16384 | 0.905255 | 1.031509 | 0.933778 | 0.934493 | 0.934097 |
| Random | G2 | 262144 | 0.906517 | 1.062047 | 0.962763 | 0.971484 | 0.971226 |
| Random | G2 | 1048576 | 0.906241 | 1.055814 | 0.956822 | 0.955337 | 0.955563 |

The six 1M comparisons all improve: cycles 0.956196–0.986926, CPU 0.955337–0.981399, wall 0.955563–0.981555. Both policies have at least 99.9836% P time and 99.9886% P cycles on these largest inputs. This removes a large P/E mixture imbalance as an obvious explanation for these particular six pairs; it does not establish identical cores, cache state, frequency or host interference.

From 16K to 1M, reference I/N changes by 0.990591–1.021609 while CPI grows 1.498611–1.568348 and C/N grows 1.486809–1.585158. Reference counted cycles/CPU-ns changes by 0.984303–1.016995. Fused I/N grows 1.007079–1.022723, CPI 1.529211–1.591728 and C/N 1.549803–1.602995. The size-dependent execution-cost rise remains after fusion.

The fixed Google Benchmark 1.5.2 formula/menu selects N for every instruction curve and N lg N for every cycles/CPU/wall curve, under both policies and both predeclared spans (four sizes and last three). These are descriptive least-squares comparisons, not an actual Google Benchmark run or an asymptotic test. Equal weights on absolute residuals give the largest observations much more numerical influence. All six models and every residual are retained.

The schedule randomizes size positions and pairs policies, but this pass still supplies one process per policy/input and only two correlated in-process measurements. No confidence interval, significance test, quiet-machine claim or mechanism estimate is warranted. One-minute host loads sampled around children ranged 6.635–9.365 on 16 logical CPUs; none crossed that simple busy threshold, which does not prove inactivity. The largest within-process instruction spread is 4.2002% (reference hierarchy G2/16K); maximum cycle spread is 10.9986% in that same process. Keep the separately scheduled mirrored pass separate when it completes.

The result supports fewer instructions and generally lower counted work/cost from fusion on these inputs while preserving the rising cost per instruction. It does not distinguish data-cache, translation, branch-prediction or other pipeline causes; no cache/TLB event was counted.

Exact values and full provenance: [analysis](analysis.json), [calls](calls.csv), [cases](cases.csv), [pairs](pairs.csv), [curves](curves.csv), [all fits](fits.csv), [choices](choices.csv), [residuals](residuals.csv), [machine-readable summary](SUMMARY.json).
