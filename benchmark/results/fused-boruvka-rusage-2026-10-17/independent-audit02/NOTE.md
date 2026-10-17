# Independent fusion audit: separate complete repeat02

**PASS:** all 27,000 cells in all five tables were reconstructed from the second campaign’s 144 raw calls; every reconstructed CSV byte hash matches strict analysis02. Campaign 01 is preserved unchanged and is not pooled with this repeat. The source delta changes only the two input paths and their two closed-result hashes; the rate-diagnostic source is byte-identical to audit01. Both standalone scripts used only stdlib arithmetic, after root released the complete evidence.

Campaign 02 again has fewer instructions/N and counted cycles/N in all 24 pairs, with higher counted cycles/instruction in all 24. Both clocks are lower in all 24. This corroborates the direction of the instruction/cycle result across two separately retained campaigns. It does **not** certify a uniform speedup: the same 1M hierarchy G2 pair that took about1.93× the control clock in 01 now takes0.622038× wall and0.632077× CPU, alongside another large change in counted cycles per CPU nanosecond.

Across all 24 in 02, instruction ratios span 0.889283–0.911340, cycle ratios 0.895893–0.966515, CPI ratios 1.007434–1.067047, wall ratios 0.622038–0.981156 and CPU ratios 0.632077–0.981162. The six 1M instruction ratios are0.905785–0.910632 and cycle ratios 0.945846–0.966515. All five other largest clock ratios are about0.945–0.967; the exceptionally large hierarchy G2 clock improvement must not stand for a repeatable algorithmic gain.

Baseline/pairing remain fresh selected031 composed/prefix versus fused two-round contraction, not the public default. All fingerprints, actual seeds, n andm join. N=n+m; hierarchy/shuffledm=32n, randomm=16n. The unchanged schedule retains 12 AB/12 BA pairs; G1 ascends and G2 descends, so seed/size order remain confounded. The table uses coherent sums of two measured calls; all 48 warmups and separately medianed ratios remain in evidence.

| Family | Seed | n | I/N | C/I | C/N | Wall/N | CPU/N |
|---|---|---:|---:|---:|---:|---:|---:|
| Hierarchy | G1 | 1024 | 0.902494 | 1.037102 | 0.935977 | 0.950619 | 0.951276 |
| Hierarchy | G1 | 16384 | 0.911340 | 1.045889 | 0.953161 | 0.953420 | 0.953442 |
| Hierarchy | G1 | 262144 | 0.911232 | 1.048575 | 0.955496 | 0.945488 | 0.945454 |
| Hierarchy | G1 | 1048576 | 0.910632 | 1.054313 | 0.960091 | 0.957015 | 0.957008 |
| Hierarchy | G2 | 1024 | 0.906372 | 1.018628 | 0.923256 | 0.923182 | 0.921931 |
| Hierarchy | G2 | 16384 | 0.910861 | 1.041687 | 0.948832 | 0.950831 | 0.950905 |
| Hierarchy | G2 | 262144 | 0.910430 | 1.058448 | 0.963643 | 0.961287 | 0.961289 |
| Hierarchy | G2 | 1048576 | 0.910321 | 1.049653 | 0.955521 | 0.622038 | 0.632077 |
| Shuffled hierarchy | G1 | 1024 | 0.891102 | 1.010841 | 0.900762 | 0.866602 | 0.867637 |
| Shuffled hierarchy | G1 | 16384 | 0.889283 | 1.007434 | 0.895893 | 0.895916 | 0.895901 |
| Shuffled hierarchy | G1 | 262144 | 0.908261 | 1.046279 | 0.950295 | 0.950147 | 0.950147 |
| Shuffled hierarchy | G1 | 1048576 | 0.908593 | 1.041001 | 0.945846 | 0.944750 | 0.944750 |
| Shuffled hierarchy | G2 | 1024 | 0.899422 | 1.025324 | 0.922199 | 0.921828 | 0.922273 |
| Shuffled hierarchy | G2 | 16384 | 0.891672 | 1.018622 | 0.908277 | 0.960622 | 0.960650 |
| Shuffled hierarchy | G2 | 262144 | 0.908496 | 1.047313 | 0.951480 | 0.953320 | 0.953314 |
| Shuffled hierarchy | G2 | 1048576 | 0.908470 | 1.046300 | 0.950532 | 0.948570 | 0.948563 |
| Random | G1 | 1024 | 0.903547 | 1.026295 | 0.927306 | 0.961600 | 0.962779 |
| Random | G1 | 16384 | 0.906516 | 1.043233 | 0.945707 | 0.927104 | 0.927208 |
| Random | G1 | 262144 | 0.905806 | 1.066829 | 0.966340 | 0.981156 | 0.981162 |
| Random | G1 | 1048576 | 0.905810 | 1.056443 | 0.956937 | 0.955778 | 0.955778 |
| Random | G2 | 1024 | 0.897224 | 1.029601 | 0.923782 | 0.923683 | 0.923954 |
| Random | G2 | 16384 | 0.905346 | 1.046488 | 0.947434 | 0.948230 | 0.948253 |
| Random | G2 | 262144 | 0.905705 | 1.056299 | 0.956696 | 0.956390 | 0.956394 |
| Random | G2 | 1048576 | 0.905785 | 1.067047 | 0.966515 | 0.966800 | 0.966802 |

