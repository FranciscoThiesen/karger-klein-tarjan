# What the competitive results establish

**Historical scope.** This note predates the [fresh-seed eight-solver confirmation](../../benchmark/results/all-solver-frontier-2026-11-15/README.md). See the [current proof and hardware synthesis](../kkt-blog-2026-11-19/POST.md) for the subsequent results.

Read-only evidence audit, 15 November 2026. No solver was rerun for this note.

**Yes, KKT has repeatable wins over Kruskal. Older experiments also found families where it beats all three classical repository implementations. The stronger six-solver studies have not established a family/size case whose pooled paired medians beat all five controls on both clocks.** These statements answer different questions; neither should replace the other.

## A clear win including Kruskal and retained-edge Borůvka

In the completed [eighth-distance study](../../benchmark/results/eighth-distance-2026-10-15/README.md), `leaf_distance4` at **16,384 vertices and 524,288 edges** has these pooled median wall times:

| Solver | Milliseconds |
|---|---:|
| Original Borůvka | 15.683 |
| Prim | 19.055 |
| KKT | 20.310 |
| Deduplicating compacting Borůvka | 25.119 |
| Retained-edge Borůvka | 27.721 |
| Kruskal | 28.431 |

The median **paired** KKT/Kruskal ratio is **0.701053**, or 29.9% less time. Both graph medians are below 0.705, and every one of the twelve trial pairs wins on both clocks. The wall trial ratios span 0.663834–0.724583. KKT also beats retained-edge Borůvka: paired wall ratio 0.717690, with all twelve pairs winning. Prim and original Borůvka remain faster.

This is a size interval, not one fortunate observation. On the same distance-ranked family at `m=32n`, the paired wall KKT/Kruskal ratios at n = 1,024; 4,096; 16,384; 65,536; and 262,144 are **0.8071, 0.7312, 0.7011, 0.8608, and 0.9113**. All sixty paired trials across those five sizes favor KKT on each clock. At n=1,048,576, the ratio reverses to 1.0292 wall / 1.0313 CPU. Larger is not uniformly better.

At **262,144 vertices and 8,388,608 edges**, KKT takes 502.207 ms, versus Kruskal 551.523 ms, retained Borůvka 707.264 ms, deduplicating Borůvka 1,811.171 ms, and original Borůvka 531.420 ms. Prim takes 494.244 ms. KKT beats the other four in every paired trial on both clocks, but its pooled Prim ratio is 1.020599 wall / 1.017965 CPU. This is a close all-solver contest, not an established all-solver win.

The largest paired reduction against Kruskal among the six-solver case/variants audited below occurs on the **shuffled twin at n=16,384, m=32n**: ratio 0.623147, with all twelve pairs winning on both clocks. Its absolute wall medians are KKT 17.673 ms and Kruskal 27.902 ms; retained Borůvka 13.965 ms, Prim 14.314 ms, and original Borůvka 8.264 ms are faster. This illustrates why “beats Kruskal” and “fastest solver” must stay separate.

Sources: [paired comparisons](../../benchmark/results/eighth-distance-2026-10-15/analysis/comparisons.csv), [graph comparisons](../../benchmark/results/eighth-distance-2026-10-15/analysis/graph_comparisons.csv), [absolute times](../../benchmark/results/eighth-distance-2026-10-15/analysis/summary.csv), and the linked independent raw audit in the study README. Ratios are medians of matched trial ratios; they need not equal ratios of displayed absolute medians.

These are connected engineered graphs: a path plus distinct random core chords, three cheap leaves per core vertex, and core weights ranked by dyadic ancestry. They are not road-network samples or necessarily metric weights. Graph seeds are 21000011/21000041, sampler seed 3203, six timed rotations and one checked warmup per solver/input. Repetitions reuse two graph/sampled-forest realizations; they are not twelve independent graphs. The whole study validated 1,008 outputs. Capture revision is `a6bfbdc48498f41d076d3346b3c29add3905ca51`; executable SHA-256 is `954068775a83e1c42db62ffb6777c398dc05fd5792c60d2f293df6532130951a`.

## An older family beats all three classical implementations

The [common-family study](../../benchmark/results/common-2026-10-11/README.md) measured `unbalanced_bipartite_16` at **262,144 vertices and 1,048,512 edges**:

| Solver | Primary hierarchical median, milliseconds |
|---|---:|
| KKT | 28.542 |
| Original Borůvka | 55.557 |
| Kruskal | 61.995 |
| Prim | 290.424 |

Its paired KKT/Kruskal ratios were **0.463225 primary / 0.474540 repeat**; KKT/Prim 0.093821 / 0.099498; KKT/original Borůvka 0.513587 / 0.512021. There were no losses or ties against any of these three competitors among the 36 matched observations per campaign. Both campaigns reused three graph seeds 17/42/999, three sampling labels 0/1/7, and four repetitions. Algorithm source was production revision `2d4fbf1`; infrastructure was frozen at `c9ed4cae8ee3bfce913cceb5298cbb961280baac`.

