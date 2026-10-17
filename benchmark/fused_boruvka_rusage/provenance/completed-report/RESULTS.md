# Fused Boruvka rounds: complete paired diagnostic

**Host quietness was not established; this is not a certified speedup.** One-minute load observations were 8.38 at 2026-10-17T14:44:33.199630+00:00 (16 logical CPUs), 6.18 at 2026-10-17T14:48:22.520263+00:00 (16 logical CPUs), 7.53 at 2026-10-17T14:52:41.964504+00:00 (16 logical CPUs). Sparse snapshots do not locate interference within individual children or measure external load alone. All rows remain.

Fusion had lower I/N in 24/24 cases, C/I in 0/24, C/N in 24/24, CPU/N in 21/24 and wall/N in 21/24. At 1M vertices the respective counts were 6/6, 0/6, 6/6, 5/6, 5/6. These are descriptive counts, not significance or adoption tests.

The separately predeclared capture02 is **rejected for timing quality because of confirmed thermal sleep**. Its entire dataset, opposite-direction clock anomaly and original validator PASS remain separately visible below; it supplies no certified runtime or adoption claim.

The reference is freshly compiled selected031 composed/prefix KKT; the candidate fuses its two retained-parallel contractions. Only the KKT object differs; seven production objects and counter main 836cc9c0 are exact shared inputs. Assertions stay enabled. This is not the old default KKT or a co-location comparison.

## Same decisions, different storage and scans

The original path scans m input edges, materializes its x1-edge first quotient, then processes that quotient. Fusion retains the first component map, obtains second-round minima from original edges through that map, composes the final map and emits only the final quotient. It preserves both ordered selected-ID sequences and the stable final graph.

When both rounds remain nonterminal, counted edge visits change from **3m + 3x1 to 4m**. Fusion therefore saves visits only when **x1 > m/3**; lower crossing volume can increase visits. It also avoids x1 populated 16-byte Edge records (**16×x1 bytes of populated payload**), which is not a measured RSS, cache-traffic or time saving. The other terminal branches have separate exact formulas in the helper proof.

The omitted allocation/population competes with added dependent component-map loads, remap scans, assertions and frame/spill/code-size costs. Actual machine-code notes retain these costs; counters alone cannot identify a cache level or causal bottleneck. [Manual codegen review](../../benchmark/results/fused-boruvka-rusage-2026-10-17/native-gates01/manual-review.json). Four work fields intentionally differ: contraction edge/vertex visits, initialized slots and Edge materializations. Logical virtual round volumes remain labeled logical.

## All 24 comparisons

Ratios are fused/reference; below one is lower. N=n+m. I/N and C/N use the same two-call sums; C/I uses their ratio, so the coherent factors multiply exactly. Independently aggregated medians do not share that identity. CPU/wall boundaries are narrower than the task user/kernel counter envelope.

