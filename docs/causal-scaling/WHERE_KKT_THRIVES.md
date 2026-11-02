# Where KKT thrives

KKT's clearest measured niche here is a graph that keeps many edges alive through repeated Borůvka contractions. Its sampling and filtering can become worthwhile when they prevent enough later work.

One [matched six-solver study](../../benchmark/results/lower-density-2026-10-15/README.md) used engineered hierarchical core weights and cheap attached leaves. At **2,097,152 vertices and 33,554,432 edges**, KKT's median wall time was **2.831 seconds**. The paired ratios were:

| Comparator | KKT / comparator time |
|---|---:|
| Compacting Borůvka, deduplicating quotient edges | **0.2425** |
| Retained-edge Borůvka, sharing KKT's contraction kernel | **0.7088** |
| Original Borůvka implementation | **0.5299** |
| Prim (`std::set`) | **0.6281** |
| Kruskal | **1.2152** |

Below one favors KKT; wall and process-CPU ratios agree at the displayed precision. Each entry is the median of 12 paired ratios, not a ratio of median times. All 12 pairs favor KKT against the four Borůvka/Prim controls; all 12 favor Kruskal. [Complete comparisons](../../benchmark/results/lower-density-2026-10-15/analysis-attempt01/comparisons.csv).

**Weights change the answer.** Shuffling only the core weights, while preserving topology, labels, IDs, edge order and the weight multiset, changes the largest retained-edge ratio from **0.7088 to 1.1219**: KKT loses. Kruskal is not always ahead either: on the shuffled 8,192-vertex case KKT takes **0.7133** of its wall time, winning all 12 pairs. No point in this matrix beats all five controls.

The [matched work study](../../benchmark/results/lower-density-2026-10-15/work/README.md) supplies a mechanism hypothesis: at the large ordered point, cumulative contraction input is about **2.404m** for KKT, **7.454m** for compacting Borůvka and **17.907m** for retained-edge Borůvka. These are logical volumes, not cache measurements or an attribution of elapsed time.

These are **synthetic fixtures**, not application data. Results belong to the October 15 experimental `a19c9df2` capture, private sampling probability 1/8, and an Apple M3 Max; they do not certify today's solver or a general speed advantage. Two graph seeds and one sampler seed, with no logged sleep overlap, still do not establish a quiet host or broad reproducibility. [Methods, implementation boundaries and excluded sleep evidence](WHERE_KKT_THRIVES_EVIDENCE.md).
