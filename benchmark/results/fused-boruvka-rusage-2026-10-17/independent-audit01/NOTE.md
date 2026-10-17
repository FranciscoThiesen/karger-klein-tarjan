# Independent completed fusion counter audit

**PASS:** all 27,000 cells in the five analysis tables were reconstructed directly from the 144 raw calls, and every reconstructed CSV byte hash matches the strict analysis. All 48 warmups remain in the evidence; comparisons use two measured calls per policy for each of all 24 inputs. No experiment module, native process, test, renderer or native gate was run by this audit. Root owns the completed prerequisite replay.

In this run, fusion has fewer retired instructions/N and counted cycles/N in all 24 pairs, but higher counted cycles/instruction in all 24. CPU and wall time are lower in 21 pairs and higher in three. The 1M hierarchy G2 pair is a material counter/clock disagreement: cycles are 0.930698× while CPU and wall are about 1.9324×. Both fused repetitions exhibit the disagreement. This remains a loss in the record; it is neither discarded nor corrected by normalizing clocks to counters.

Across all24, fused/reference instruction ratios are 0.889889–0.912691, cycle ratios0.904024–0.963077 and CPI ratios1.015884–1.060018. Across the six1M pairs they are0.905720–0.910724,0.930698–0.961113 and1.021933–1.060018, respectively. CPI rises mechanically because instructions fall proportionally more than cycles; this does not identify a worsening memory mechanism.

The baseline is a fresh selected031 composed/prefix build, not the public default or another candidate. All paired input/fingerprint/seed/n/m identities match. N=n+m, with m=32n for hierarchy/shuffled hierarchy and16n for random. G1 sizes ascend and G2 descend, so seed and size order remain confounded. The process schedule has12 AB and12 BA pairs. Ratios below use coherent sums of the two measured calls; separately medianed per-call ratios remain in the five CSVs.

| Family | Seed | n | I/N | C/I | C/N | Wall/N | CPU/N |
|---|---|---:|---:|---:|---:|---:|---:|
| Hierarchy | G1 | 1024 | 0.902219 | 1.043512 | 0.941476 | 0.938764 | 0.939572 |
| Hierarchy | G1 | 16384 | 0.912691 | 1.042552 | 0.951527 | 0.950908 | 0.950959 |
| Hierarchy | G1 | 262144 | 0.910265 | 1.058018 | 0.963077 | 0.963138 | 0.963140 |
| Hierarchy | G1 | 1048576 | 0.910373 | 1.055736 | 0.961113 | 0.958941 | 0.958948 |
| Hierarchy | G2 | 1024 | 0.906328 | 1.021222 | 0.925562 | 0.991209 | 0.991426 |
| Hierarchy | G2 | 16384 | 0.895557 | 1.024376 | 0.917387 | 0.919790 | 0.919757 |
| Hierarchy | G2 | 262144 | 0.910165 | 1.049481 | 0.955200 | 0.959683 | 0.959682 |
| Hierarchy | G2 | 1048576 | 0.910724 | 1.021933 | 0.930698 | 1.932431 | 1.932418 |
| Shuffled hierarchy | G1 | 1024 | 0.891161 | 1.021217 | 0.910069 | 0.867331 | 0.868512 |
| Shuffled hierarchy | G1 | 16384 | 0.908627 | 1.056169 | 0.959664 | 0.956404 | 0.956424 |
| Shuffled hierarchy | G1 | 262144 | 0.908275 | 1.051890 | 0.955405 | 0.954980 | 0.954979 |
| Shuffled hierarchy | G1 | 1048576 | 0.908498 | 1.056423 | 0.959758 | 0.968750 | 0.968757 |
| Shuffled hierarchy | G2 | 1024 | 0.898853 | 1.020094 | 0.916915 | 1.010489 | 1.010866 |
| Shuffled hierarchy | G2 | 16384 | 0.889889 | 1.015884 | 0.904024 | 0.997047 | 0.997041 |
| Shuffled hierarchy | G2 | 262144 | 0.908596 | 1.049576 | 0.953641 | 0.988119 | 0.988116 |
| Shuffled hierarchy | G2 | 1048576 | 0.908355 | 1.047196 | 0.951225 | 0.954135 | 0.954137 |
| Random | G1 | 1024 | 0.903970 | 1.033648 | 0.934387 | 0.937570 | 0.935913 |
| Random | G1 | 16384 | 0.906489 | 1.044154 | 0.946514 | 0.936267 | 0.936269 |
| Random | G1 | 262144 | 0.905510 | 1.058936 | 0.958876 | 0.957203 | 0.957201 |
| Random | G1 | 1048576 | 0.905720 | 1.060018 | 0.960079 | 0.953113 | 0.953132 |
| Random | G2 | 1024 | 0.896763 | 1.027908 | 0.921790 | 0.921918 | 0.920467 |
| Random | G2 | 16384 | 0.905469 | 1.052938 | 0.953403 | 1.096529 | 1.096179 |
| Random | G2 | 262144 | 0.904550 | 1.059280 | 0.958172 | 0.806940 | 0.806941 |
| Random | G2 | 1048576 | 0.906375 | 1.056483 | 0.957570 | 0.979434 | 0.979427 |