| Input | n | I/N | C/I | C/N | CPU/N | wall/N |
| --- | --- | --- | --- | --- | --- | --- |
| Hierarchy G1 | 1,024 | 0.902219 | 1.043512 | 0.941476 | 0.939572 | 0.938764 |
| Hierarchy G1 | 16,384 | 0.912691 | 1.042552 | 0.951527 | 0.950959 | 0.950908 |
| Hierarchy G1 | 262,144 | 0.910265 | 1.058018 | 0.963077 | 0.963140 | 0.963138 |
| Hierarchy G1 | 1,048,576 | 0.910373 | 1.055736 | 0.961113 | 0.958948 | 0.958941 |
| Hierarchy G2 | 1,024 | 0.906328 | 1.021222 | 0.925562 | 0.991426 | 0.991209 |
| Hierarchy G2 | 16,384 | 0.895557 | 1.024376 | 0.917387 | 0.919757 | 0.919790 |
| Hierarchy G2 | 262,144 | 0.910165 | 1.049481 | 0.955200 | 0.959682 | 0.959683 |
| Hierarchy G2 | 1,048,576 | 0.910724 | 1.021933 | 0.930698 | 1.932418 | 1.932431 |
| Shuffled weights G1 | 1,024 | 0.891161 | 1.021217 | 0.910069 | 0.868512 | 0.867331 |
| Shuffled weights G1 | 16,384 | 0.908627 | 1.056169 | 0.959664 | 0.956424 | 0.956404 |
| Shuffled weights G1 | 262,144 | 0.908275 | 1.051890 | 0.955405 | 0.954979 | 0.954980 |
| Shuffled weights G1 | 1,048,576 | 0.908498 | 1.056423 | 0.959758 | 0.968757 | 0.968750 |
| Shuffled weights G2 | 1,024 | 0.898853 | 1.020094 | 0.916915 | 1.010866 | 1.010489 |
| Shuffled weights G2 | 16,384 | 0.889889 | 1.015884 | 0.904024 | 0.997041 | 0.997047 |
| Shuffled weights G2 | 262,144 | 0.908596 | 1.049576 | 0.953641 | 0.988116 | 0.988119 |
| Shuffled weights G2 | 1,048,576 | 0.908355 | 1.047196 | 0.951225 | 0.954137 | 0.954135 |
| Random G1 | 1,024 | 0.903970 | 1.033648 | 0.934387 | 0.935913 | 0.937570 |
| Random G1 | 16,384 | 0.906489 | 1.044154 | 0.946514 | 0.936269 | 0.936267 |
| Random G1 | 262,144 | 0.905510 | 1.058936 | 0.958876 | 0.957201 | 0.957203 |
| Random G1 | 1,048,576 | 0.905720 | 1.060018 | 0.960079 | 0.953132 | 0.953113 |
| Random G2 | 1,024 | 0.896763 | 1.027908 | 0.921790 | 0.920467 | 0.921918 |
| Random G2 | 16,384 | 0.905469 | 1.052938 | 0.953403 | 1.096179 | 1.096529 |
| Random G2 | 262,144 | 0.904550 | 1.059280 | 0.958172 | 0.806941 | 0.806940 |
| Random G2 | 1,048,576 | 0.906375 | 1.056483 | 0.957570 | 0.979427 | 0.979434 |

![All 24 paired counter comparisons](../../benchmark/results/fused-boruvka-rusage-2026-10-17/figures01/paired-counter-cost.png)

The figure shows I/CPI/C only; both clocks and their disagreements are retained above. Root rendered and visually reviewed all 72 plotted values on shared axes. [Render/QA](../../benchmark/results/fused-boruvka-rusage-2026-10-17/figures01/VISUAL_REVIEW.json).

Three families × four sizes × two actual graph seeds, sampler 3001, 12 AB/12 BA pairs, 48 children and 144 calls are retained. Each child has one declared warmup and two measured calls; 48 warmups remain in the raw tables. G1=19000013 uses ascending sizes; G2=19000043 descending, so seed and size order remain confounded. Calls within a process are not independent sessions. [Capture](../../benchmark/results/fused-boruvka-rusage-2026-10-17/capture01/capture.json); [all calls](../../benchmark/results/fused-boruvka-rusage-2026-10-17/analysis01/calls.csv).

## Largest absolute observations

Reference → fused; times are two-call means in seconds.

| Input | I/N | C/I | C/N | CPU seconds | Wall seconds |
| --- | --- | --- | --- | --- | --- |
| Hierarchy G1 | 538.509 → 490.244 | 0.282 → 0.298 | 151.950 → 146.041 | 1.396882 → 1.339537 | 1.396890 → 1.339536 |
| Hierarchy G2 | 538.492 → 490.418 | 0.281 → 0.287 | 151.442 → 140.947 | 1.394769 → 2.695277 | 1.394768 → 2.695294 |
| Shuffled weights G1 | 513.793 → 466.780 | 0.266 → 0.281 | 136.529 → 131.035 | 1.251469 → 1.212368 | 1.251481 → 1.212372 |
| Shuffled weights G2 | 513.636 → 466.564 | 0.259 → 0.272 | 133.244 → 126.745 | 2.545125 → 2.428397 | 2.545134 → 2.428400 |
| Random G1 | 502.430 → 455.061 | 0.296 → 0.313 | 148.533 → 142.604 | 0.706372 → 0.673265 | 0.706384 → 0.673264 |
| Random G2 | 502.739 → 455.670 | 0.281 → 0.297 | 141.494 → 135.490 | 1.392254 → 1.363610 | 1.392258 → 1.363624 |

