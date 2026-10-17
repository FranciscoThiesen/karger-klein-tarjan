# Selected-prefix retired-counter result: independent raw audit

**PASS:** independently recomputed all 10,494 cells in the four exported tables directly from the completed raw V6 snapshots, using only stdlib integer/Fraction arithmetic. The audit retains all 72 calls (24 warmups and 48 measured calls), all 24 cases, all 18 adjacent-size comparisons and both predeclared endpoint ranges across six family/seed curves. Receipt/raw hashes, PID/identity, unchanged input densities, counter monotonicity/subsets and the recorded Mach timebase were checked. The native source/object/certificate/ownership replay remains the separately completed controller check; this audit did not execute a solver or import an experiment module.

The selected experimental prefix configuration is revision `031062b944b6d060b7549f2d1a0925c8343e5d20`, assertions enabled. These are loaded-host **observer diagnostic** results, not a public default change or a new timing release.

For the 16K→1M range, N=n+m grows 64×. Coherent two-call instructions/N change by **−1.0629% to +1.9523%**, cycles/instruction by **+51.6596% to +58.5996%**, and cycles/N by **+51.5259% to +59.6684%**:

| Family / seed | I/N high ÷ low | C/I high ÷ low | C/N high ÷ low |
|---|---:|---:|---:|
| Hierarchy G1 | 0.989371 | 1.531538 | 1.515259 |
| Hierarchy G2 | 1.009943 | 1.571806 | 1.587435 |
| Shuffled weights G1 | 1.011809 | 1.516596 | 1.534505 |
| Shuffled weights G2 | 1.005466 | 1.531610 | 1.539983 |
| Random G1 | 1.006739 | 1.585996 | 1.596684 |
| Random G2 | 1.019523 | 1.523948 | 1.553701 |

Each table row obeys the exact identity C/N=(I/N)×(C/I), using sum(I)/(2N), sum(C)/sum(I) and sum(C)/(2N). The measured increase in counted cycles per N is predominantly associated with more counted cycles per retired instruction, while counted instruction volume per N is nearly stable over this later range. This is stronger evidence than logical work counts alone against a large hidden instruction-volume increase in these six curves. It does not identify the reason for the higher cycle cost.

The complete 1K→1M range is also retained: I/N grows **1.003353–1.097037×**, C/I **1.557215–1.647213×**, and C/N **1.618862–1.765431×**. The earlier sizes therefore do show a larger finite instruction-volume change in some curves. Neither range establishes an asymptotic complexity theorem or replaces the completed Google fit evidence. All sampled intermediate points, including rises and falls, remain in the CSVs.

The hierarchy G1 16K observation is retained, not removed: its coherent kernel-time share is **4.260773%**. The two measured instruction deltas are **299,965,780 and 288,480,005**; max/min−1 is **3.981480%** (the largest case instruction repeat spread), while range/mean is **3.903767%**. These are different spread definitions. Counter totals include counted task threads and execution levels, including kernel work and the observer boundary. The kernel share is a time share, not an instruction attribution; the available totals do not isolate kernel instructions from application instructions.

Across all 24 coherent measured-case totals, P shares are at least **99.383193% of instructions, 98.534178% of cycles and 97.907287% of recorded CPU ticks**. These are case-total minima, not a claim about every individual call. P shares do not establish fixed core placement, frequency, cache residency or a hardware bottleneck. G1 sizes ran ascending and G2 descending; only two measured calls share each process. Host quietness was not established. The counter envelope encloses the original clock interval and extra boundary work; no capability-floor subtraction was made. Separate median ratios are exported descriptively and were not multiplied to assert the coherent identity.

Evidence: [original capture](/private/tmp/kkt-prefix-rusage-capture01/capture.json), [original analysis](/private/tmp/kkt-prefix-rusage-analysis01/analysis.json), [audit and complete input hashes](AUDIT.json), [independent audit source](audit.py), and independently recomputed [all calls](recomputed/calls.csv), [all cases](recomputed/cases.csv), [adjacent intervals](recomputed/adjacent.csv), [both endpoint ranges](recomputed/endpoints.csv). Raw sources and original exports were unchanged and rehashed after the audit.