This is substantial practical competitiveness, including Kruskal. It **does not include the later retained-edge control**. The separate [production-contraction ablation](../../benchmark/results/common-2026-10-11/diagnostics/ablation_analysis/report.md) shows why that qualification matters: at n=262,144 KKT/continued-compaction is 1.0175 primary and 0.9884 repeat, with graph ranges crossing one. At n=65,536 the case medians are 0.9894 / 0.9909, but a repeat graph loses. No ablation case has every graph median below one in both campaigns.

Sources: [primary comparisons](../../benchmark/results/common-2026-10-11/primary_analysis/comparisons.csv), [repeat comparisons](../../benchmark/results/common-2026-10-11/repeat_analysis/comparisons.csv), and the study's absolute-time table. A small vertex cover makes contraction itself extremely effective; this family does not establish a strong benefit specifically from randomized filtering over continued contraction.

## Scope of the all-control audit

For each canonical `comparisons.csv` below, this audit grouped records by `(variant, case_id)`, required exactly the five controls `kruskal`, `prim`, `boruvka`, `compacting_boruvka`, and `multigraph_boruvka`, and checked whether all ten pooled paired medians (five controls × wall/CPU) were strictly below one. No rows were dropped based on their result.

| Archived study | Case/variant configurations | All-five wins on both clocks |
|---|---:|---:|
| [retention-control](../../benchmark/results/retention-control-2026-10-15/analysis/comparisons.csv) | 10 | 0 |
| [edge-view](../../benchmark/results/edge-view-2026-10-15/analysis/comparisons.csv) | 20 | 0 |
| [density-search](../../benchmark/results/density-search-2026-10-15/analysis/comparisons.csv) | 8 | 0 |
| [packed-sampling](../../benchmark/results/packed-sampling-2026-10-15/analysis/comparisons.csv) | 12 | 0 |
| [compressed-query](../../benchmark/results/compressed-query-2026-10-15/analysis/comparisons.csv) | 12 | 0 |
| [heldout-families](../../benchmark/results/heldout-families-2026-10-15/analysis/comparisons.csv) | 36 | 0 |
| [larger-hierarchy](../../benchmark/results/larger-hierarchy-2026-10-15/analysis/comparisons.csv) | 6 | 0 |
| [eighth-sampling](../../benchmark/results/eighth-sampling-2026-10-15/analysis/comparisons.csv) | 12 | 0 |
| [eighth-extension](../../benchmark/results/eighth-extension-2026-10-15/analysis/comparisons.csv) | 14 | 0 |
| [eighth-distance](../../benchmark/results/eighth-distance-2026-10-15/analysis/comparisons.csv) | 12 | 0 |
| [lower-density](../../benchmark/results/lower-density-2026-10-15/analysis-attempt01/comparisons.csv) | 30 | 0 |
| **Total** | **172** | **0** |

These 172 configurations are **not independent families or a population survey**. Some repeat workloads or compare implementation variants. This result is scoped to these archived tables, not every conceivable graph or every repository artifact. It does not exclude individual trial wins or graph-instance wins.

The closest pooled result is `leaf_distance4`, n=131,072, m=16n in lower-density: KKT/Kruskal is **1.009299** on CPU (1.009293 wall), while its four other wall ratios are 0.607673 deduplicating Borůvka, 0.811611 retained Borůvka, 0.846981 Prim, and 0.956337 original Borůvka. The next closest is the n=262,144, m=32n distance case above, whose remaining loss is Prim.

There are narrow **individual graph-instance** wins against all five: lower-density n=131,072/d16, graph seed 23000029, whose largest graph-level ratio across all controls and clocks is 0.982775; and eighth-distance n=262,144/d32, seed 21000011, whose largest is 0.990230. Their companion graph instances lose to a comparator. These are interesting leads, not a repeatable family-level all-control result. Exact rows are in the studies' `graph_comparisons.csv` tables.

## Relation to the current implementation

The six-solver measurements above are historical October captures. The favorable eighth build uses retained parallel quotients, direct Edge verifier input, compressed verifier queries, and private scalar p=1/8 sampling. It is not a fresh benchmark of the November vector-output implementation, and no November improvement factor is multiplied into these times.

The [lower-density crossover](../../benchmark/results/lower-density-2026-10-15/README.md) remains a useful independent result: at n=2,097,152 and m=33,554,432, KKT's paired retained-B ratio is 0.708792, but its Kruskal ratio is 1.2152. Shared optimized contraction makes the retained-B comparison evidence that sampling/filtering can repay its cost. It does not make KKT the fastest solver on that graph.

A defensible public statement is: **“KKT is practical on some connected graph families. It can beat Kruskal, and it can beat a strong Borůvka continuation that shares its optimized contraction. We have not yet established a family-level winner over every strongest measured alternative in one six-solver campaign.”** No finite timing claim here proves an asymptotic bound or permanent dominance.