## Both growth intervals

High/low per-N growth, reference → fused. A disturbed low-size denominator can make a curve flatter. These are four-size diagnostics, not Google Benchmark fits.

1,024 →1,048,576 vertices:

| Input | I/N | C/I | C/N | CPU/N | wall/N |
| --- | --- | --- | --- | --- | --- |
| Hierarchy G1 | 1.025 → 1.034 | 0.946 → 0.957 | 0.970 → 0.990 | 0.641 → 0.655 | 0.642 → 0.656 |
| Hierarchy G2 | 1.005 → 1.010 | 1.600 → 1.601 | 1.608 → 1.617 | 0.779 → 1.518 | 0.779 → 1.518 |
| Shuffled weights G1 | 1.090 → 1.111 | 1.564 → 1.618 | 1.705 → 1.798 | 1.692 → 1.887 | 1.692 → 1.890 |
| Shuffled weights G2 | 1.043 → 1.054 | 1.494 → 1.533 | 1.558 → 1.616 | 1.500 → 1.416 | 1.500 → 1.417 |
| Random G1 | 1.018 → 1.020 | 1.558 → 1.597 | 1.586 → 1.630 | 1.668 → 1.699 | 1.671 → 1.699 |
| Random G2 | 1.100 → 1.112 | 1.498 → 1.540 | 1.648 → 1.712 | 1.442 → 1.534 | 1.444 → 1.534 |

16,384 →1,048,576 vertices:

| Input | I/N | C/I | C/N | CPU/N | wall/N |
| --- | --- | --- | --- | --- | --- |
| Hierarchy G1 | 1.009 → 1.007 | 1.542 → 1.562 | 1.557 → 1.572 | 1.563 → 1.576 | 1.563 → 1.576 |
| Hierarchy G2 | 0.991 → 1.008 | 1.519 → 1.516 | 1.506 → 1.528 | 0.728 → 1.529 | 0.728 → 1.529 |
| Shuffled weights G1 | 1.012 → 1.012 | 1.502 → 1.503 | 1.520 → 1.520 | 1.516 → 1.536 | 1.516 → 1.536 |
| Shuffled weights G2 | 0.986 → 1.007 | 1.431 → 1.475 | 1.411 → 1.485 | 1.392 → 1.333 | 1.392 → 1.333 |
| Random G1 | 1.008 → 1.007 | 1.482 → 1.504 | 1.493 → 1.515 | 1.479 → 1.506 | 1.479 → 1.506 |
| Random G2 | 1.021 → 1.022 | 1.420 → 1.425 | 1.449 → 1.456 | 1.452 → 1.297 | 1.452 → 1.297 |

## Execution-context limits

Cycles and at least one clock disagree in direction in 3 cases: Hierarchy G2/1,048,576, Shuffled weights G2/1,024, Random G2/16,384. This is retained evidence, not automatically noise.

Capture01 also shows a chronological counted-cycle/CPU-time discontinuity. In this schedule the 1M Hierarchy G2 reference is launch 24 and fused is launch 25 (zero-based); G2 starts at the largest size and then descends. The following table retains the preceding G1 largest inputs and both policies for all G2 largest inputs. C/CPU_ns is a descriptive ratio of counted cycles to the original CPU clock, not a measured GHz or proof of a frequency cause.

