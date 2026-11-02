# Independent seven-size stream audit

Both campaigns independently reproduce **180,096 CSV cells each**, all 840 calls (168 warmups and 672 measured), 168 coherent arm aggregates, 168 contrasts, 840 round contrasts and 42 metadata records. All 42 input/component/quotient/checksum identities agree across campaigns, and the outer launch indices are exact mirrors. The old 18 identities match their historical ledger; the 24 intermediate inputs retain their executed native oracles. Campaigns remain separate and unpooled.

The mapped checksum has substantially larger 16K→1M cost growth than the sequential stream in both campaigns. Its dense cost is already close to its largest-size value by 256K. This finite-range shape is preserved without fitting an asymptotic class, declaring a cache capacity threshold, or deleting intermediate sizes.

| Campaign | Dense kernel | Interval | I/edge growth | C/edge growth | CPU/edge growth | Wall/edge growth |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| forward | map_only | 16K→1M | 0.991639–0.996179 | 3.683497–3.761400 | 3.788301–3.864287 | 3.796154–3.869839 |
| forward | map_only | 256K→1M | 0.999311–1.000047 | 1.020157–1.030155 | 1.015257–1.036425 | 1.016013–1.037126 |
| forward | stream | 16K→1M | 0.981990–1.004830 | 1.216359–1.317988 | 1.237424–1.376789 | 1.240425–1.388916 |
| forward | stream | 256K→1M | 0.999093–1.013613 | 0.960077–1.018426 | 0.962608–1.026588 | 0.964863–1.027698 |
| reverse | map_only | 16K→1M | 0.991561–0.996085 | 3.675615–3.755347 | 3.705357–3.962754 | 3.724274–3.991566 |
| reverse | map_only | 256K→1M | 0.999011–1.000007 | 1.007916–1.028323 | 1.002841–1.037385 | 1.003265–1.037432 |
| reverse | stream | 16K→1M | 0.981936–0.995175 | 1.106574–1.307562 | 1.168766–1.370705 | 1.185311–1.391404 |
| reverse | stream | 256K→1M | 0.998976–1.003530 | 0.971617–1.025173 | 0.977851–1.026603 | 0.976685–1.027809 |

All six adjacent-size intervals, all kernels and both placements are retained in each audit’s size-growth.csv. The additional endpoint table contains both declared starts for every curve, including all instruction/CPI/rate metrics.

| Campaign | Contrast | Mode | I ratio | C ratio | CPU ratio | Wall ratio | C / CPU / wall lower |
| --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| forward | map_only padded/dense | padded | 0.998623–1.006304 | 1.153463–3.907438 | 1.142005–3.899721 | 1.141081–3.897777 | 0/42 / 0/42 / 0/42 |
| forward | stream padded/dense | padded | 0.986206–1.001903 | 0.919057–1.157185 | 0.929052–1.164417 | 0.927532–1.174425 | 25/42 / 22/42 / 22/42 |
| forward | stream/map | dense | 0.478089–0.484815 | 0.169860–0.523534 | 0.167986–0.518310 | 0.168058–0.516416 | 42/42 / 42/42 / 42/42 |
| forward | stream/map | padded | 0.475132–0.482925 | 0.044517–0.166917 | 0.044719–0.165707 | 0.044663–0.165855 | 42/42 / 42/42 / 42/42 |
| reverse | map_only padded/dense | padded | 0.999503–1.006286 | 1.134578–3.878177 | 1.144425–3.962209 | 1.143661–4.000749 | 0/42 / 0/42 / 0/42 |
| reverse | stream padded/dense | padded | 0.995768–1.001253 | 0.899850–1.069830 | 0.895082–1.067024 | 0.908509–1.076118 | 23/42 / 25/42 / 25/42 |
| reverse | stream/map | dense | 0.477887–0.482945 | 0.169631–0.569669 | 0.167144–0.552198 | 0.167305–0.545320 | 42/42 / 42/42 / 42/42 |
| reverse | stream/map | padded | 0.475217–0.481528 | 0.044412–0.176763 | 0.044529–0.174945 | 0.044493–0.174450 | 42/42 / 42/42 / 42/42 |

Largest-size duplicated sequential controls (padded/dense, all six cases):

| Campaign | I ratio | CPI ratio | C ratio | CPU ratio | Wall ratio | Counted C/CPU-ns ratio |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| forward | 0.986206–1.000085 | 0.950373–1.008412 | 0.937264–1.008472 | 0.946901–1.019591 | 0.947148–1.019493 | 0.983214–0.996093 |
| reverse | 0.995768–1.000086 | 0.986724–1.005776 | 0.986809–1.005629 | 0.974988–0.997329 | 0.975205–0.997188 | 0.992622–1.016060 |

The stream control reads identical decoded Edge values at the same timed address in its dense/padded modes; setup history differs. Its deviations from parity are retained, so it is a control against attributing every timing difference to a map demand load. The stream also executes a different instruction graph: the retained four-edge loops have 11 SIMD instructions versus 23 scalar instructions with eight map loads. Its speed cannot be subtracted as an isolated map latency. Predecoding is outside timing; this is not a whole-solver optimization result.

| Campaign | All-call P-time share | System-time share | Counted cycles / CPU ns |
| --- | ---: | ---: | ---: |
| forward | 0.994113–1.000000 | 0.000632–0.130501 | 3.285210–4.149500 |
| reverse | 1.000000–1.000000 | 0.000622–0.122240 | 3.309874–4.070234 |

These are descriptive ranges, not confidence intervals. The continuous guard passes its specified clock, deadline and ownership checks; it does not establish quietness, affinity, a particular cache/TLB cause, or constant frequency. Every warmup and measured round is retained. No measurements from the earlier dependency/address campaigns are pooled with these runs.

Evidence: [forward audit](../audit-forward01/AUDIT.json), [reverse audit](../audit-reverse01/AUDIT.json), [all endpoints](endpoint-growth.csv), [all size ranges](size-summary.csv), [largest stream controls](largest-stream-controls.csv), [all paired campaign contrasts](paired-campaign-ratios.csv), [actual codegen review](../check01/INDEPENDENT_CODEGEN_REVIEW.md).
