# Independent forward dependency-replay audit

**PASS for raw arithmetic and preserved evidence, not a whole-solver speed claim.** The released forward campaign contains all 18 children, 720 calls (144 warmups and 576 measured), 144 coherent arm aggregates, 180 aggregate comparisons and 900 round comparisons. An independent stdlib reader, without importing the analyzer or running native code, reproduced all **167,076 CSV cells byte-for-byte**, plus all 18 metadata rows. Both adjacent size intervals and the 16K→1M span are retained in the additional 144-row `size-growth.csv`. Reverse data was not read.

Each aggregate is derived from sums across four measured calls: I/m=sum(I)/sum(m), C/m=sum(C)/sum(m), C/I=sum(C)/sum(I). Exact rational factor identities hold for every raw call, aggregate and comparison. Mach task-time ticks use the recorded numerator/denominator; undefined shares remain empty, not zero. Every native full-array/quotient oracle record is retained and tied to the executed source. This Python audit does not reconstruct graph arrays that were not emitted.

The full continuous-clock sample ledger, serial owned-child intervals, original fixture/component/quotient fingerprints, stable allocation/function addresses and V6 snapshot/subset identities were independently checked. Original guard acceptance is not a quiet-host, pinned-core or fixed-rate guarantee. The retained actual-code review is [here](../check01/INDEPENDENT_CODEGEN_REVIEW.md).

| Candidate/reference | Placement | C/edge range | CPU/edge range | Wall/edge range | Lower C / CPU / wall |
| --- | --- | ---: | ---: | ---: | ---: |
| tile8/scalar | dense | 0.991026–1.195262 | 1.018551–1.201981 | 1.007867–1.199046 | 1 / 0 / 0 of 18 |
| map_only/scalar | dense | 0.330191–0.530186 | 0.325972–0.529442 | 0.323284–0.529170 | 18 / 18 / 18 of 18 |
| predecoded/scalar | dense | 0.518510–0.863204 | 0.525048–0.861860 | 0.525128–0.862595 | 18 / 18 / 18 of 18 |
| tile8/scalar | padded | 0.994748–1.232333 | 0.993123–1.235058 | 0.992273–1.234959 | 1 / 1 / 1 of 18 |
| map_only/scalar | padded | 0.460146–0.833364 | 0.451120–0.820385 | 0.450990–0.816393 | 18 / 18 / 18 of 18 |
| predecoded/scalar | padded | 0.211005–0.515973 | 0.211734–0.526917 | 0.211452–0.524185 | 18 / 18 / 18 of 18 |
| scalar padded/dense | both | 1.380495–2.745060 | 1.386819–2.744165 | 1.387017–2.747858 | 0 / 0 / 0 of 18 |
| tile8 padded/dense | both | 1.445438–3.148681 | 1.443177–3.142137 | 1.442321–3.145407 | 0 / 0 / 0 of 18 |
| map_only padded/dense | both | 1.410445–4.029035 | 1.404443–4.032134 | 1.404791–4.033671 | 0 / 0 / 0 of 18 |
| predecoded padded/dense | both | 0.916658–1.015262 | 0.882491–1.032859 | 0.884739–1.033137 | 10 / 10 / 10 of 18 |

Tile8 increases instructions/edge by roughly 19–20%. At 1M it loses cycles and both clocks in every family/seed and both placements. The retained listing explains concrete additional work: a 96-byte frame, two stack arrays, reloads, per-lane tail branches and a stack canary. It therefore tests this emitted staging implementation, not a zero-overhead increase in memory parallelism.

Padded/dense loses cycles and both clocks in all 18 inputs for scalar, tile8 and map-only. The predecoded duplicate-placement control is materially tighter: its largest-input C/edge ratio is 0.995647–1.005127. Across all sizes, its clock variation is retained in the table; these labels differ in setup history although the timed entry never reads the map.

Map-only and predecoded each run faster than scalar here, but their timings cannot be subtracted to estimate independent map and degree-update costs. Map-only emits eight partial accumulation chains after compiler unrolling, while predecoded removes map address dependencies and changes the timed endpoint values. Their instruction mix, overlap and setup residency differ.

| Kernel | Placement | 16K→1M I/edge growth | C/edge growth | CPU/edge growth |
| --- | --- | ---: | ---: | ---: |
| scalar | dense | 0.997059–0.998940 | 2.652952–3.021282 | 2.594012–3.121483 |
| scalar | padded | 0.998275–0.999439 | 3.779805–4.409257 | 3.674443–4.407126 |
| tile8 | dense | 0.998154–0.999111 | 2.533374–2.925628 | 2.541734–2.935185 |
| tile8 | padded | 0.998769–1.000116 | 3.705115–5.253065 | 3.724802–5.114113 |
| map_only | dense | 0.991845–0.996007 | 3.678961–3.769274 | 3.754870–3.908041 |
| map_only | padded | 0.992982–0.996665 | 2.433230–4.154733 | 2.533735–4.279730 |
| predecoded | dense | 0.997118–0.998634 | 1.866115–2.170701 | 1.894630–2.218027 |
| predecoded | padded | 0.996585–0.998621 | 1.851775–2.170661 | 1.823568–2.272657 |

Across all 720 calls, P-instruction share is 0.999534–1.000000, P-cycle share 0.999272–1.000000, and P-time share 0.998935–1.000000. System-time share ranges 0.000589–0.045331. Counted cycles/process-CPU-nanosecond ranges 3.134691–3.885119; this is a counter/clock ratio, not measured physical frequency. All individual rounds, warmups and direction disagreements remain available.

This experiment isolates the first/root contraction degree pass under declared setup. It does not measure the entire recursive population, prove a specific cache/TLB cause, estimate additive stall latency, or establish a whole-KKT improvement. The same natural m denominator is used for all arms. Setup includes extra component reads compared with the October 24 replay, so historical timings are not pooled.

Evidence: [AUDIT.json](AUDIT.json), [all coherent comparisons](recomputed-comparisons.csv), [all round comparisons](recomputed-round_comparisons.csv), [all calls](recomputed-calls.csv), [size growth](size-growth.csv).