| Launch | Input | Policy | C/CPU_ns | CPU seconds | P cycle share | P time share |
| --- | --- | --- | --- | --- | --- | --- |
| 18 | Hierarchy G1 | fused | 3.772553 | 1.339537 | 1.000000 | 1.000000 |
| 19 | Hierarchy G1 | reference | 3.764054 | 1.396882 | 1.000000 | 1.000000 |
| 20 | Shuffled weights G1 | reference | 3.775022 | 1.251469 | 1.000000 | 1.000000 |
| 21 | Shuffled weights G1 | fused | 3.739955 | 1.212368 | 1.000000 | 1.000000 |
| 22 | Random G1 | fused | 3.775666 | 0.673265 | 1.000000 | 1.000000 |
| 23 | Random G1 | reference | 3.748345 | 0.706372 | 1.000000 | 1.000000 |
| 24 | Hierarchy G2 | reference | 3.757147 | 1.394769 | 1.000000 | 1.000000 |
| 25 | Hierarchy G2 | fused | 1.809532 | 2.695277 | 1.000000 | 1.000000 |
| 26 | Shuffled weights G2 | fused | 1.806033 | 2.428397 | 1.000000 | 1.000000 |
| 27 | Shuffled weights G2 | reference | 1.811561 | 2.545125 | 1.000000 | 1.000000 |
| 28 | Random G2 | reference | 1.811620 | 1.392254 | 1.000000 | 1.000000 |
| 29 | Random G2 | fused | 1.771193 | 1.363610 | 1.000000 | 1.000000 |

All six Hierarchy G2 largest calls, including warmups, are shown below. Their P instruction, cycle and time subsets equal the overall totals; an E-core mixture does not explain this particular contrast. The sustained fused-repeat change and subsequent low counted rates in both policies must not be dismissed as one rogue call or attributed to fusion alone. Raw task-time minus original CPU-time differences retain the wider observation boundary.

| Launch | Policy | Repetition | Warmup | CPU seconds | Wall seconds | C/CPU_ns | Kernel share | Task time − CPU (µs) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 24 | reference | 0 | True | 1.472098 | 1.472089 | 3.766290 | 0.043498 | 15.500 |
| 24 | reference | 1 | False | 1.390741 | 1.390740 | 3.773093 | 0.000541 | 8.208 |
| 24 | reference | 2 | False | 1.398798 | 1.398797 | 3.741292 | 0.000252 | 7.375 |
| 25 | fused | 0 | True | 2.779522 | 2.779520 | 1.810867 | 0.023193 | 15.583 |
| 25 | fused | 1 | False | 2.712409 | 2.712446 | 1.809003 | 0.015749 | 10.833 |
| 25 | fused | 2 | False | 2.678145 | 2.678142 | 1.810067 | 0.000514 | 10.167 |

Because G2 is largest-first, this chronology can alter endpoint growth differently for reference and fused: the reference largest-size observation precedes the discontinuity, while its smaller inputs follow it. Both full and later endpoint intervals above are retained without a causal correction. One full identical 24-case replicate was predeclared to investigate reproducibility; capture01 stays intact and is never pooled with or replaced by that separate campaign. No selected-case retry or new Google fit is used here.

For Hierarchy G2, the 16K→1M reference growth is 1.505965 in C/N but 0.727740 in CPU/N (0.727761 in wall/N). The fused growth is 1.527817 in C/N and 1.528989 in CPU/N. The reference timing therefore shows misleading apparent flattening: arithmetically, CPU/N growth equals C/N growth divided by the counted-C/CPU_ns growth, here 2.069371. This identity explains the observed normalization difference without identifying a physical frequency or scheduling cause; no actual Google N-fit was run.

Largest-input coherent P/kernel shares, reference → fused (undefined stays undefined):

