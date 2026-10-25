# First-contraction degree-pass address replay: completed result

Padding the component map from 4-byte entries to 64-byte slots increased cycles, CPU time and wall time in **all 18 input pairs and all 72 measured round pairs**. Coherent padded/dense cycles per edge ranged from **1.265601 to 2.628449**, while instructions per edge stayed within **0.999916–1.001450**. This is direct evidence that the physical placement of the same map values changes the cost of this degree-pass kernel on these inputs.

The [completed analysis](../results/causal-scaling-2026-10-24/contraction-analysis01/analysis.json) retained all 18 children, 180 calls (36 warmups and 144 measured), 36 condition aggregates, 18 coherent pairs and 90 round pairs including warmups. The continuous guard accepted the observations. This acceptance does not establish host quietness. Ratios use four-call sums within each input/seed: cycles/edge = sum(C)/(4m), instructions/edge = sum(I)/(4m), and CPI = sum(C)/sum(I). Seeds are separate. G1/G2 mean seeds 19000013/19000043; 16K, 262K and 1M mean n=16,384, 262,144 and 1,048,576. Attachment families have m=32n and random m=16n.

One shared degree-pass function reads the same component values, takes the same crossing branches and updates the same logical degree cells in the same order. Both modes retain the same edge/map/degree allocation addresses and full 16n-int map backing. Only the endpoint encoding and physical locations of map values differ. The [protocol](PROTOCOL.md) and source oracle bind the exact first/root contraction and ordered quotient; they do not cover every recursive contraction. All setup, allocation, encoding, zeroing and full-vector checks are outside the measured kernel. The observed state is post-encode/zero, not a cold-cache state.

Every row below is padded/dense; values above one are losses for padding. No row or unfavorable call was removed.

| Family | n | Seed | I/edge | C/edge | CPI | CPU/edge | Wall/edge |
|---|---:|---|---:|---:|---:|---:|---:|
| Hierarchy | 16K | G1 | 1.000145 | 1.588639 | 1.588409 | 1.607555 | 1.607619 |
| Hierarchy | 16K | G2 | 1.000256 | 1.564053 | 1.563654 | 1.572645 | 1.574890 |
| Hierarchy | 262K | G1 | 0.999983 | 1.297152 | 1.297174 | 1.314146 | 1.313868 |
| Hierarchy | 262K | G2 | 1.000149 | 1.356017 | 1.355815 | 1.359805 | 1.360101 |
| Hierarchy | 1M | G1 | 1.000109 | 1.822865 | 1.822666 | 1.822263 | 1.822224 |
| Hierarchy | 1M | G2 | 1.001450 | 1.884001 | 1.881273 | 1.881636 | 1.881329 |
| Shuffled | 16K | G1 | 0.999999 | 1.585417 | 1.585419 | 1.585561 | 1.585222 |
| Shuffled | 16K | G2 | 0.999973 | 1.623325 | 1.623369 | 1.656709 | 1.658647 |
| Shuffled | 262K | G1 | 0.999916 | 1.302630 | 1.302740 | 1.320119 | 1.320082 |
| Shuffled | 262K | G2 | 1.000076 | 1.322016 | 1.321916 | 1.314889 | 1.314864 |
| Shuffled | 1M | G1 | 1.000366 | 1.935804 | 1.935096 | 1.937413 | 1.938106 |
| Shuffled | 1M | G2 | 1.000175 | 1.983092 | 1.982745 | 1.977412 | 1.977660 |
| Random | 16K | G1 | 0.999998 | 1.523641 | 1.523644 | 1.555650 | 1.554776 |
| Random | 16K | G2 | 0.999995 | 1.667667 | 1.667676 | 1.652489 | 1.653401 |
| Random | 262K | G1 | 1.000032 | 1.265601 | 1.265561 | 1.282671 | 1.282441 |
| Random | 262K | G2 | 0.999955 | 1.339912 | 1.339973 | 1.346977 | 1.346687 |
| Random | 1M | G1 | 1.000224 | 2.466466 | 2.465912 | 2.491600 | 2.491222 |
| Random | 1M | G2 | 1.000449 | 2.628449 | 2.627271 | 2.611610 | 2.612322 |

At 16K, the cycle penalty is 1.523641–1.667667; at 262K it is 1.265601–1.356017; at 1M it is 1.822865–2.628449. Thus the relative penalty is not monotone across these three sizes. All 18 recorded warmup pairs also have higher padded cycles, CPU and wall costs. Across individual measured rounds, cycle ratios span 1.191219–2.843411 and CPU ratios 1.192433–2.804508. The coherent I/edge range permits small measured counter differences: 7 pairs decrease and 11 increase, with the largest increase 0.145017%. The fixed source loop does not imply exactly equal task-level retired counts.