All three clock losses are G2/AB pairs: hierarchy1M, shuffled hierarchy1K, and random16K. Their counted cycle ratios are0.930698,0.916915 and0.953403, whereas CPU ratios are1.932418,1.010866 and1.096179. Their fused/reference counted cycles-per-CPU-nanosecond ratios are0.481624,0.907059 and0.869751. [All24 exact rate identities](paired_rate_diagnostics.csv) retain these disagreements.

For hierarchy G2/1M, the six calls are:

| Policy | Call | Instructions | Counted cycles | CPU seconds | Wall seconds | Counted C/CPU ns |
|---|---|---:|---:|---:|---:|---:|
| reference | warmup | 19260620856 | 5544347880 | 1.472098000 | 1.472088791 | 3.766290 |
| reference | 1 | 18635091207 | 5247394917 | 1.390741000 | 1.390739500 | 3.773093 |
| reference | 2 | 18631807428 | 5233312108 | 1.398798000 | 1.398797125 | 3.741292 |
| fused | warmup | 17256911553 | 5033343549 | 2.779522000 | 2.779519667 | 1.810867 |
| fused | 1 | 17077166509 | 4906756366 | 2.712409000 | 2.712446333 | 1.809003 |
| fused | 2 | 16862682113 | 4847621044 | 2.678145000 | 2.678142041 | 1.810067 |

The measured CPU repeat max/min is1.005793 for reference and1.012794 for fusion; counted-cycle max/min is1.002691 and1.012199. The separately paired CPU ratios are1.950334 and1.914605; the warmup ratio is1.888137. Thus one unstable measured outlier does not explain the coherent1.932418 ratio. Two repeats are still only two repeats, not an estimate of cross-run reliability.

Every reported P-instruction, P-cycle, user-P-time and system-P-time delta equals its corresponding total for all six calls in that pair. The reported core-class shares therefore show no imbalance in this anomaly. They do not identify a particular P core or establish clock settings, PMU calibration or thermal/power state. CPU and steady wall also track closely, so the observed slowdown is not just a wall-only waiting gap. The maximum external counter-envelope wall bound exceeds the inner wall clock by at most0.002050% across these six calls; that establishes small bracketing time, not exact cycle-counter calibration.

Chronology matters. The six largest G1 launches18–23 have coherent counted C/CPU-ns rates around3.74–3.78. Hierarchy G2 reference launch24 remains3.757147; fused launch25 is1.809532. Immediately following shuffled G2 launches26/27 are1.806033 and1.811561. The later random G2 pair is also at lower rates. The complete [48-process timeline](case_rate_timeline.csv) and [144-call diagnostics](call_rate_diagnostics.csv) preserve every other value, including the tiny G1 hierarchy pair with zero reported P shares. This is an observed chronological rate discontinuity across separate processes, not proof of its cause.

The exact algebra is CPU_B/CPU_A=(C_B/C_A)/[(C_B/CPU_B)/(C_A/CPU_A)]. For the large hierarchy anomaly,0.930698/0.481624≈1.932418. The numerator and CPU clocks have different boundaries; counted C/CPU ns is not a direct GHz reading. Do not relabel it as a measured frequency change or use it to manufacture a corrected speedup.

Both policies still show rising cycles per N over the predeclared16K→1M span. The complete endpoint ranges below retain all six family/seed curves; the1K span is also retained. Clock ranges reflect the observed process/order variability.

| Span | Policy | I/N growth | C/I growth | C/N growth | Wall/N growth | CPU/N growth |
|---|---|---|---|---|---|---|
| 1K→1M | reference | 1.004976–1.099827 | 0.946319–1.600216 | 0.969522–1.704597 | 0.641752–1.691897 | 0.641497–1.691539 |
| 1K→1M | fused | 1.009850–1.111615 | 0.957405–1.618117 | 0.989744–1.797667 | 0.655545–1.889734 | 0.654726–1.886779 |
| 16K→1M | reference | 0.986419–1.020884 | 1.419728–1.542294 | 1.411458–1.556672 | 0.727761–1.562575 | 0.727740–1.562592 |
| 16K→1M | fused | 1.006759–1.021905 | 1.424508–1.561797 | 1.455712–1.572354 | 1.296977–1.575776 | 1.297312–1.575718 |

Sparse host snapshots report one-minute loads8.3779 before,6.1758 at midpoint and7.5317 after on16 logical CPUs; each explicitly says quietness was unverified. Only the before snapshot is bound inside the capture declaration; all three are separately hash-bound by this review. A moderate load average does not certify a quiet or stationary machine.

Actionable conclusion: the uniform instruction and counted-cycle reductions justify keeping fusion as a candidate, while this campaign does not establish a uniform elapsed-time gain. Keep the three clock losses and the complete rate timeline. Before a broad speed claim, a predeclared confirmation with unchanged-binary controls and both pair directions should test whether the rate discontinuity recurs; more within-process repeats alone would not remove a process-to-process change. Do not claim the size-dependent cycle-cost increase was eliminated:16K→1M C/N still rises1.456–1.572× under fusion. No new Google Benchmark fit, cache cause, frequency cause or adoption is established here.

Files: [raw arithmetic proof](AUDIT.json), [rate/repeat supplement](RATE_AUDIT.json), [auditor source](audit.py), [supplement source](rate_audit.py), [two-literal activation](ACTIVATION.json), and [all exact reconstructed CSVs](recomputed/). The complete source/capture/analysis and sparse-host bindings are in REVIEW.json.