| Input | P instruction share | P cycle share | P time share | Kernel tick share |
| --- | --- | --- | --- | --- |
| Hierarchy G1 | 1.000000 → 1.000000 | 1.000000 → 1.000000 | 1.000000 → 1.000000 | 0.000678 → 0.008830 |
| Hierarchy G2 | 1.000000 → 1.000000 | 1.000000 → 1.000000 | 1.000000 → 1.000000 | 0.000396 → 0.008180 |
| Shuffled weights G1 | 1.000000 → 1.000000 | 1.000000 → 1.000000 | 1.000000 → 1.000000 | 0.000526 → 0.010448 |
| Shuffled weights G2 | 1.000000 → 1.000000 | 1.000000 → 1.000000 | 1.000000 → 1.000000 | 0.000517 → 0.008645 |
| Random G1 | 1.000000 → 1.000000 | 1.000000 → 1.000000 | 1.000000 → 1.000000 | 0.000583 → 0.000606 |
| Random G2 | 1.000000 → 1.000000 | 1.000000 → 1.000000 | 1.000000 → 1.000000 | 0.000611 → 0.000818 |

Largest two-call instructions max/min−1 spread: 4.11% (reference, Shuffled weights G2/16,384).

Largest two-call cycles max/min−1 spread: 9.24% (fused, Random G1/1,024).

Largest two-call cpu_ns max/min−1 spread: 9.23% (reference, Hierarchy G2/16,384).

Largest two-call wall_ns max/min−1 spread: 9.23% (reference, Hierarchy G2/16,384).

All raw repeat values, warmups, both clocks and P/kernel subsets remain in [calls](../../benchmark/results/fused-boruvka-rusage-2026-10-17/analysis01/calls.csv) and [cases](../../benchmark/results/fused-boruvka-rusage-2026-10-17/analysis01/cases.csv). [Adjacent](../../benchmark/results/fused-boruvka-rusage-2026-10-17/analysis01/adjacent.csv) and [endpoint](../../benchmark/results/fused-boruvka-rusage-2026-10-17/analysis01/endpoints.csv) tables retain all growth comparisons. No overhead subtraction, CI, core-frequency inference, cache attribution, complexity fit or general speed certification is applied.


## Predeclared full replicate: capture02

This is a separate unchanged 24-case / 48-child / 144-call campaign using the same passed binaries and declaration. It was predeclared after the first rate discontinuity, not selected from winning cases. Capture01 remains intact; there is no pooled estimator or corrected-clock result. Sparse one-minute load was 8.54 at 2026-10-17T14:56:45.370755+00:00 (16 logical CPUs), 7.67 at 2026-10-17T14:58:51.312585+00:00 (16 logical CPUs), 7.64 at 2026-10-17T15:19:57.760131+00:00 (16 logical CPUs). Host quietness remains unverified.

**Capture02 timing quality is rejected: confirmed thermal-sleep contamination.** The Python campaign clock records 404.569 seconds while first-to-last solver UTC spans 1344.022 seconds. Child 24 records 51.442 seconds in its receipt versus 948.251 seconds across its raw solver UTC intervals. The capture passed the original validator, whose timeout clock measured awake uptime; that status does not establish a 300-second suspend-inclusive bound. A separate timing-quality rejection applies without changing any original record. Receipts are not rewritten. The long warmup wall observation is retained and is not claimed as equivalent CPU work. No suspension interval is subtracted or used to correct either clock.

Root’s bounded pmset log records Sleep at 2026-10-17 08:01:06 -0700, reason Dark Wake Thermal Emergency, followed by DarkWake at 08:16:48 after 942 seconds. This establishes thermal-sleep contamination beyond the counter-rate inference. [Bounded log and command provenance](../../benchmark/results/fused-boruvka-rusage-2026-10-17/sleep-evidence01/PROVENANCE.json); [clock arithmetic](../../benchmark/results/fused-boruvka-rusage-2026-10-17/clock-domain-audit01/NOTE.md); [primary-source clock semantics](../../benchmark/results/fused-boruvka-rusage-2026-10-17/darwin-clock-source-audit01/NOTE.md). The separate [timing-quality sidecar](../../benchmark/results/fused-boruvka-rusage-2026-10-17/TIMING_QUALITY.json) preserves the original validation outcomes.