At 1M, the absolute coherent costs are:

| Family/seed | Dense C/edge | Padded C/edge | Dense CPU ns/edge | Padded CPU ns/edge |
|---|---:|---:|---:|---:|
| Hierarchy G1 | 9.529214 | 17.370468 | 2.685010 | 4.892796 |
| Hierarchy G2 | 9.524531 | 17.944230 | 2.690636 | 5.062796 |
| Shuffled G1 | 9.617403 | 18.617411 | 2.709180 | 5.248800 |
| Shuffled G2 | 9.545683 | 18.929968 | 2.697811 | 5.334683 |
| Random G1 | 9.916178 | 24.457915 | 2.796695 | 6.968245 |
| Random G2 | 9.927387 | 26.093633 | 2.794042 | 7.296950 |

Dense placement itself becomes more expensive per edge from 16K to 1M. These endpoint ratios retain the dense condition only; each denominator is that seed/family’s 16K case:

| Family/seed | I/edge growth | C/edge growth | CPI growth | CPU/edge growth | Wall/edge growth |
|---|---:|---:|---:|---:|---:|
| Hierarchy G1 | 0.998807 | 2.989210 | 2.992781 | 2.954289 | 2.959167 |
| Hierarchy G2 | 0.998847 | 2.874812 | 2.878131 | 3.003019 | 3.009007 |
| Shuffled G1 | 0.998808 | 3.030989 | 3.034606 | 3.038269 | 3.041507 |
| Shuffled G2 | 0.998423 | 2.967336 | 2.972023 | 2.965261 | 2.956872 |
| Random G1 | 0.997673 | 2.450592 | 2.456309 | 2.491544 | 2.495744 |
| Random G2 | 0.997605 | 2.660536 | 2.666923 | 2.651372 | 2.652880 |

Dense endpoint cycles/edge rise 2.450592–3.030989× and CPU ns/edge 2.491544–3.038269×, with I/edge ratios 0.997605–0.998847. That connects the placement experiment to a real contraction pass whose finite-range cost per logical visit grows. The size comparison also changes graph and stream length, so it does not isolate a single cause or establish a new complexity class.

All 180 calls have P-instruction, P-cycle and P-time shares exactly 1. Coherent counted cycles/CPU-ns range 3.464585–3.697748 (individual measured calls: 3.352587–3.797314). Coherent system-time shares range 0.052755%–0.798926%; individual measured calls reach 1.740706%, and a retained warmup reaches 4.407556%. These counters use the wider V6 task/all-level envelope; the clock boundaries differ. The P-share result rules out a measured P/E mixture change in this record, but does not prove the same physical P core, physical clock rate or absence of contention.

The native geometry is 128-byte lines and 16-KiB pages. Padded slots are 64 bytes, so two map values share a line. At 1M the dense map spans 4MiB and the padded map approximately 64MiB, with identical 64MiB backing allocation in both modes. The intervention jointly changes accessed line/page footprint, cache indexing and potential prefetch interactions. It establishes address-placement sensitivity; it does not separately identify cache capacity, TLB misses, latency versus bandwidth, or a full-solver speedup. Four repeated calls per condition are not independent process replicates. No fit, confidence interval, pooling or outlier exclusion is reported.

Exact pair values, per-pair four-round minima/maxima, warmup ratios, all coherent condition costs, adjacent/end-point dense growth, geometry and source/output hashes are retained in [ANALYSIS_RESULT.json](ANALYSIS_RESULT.json). The [calls](../results/causal-scaling-2026-10-24/contraction-analysis01/calls.csv), [condition aggregates](../results/causal-scaling-2026-10-24/contraction-analysis01/aggregates.csv), [coherent pairs](../results/causal-scaling-2026-10-24/contraction-analysis01/pairs.csv) and [round pairs](../results/causal-scaling-2026-10-24/contraction-analysis01/round_pairs.csv) remain unchanged. This summary rechecked all 95 declared input hashes, five output hashes and exact paired/endpoint arithmetic; the independent raw-to-CSV audit is separate.

Analysis SHA-256: `3f88078e3200eeafadf2bba9a1d5461b4480bc9c27e7605766884987dc46de55`. Summary JSON SHA-256: `b94ae3754c2ae5f437f1c392ca7e20c60d88c52c3f242f22a2d81cd2a34e1942`.