The retained hierarchy G2/1M calls make the clock caveat concrete:

| Policy | Call | Instructions | Cycles | CPU seconds | Wall seconds | Counted C/CPU ns | P-time share |
|---|---|---:|---:|---:|---:|---:|---:|
| reference | warmup | 19266858233 | 5462241957 | 3.583852000 | 943.891080291 | 1.524126 | 0.997899 |
| reference | 1 | 18644158851 | 5342189076 | 2.318356000 | 2.386359667 | 2.304301 | 0.990555 |
| reference | 2 | 18632581656 | 5336457020 | 1.894449000 | 1.894459375 | 2.816891 | 1.000000 |
| fused | warmup | 17244241998 | 5201170325 | 1.349021000 | 1.349217834 | 3.855515 | 1.000000 |
| fused | 1 | 17074816515 | 5132377655 | 1.341856000 | 1.341869250 | 3.824835 | 1.000000 |
| fused | 2 | 16858968590 | 5071292336 | 1.320963000 | 1.320962166 | 3.839087 | 1.000000 |

The reference warmup records 943.891080291s wall and 3.583852s CPU. It is retained in the calls table and is excluded from the two-call comparison because the schedule designated it a warmup before execution—not because this outcome was unfavorable. No claim about sleep, power state, scheduling or clock failure follows from the gap alone. The later reference measured calls also vary materially:2.318356s and1.894449s CPU, versus fused 1.341856s and1.320963s. The paired measuredCPU ratios are0.578796 and0.697281, so the apparent large clock win is not confined to the excluded warmup.

Reference measured CPU max/min is1.223763 while cycles max/min is only1.001074; fused values are1.015816 and1.012045. Reference counted C/CPU ns changes2.304301→2.816891; fused is 3.824835→3.839087. Coherently, reference is 2.534807 and fused3.831905, a rate ratio1.511715. The exact identity C-ratio/rate-ratio=CPU-ratio gives0.955521/1.511715≈0.632077. These clocks/counters have different boundaries; this is descriptive counted rate, not a direct frequency measurement or a causal correction.

Unlike01’s all-P-reported anomaly,02’s reference first measured call reports P-time share 0.990555, P-cycle share 0.989818 and P-instruction share 0.998189; the second reference call and all fused calls report P totals equal totals. That small reported class imbalance and the changing rate are retained. Neither identifies a particular core, thermal/power state or counter calibration. Reference first measured CPU/wall is 0.971503; the second is 0.999995. The phenomenon is therefore not solely a wall-only wait in the measured pair.

The [complete48-process timeline](case_rate_timeline.csv) shows largest G1 hierarchy/shuffled pairs around 3.75–3.77 counted C/CPU ns; G1 random launches22/23 are both around 1.81. Hierarchy G2 reference launch24 is 2.534807 coherently, then fused25 is 3.831905; following shuffled G2 launches26/27 are3.783753/3.775914. The [144-call table](call_rate_diagnostics.csv) preserves warmups, rates and P/kernel shares. No observations are removed from either campaign.

Normalized growth still increases materially over16K→1M; no interval was selected after seeing the clocks. All six family/seed endpoint ranges are retained below, and the36 adjacent intervals remain in the exact CSV.

| Span | Policy | I/N growth | C/I growth | C/N growth | Wall/N growth | CPU/N growth |
|---|---|---|---|---|---|---|
| 1K→1M | reference | 1.005418–1.098334 | 1.478456–1.632801 | 1.506620–1.714013 | 1.594782–3.376824 | 1.594668–3.373163 |
| 1K→1M | fused | 1.009798–1.111081 | 1.521887–1.682533 | 1.554762–1.793300 | 1.605512–3.356379 | 1.604277–3.348634 |
| 16K→1M | reference | 0.986375–1.020688 | 1.412455–1.570017 | 1.423634–1.585915 | 1.444464–2.913297 | 1.444411–2.913032 |
| 16K→1M | fused | 1.004957–1.021183 | 1.430341–1.582022 | 1.440538–1.597094 | 1.426340–3.003400 | 1.426238–3.002791 |

Three sparse 16-logical-CPU host observations are 8.5386 before,7.6670 midpoint and7.6445 after for one-minute load; all say quietness unverified. Before is capture-bound; all three are separately bound here. The archived read-only power transcript reports AC Power/mode0 and unavailable thermal/performance status; it is not continuous frequency telemetry and does not establish the cause.

Interpretation: both complete campaigns support an instruction-volume reduction and fewer counted cycles on this fixed matrix, while both also show higher CPI—the instruction denominator falls more than cycles. Preserve the opposing hierarchy G2 clock anomalies and avoid quoting either as typical speed. Campaign 02’s24/24 clock direction is a descriptive outcome, not a quiet-host guarantee; campaign 01’s three losses remain part of the evidence. Do not pool campaigns, discard warmups from raw evidence, rate-correct clocks or infer cache/frequency causality. Any next broad performance claim needs a declared protocol that can detect this process/chronological variability; no new Google fit or adoption follows here.

Evidence: [AUDIT.json](AUDIT.json), [RATE_AUDIT.json](RATE_AUDIT.json), [all exact reconstructed CSVs](recomputed/), [activation](ACTIVATION.json), [raw auditor](audit.py), [rate source](rate_audit.py). REVIEW.json binds sources, results, host records and outcomes.
