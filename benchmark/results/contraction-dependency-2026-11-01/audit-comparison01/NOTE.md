# Independent forward/reverse comparison

Both complete campaigns pass the separate independent raw audit: **167,076 CSV cells per campaign**, all 720 calls, 144 coherent arm aggregates, 180 contrasts and 900 round contrasts. All 18 input/component/quotient/checksum identities match; every child launch index is mirrored (forward index + reverse index = 17), and every shared source/binary/protocol binding agrees. Campaigns remain separate: no totals, samples, seeds or timings are pooled.

The strongest reproducible result is map-placement sensitivity. In each campaign, every mapped kernel (scalar, tile8, map-only) has higher padded cycles, CPU time and wall time on all 18 inputs and all 72 measured round pairs. The same-entry predecoded no-map control is close to parity at 1M, while retaining smaller-input variation. This supports sensitivity to the component-map address intervention; it does not identify a cache level, distinguish all cache/TLB/indexing effects, or make the four arms additive latency components.

| Contrast | Placement | Forward C/edge | Reverse C/edge | Forward CPU/edge | Reverse CPU/edge |
| --- | --- | ---: | ---: | ---: | ---: |
| tile8/scalar | dense | 0.991026–1.195262 | 0.999309–1.192334 | 1.018551–1.201981 | 0.997235–1.199686 |
| map_only/scalar | dense | 0.330191–0.530186 | 0.328849–0.530266 | 0.325972–0.529442 | 0.313264–0.528287 |
| predecoded/scalar | dense | 0.518510–0.863204 | 0.528634–0.855696 | 0.525048–0.861860 | 0.526407–0.853050 |
| tile8/scalar | padded | 0.994748–1.232333 | 1.038991–1.224596 | 0.993123–1.235058 | 1.059016–1.223547 |
| map_only/scalar | padded | 0.460146–0.833364 | 0.478940–0.799846 | 0.451120–0.820385 | 0.482127–0.800533 |
| predecoded/scalar | padded | 0.211005–0.515973 | 0.217092–0.550007 | 0.211734–0.526917 | 0.219015–0.547433 |
| scalar padded/dense | both | 1.380495–2.745060 | 1.427345–2.713486 | 1.386819–2.744165 | 1.427258–2.708707 |
| tile8 padded/dense | both | 1.445438–3.148681 | 1.444098–3.093698 | 1.443177–3.142137 | 1.437690–3.062901 |
| map_only padded/dense | both | 1.410445–4.029035 | 1.383466–3.811514 | 1.404443–4.032134 | 1.388115–3.781392 |
| predecoded padded/dense | both | 0.916658–1.015262 | 0.957383–1.065417 | 0.882491–1.032859 | 0.961783–1.047886 |

Tile8 increases instructions/edge in every aggregate and measured round in both campaigns. Every 1M input/placement loses C/edge and both clocks. The tile is an unsuccessful emitted intervention here: its 96-byte/canary frame, 64-byte scratch writes/reloads and expanded control flow remain part of the experiment. This does not prove that no other scheduling transformation could help. Map-only and predecoded each improve all 18 coherent cases per placement in both campaigns, but their lower instruction counts and changed dependency graphs prevent subtraction-based causal accounting. The one forward padded map-only measured-round loss remains in the raw table.

Largest-input predecoded padded/dense controls:

| Campaign | C/edge ratio | CPU/edge ratio | Wall/edge ratio |
| --- | ---: | ---: | ---: |
| forward | 0.995647–1.005127 | 0.994120–1.005133 | 0.994367–1.005035 |
| reverse | 0.997864–1.005370 | 0.997967–1.013103 | 0.998074–1.012927 |

All kernels retain rising cost per edge over 16K→1M, including predecoded. Dense endpoints:

| Kernel | Forward I/edge growth | Reverse I/edge growth | Forward C/edge growth | Reverse C/edge growth |
| --- | ---: | ---: | ---: | ---: |
| scalar | 0.997059–0.998940 | 0.996442–0.998919 | 2.652952–3.021282 | 2.577559–3.019760 |
| tile8 | 0.998154–0.999111 | 0.997783–1.000087 | 2.533374–2.925628 | 2.542390–2.878248 |
| map_only | 0.991845–0.996007 | 0.991678–0.996130 | 3.678961–3.769274 | 3.609389–3.774350 |
| predecoded | 0.997118–0.998634 | 0.996227–0.998607 | 1.866115–2.170701 | 1.811541–2.167510 |

All 144 growth rows per campaign include both adjacent intervals, both placements, all families/seeds and both clocks. Near-constant instruction volume plus increasing counted cost is a descriptive result, not a complexity fit or physical-frequency measurement.

| Campaign | All-call P-time share | System-time share | Counted cycles / CPU ns |
| --- | ---: | ---: | ---: |
| forward | 0.998935–1.000000 | 0.000589–0.045331 | 3.134691–3.885119 |
| reverse | 0.998634–1.000000 | 0.000577–0.164257 | 3.086752–3.858152 |

The reverse campaign includes a call with 16.43% system-time share; it is retained. P shares are high but not exactly 1 throughout. The continuous guard establishes the checked deadline/suspend/ownership conditions, not quietness, affinity or constant rate. Reversed outer order does not cancel all within-child setup, thermal or nonlinear drift effects.

Evidence: [forward audit](../audit-forward01/AUDIT.json), [reverse audit](../audit-reverse01/AUDIT.json), [all 180 paired campaign ratios](paired-campaign-ratios.csv), [actual codegen review](../check01/INDEPENDENT_CODEGEN_REVIEW.md).