Capture02 lower-value counts for I/N, C/I, C/N, CPU/N and wall/N are respectively 24/24, 0/24, 24/24, 24/24, 24/24. Below-one paired ratios do not remove the observed rate confounding.

| Input | n | I/N | C/I | C/N | CPU/N | wall/N |
| --- | --- | --- | --- | --- | --- | --- |
| Hierarchy G1 | 1,024 | 0.902494 | 1.037102 | 0.935977 | 0.951276 | 0.950619 |
| Hierarchy G1 | 16,384 | 0.911340 | 1.045889 | 0.953161 | 0.953442 | 0.953420 |
| Hierarchy G1 | 262,144 | 0.911232 | 1.048575 | 0.955496 | 0.945454 | 0.945488 |
| Hierarchy G1 | 1,048,576 | 0.910632 | 1.054313 | 0.960091 | 0.957008 | 0.957015 |
| Hierarchy G2 | 1,024 | 0.906372 | 1.018628 | 0.923256 | 0.921931 | 0.923182 |
| Hierarchy G2 | 16,384 | 0.910861 | 1.041687 | 0.948832 | 0.950905 | 0.950831 |
| Hierarchy G2 | 262,144 | 0.910430 | 1.058448 | 0.963643 | 0.961289 | 0.961287 |
| Hierarchy G2 | 1,048,576 | 0.910321 | 1.049653 | 0.955521 | 0.632077 | 0.622038 |
| Shuffled weights G1 | 1,024 | 0.891102 | 1.010841 | 0.900762 | 0.867637 | 0.866602 |
| Shuffled weights G1 | 16,384 | 0.889283 | 1.007434 | 0.895893 | 0.895901 | 0.895916 |
| Shuffled weights G1 | 262,144 | 0.908261 | 1.046279 | 0.950295 | 0.950147 | 0.950147 |
| Shuffled weights G1 | 1,048,576 | 0.908593 | 1.041001 | 0.945846 | 0.944750 | 0.944750 |
| Shuffled weights G2 | 1,024 | 0.899422 | 1.025324 | 0.922199 | 0.922273 | 0.921828 |
| Shuffled weights G2 | 16,384 | 0.891672 | 1.018622 | 0.908277 | 0.960650 | 0.960622 |
| Shuffled weights G2 | 262,144 | 0.908496 | 1.047313 | 0.951480 | 0.953314 | 0.953320 |
| Shuffled weights G2 | 1,048,576 | 0.908470 | 1.046300 | 0.950532 | 0.948563 | 0.948570 |
| Random G1 | 1,024 | 0.903547 | 1.026295 | 0.927306 | 0.962779 | 0.961600 |
| Random G1 | 16,384 | 0.906516 | 1.043233 | 0.945707 | 0.927208 | 0.927104 |
| Random G1 | 262,144 | 0.905806 | 1.066829 | 0.966340 | 0.981162 | 0.981156 |
| Random G1 | 1,048,576 | 0.905810 | 1.056443 | 0.956937 | 0.955778 | 0.955778 |
| Random G2 | 1,024 | 0.897224 | 1.029601 | 0.923782 | 0.923954 | 0.923683 |
| Random G2 | 16,384 | 0.905346 | 1.046488 | 0.947434 | 0.948253 | 0.948230 |
| Random G2 | 262,144 | 0.905705 | 1.056299 | 0.956696 | 0.956394 | 0.956390 |
| Random G2 | 1,048,576 | 0.905785 | 1.067047 | 0.966515 | 0.966802 | 0.966800 |

![Capture02 all paired counters](../../benchmark/results/fused-boruvka-rusage-2026-10-17/figures02/paired-counter-cost.png)

The second figure is separately rendered and root-QA bound; it contains only I/CPI/C. Clock reversals remain in the table.

Largest absolute values, reference → fused; CPU/wall are seconds per measured call:

| Input | I/N | C/I | C/N | CPU seconds | Wall seconds |
| --- | --- | --- | --- | --- | --- |
| Hierarchy G1 | 538.419 → 490.301 | 0.283 → 0.299 | 152.483 → 146.398 | 1.407595 → 1.347079 | 1.407593 → 1.347088 |
| Hierarchy G2 | 538.634 → 490.330 | 0.286 → 0.301 | 154.302 → 147.439 | 2.106403 → 1.331409 | 2.140410 → 1.331416 |
| Shuffled weights G1 | 513.785 → 466.821 | 0.268 → 0.278 | 137.451 → 130.007 | 1.261492 → 1.191795 | 1.261494 → 1.191797 |
| Shuffled weights G2 | 513.612 → 466.601 | 0.269 → 0.281 | 137.915 → 131.093 | 1.263871 → 1.198862 | 1.263877 → 1.198875 |
| Random G1 | 502.508 → 455.176 | 0.281 → 0.297 | 141.456 → 135.364 | 1.392010 → 1.330453 | 1.392008 → 1.330450 |
| Random G2 | 502.637 → 455.281 | 0.293 → 0.313 | 147.476 → 142.537 | 0.696388 → 0.673269 | 0.696388 → 0.673268 |

Capture02 growth 1,024 → 1,048,576, reference → fused:

| Input | I/N | C/I | C/N | CPU/N | wall/N |
| --- | --- | --- | --- | --- | --- |
| Hierarchy G1 | 1.025 → 1.034 | 1.605 → 1.632 | 1.645 → 1.687 | 1.595 → 1.604 | 1.595 → 1.606 |
| Hierarchy G2 | 1.005 → 1.010 | 1.633 → 1.683 | 1.642 → 1.699 | 2.452 → 1.681 | 2.493 → 1.680 |
| Shuffled weights G1 | 1.090 → 1.111 | 1.560 → 1.606 | 1.700 → 1.785 | 1.707 → 1.859 | 1.708 → 1.862 |
| Shuffled weights G2 | 1.043 → 1.053 | 1.541 → 1.572 | 1.606 → 1.656 | 1.612 → 1.658 | 1.612 → 1.659 |
| Random G1 | 1.019 → 1.022 | 1.478 → 1.522 | 1.507 → 1.555 | 3.373 → 3.349 | 3.377 → 3.356 |
| Random G2 | 1.098 → 1.109 | 1.561 → 1.617 | 1.714 → 1.793 | 1.724 → 1.804 | 1.724 → 1.805 |

Capture02 growth 16,384 → 1,048,576, reference → fused:

| Input | I/N | C/I | C/N | CPU/N | wall/N |
| --- | --- | --- | --- | --- | --- |
| Hierarchy G1 | 1.008 → 1.007 | 1.547 → 1.560 | 1.560 → 1.571 | 1.573 → 1.579 | 1.573 → 1.579 |
| Hierarchy G2 | 1.010 → 1.010 | 1.570 → 1.582 | 1.586 → 1.597 | 2.364 → 1.571 | 2.402 → 1.572 |
| Shuffled weights G1 | 0.992 → 1.014 | 1.463 → 1.512 | 1.452 → 1.533 | 1.456 → 1.535 | 1.456 → 1.535 |
| Shuffled weights G2 | 0.986 → 1.005 | 1.463 → 1.502 | 1.443 → 1.510 | 1.444 → 1.426 | 1.444 → 1.426 |
| Random G1 | 1.008 → 1.007 | 1.412 → 1.430 | 1.424 → 1.441 | 2.913 → 3.003 | 2.913 → 3.003 |
| Random G2 | 1.021 → 1.021 | 1.479 → 1.508 | 1.509 → 1.540 | 1.512 → 1.541 | 1.512 → 1.541 |

Hierarchy G2/1M again has a material clock/counter mismatch, now in the opposite paired direction. All six raw calls below retain the extremely long reference warmup wall time; it is not a measured sample and is not deleted from the record. Measured reference calls also differ in counted rate from fused calls. This is not evidence that the candidate acquired a true wall-time speedup equal to that paired ratio.

| Launch | Policy | Repetition | Warmup | CPU seconds | Wall seconds | C/CPU_ns | P cycle share | P time share |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 24 | reference | 0 | True | 3.583852 | 943.891080 | 1.524126 | 0.996576 | 0.997899 |
| 24 | reference | 1 | False | 2.318356 | 2.386360 | 2.304301 | 0.989818 | 0.990555 |
| 24 | reference | 2 | False | 1.894449 | 1.894459 | 2.816891 | 1.000000 | 1.000000 |
| 25 | fused | 0 | True | 1.349021 | 1.349218 | 3.855515 | 1.000000 | 1.000000 |
| 25 | fused | 1 | False | 1.341856 | 1.341869 | 3.824835 | 1.000000 | 1.000000 |
| 25 | fused | 2 | False | 1.320963 | 1.320962 | 3.839087 | 1.000000 | 1.000000 |

Across the two complete campaigns, compare the paired outcomes and each policy’s endpoint growth separately. The repeat retains lower instruction/cycle observations where present, but its changed clock regime does not certify runtime performance or remove chronological confounding. No further repeats were selected from these outcomes. [Capture02](../../benchmark/results/fused-boruvka-rusage-2026-10-17/capture02/capture.json); [audit02](../../benchmark/results/fused-boruvka-rusage-2026-10-17/independent-audit02/NOTE.md); [all calls02](../../benchmark/results/fused-boruvka-rusage-2026-10-17/analysis02/calls.csv); [cases02](../../benchmark/results/fused-boruvka-rusage-2026-10-17/analysis02/cases.csv); [adjacent02](../../benchmark/results/fused-boruvka-rusage-2026-10-17/analysis02/adjacent.csv); [endpoints02](../../benchmark/results/fused-boruvka-rusage-2026-10-17/analysis02/endpoints.csv).
## Validation and scope

The finite prerequisite gate completed 79 build/profile/guard, 8 actual-codegen and 14 correctness commands. The helper covers 13,017 graphs with independent BFS and all four exact delta branches. Full native/SAN output retains all 1,344 records and all 65 fields; within-policy output is exact, while 61 fields/IDs are exact across policies. The 1,368-case private/public observer preserves ordered selections, full RNG state and immutable input, with 18 phase entries equal. Contraction/minimum_scan scopes intentionally differ; no separate exclusive-phase timing comparison is made here. Full solver theory scope remains loop-free, distinct-weight, distinct-ID inputs. [Correctness](../../benchmark/results/fused-boruvka-rusage-2026-10-17/native-gates01/correctness/stage.json).

The strict analyzer replays complete native/receipt prerequisites. The independent stdlib raw audit checks all 27,000 export cells/five CSVs; this is arithmetic validation, not new native execution. [Audit](../../benchmark/results/fused-boruvka-rusage-2026-10-17/independent-audit01/NOTE.md); [analysis](../../benchmark/results/fused-boruvka-rusage-2026-10-17/analysis01/analysis.json). No new Google run or adoption follows from this paired diagnostic.

The earlier [stable-base report](../../benchmark/results/fused-boruvka-rusage-2026-10-17/historical-context/stable-base-RESULTS.txt) compared a stable pointer against co-located vector-reference metadata. It is a different baseline and capture; its ratios are not multiplied into this selected-prefix comparison. [Root-contraction omission](../../benchmark/results/fused-boruvka-rusage-2026-10-17/held-designs/root-contraction-omission/NOTE.md) remains explicitly held theory/design, not part of the fused implementation or a validated result here. Incomplete Google preparation is excluded; any later actual Google run needs separate completed evidence.

![Capture01 chronology and all wall ratios](../../benchmark/results/fused-boruvka-rusage-2026-10-17/rate-wall-figures01/chronology-wall.png)

The companion retains all 48 process totals and all 24 wall ratios. Marker shape distinguishes P subsets equal to total from other observations; it does not establish pinned execution or actual frequency.
