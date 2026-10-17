# Why verifier_arc_visits grows on the hierarchy inputs

The 16K→1M rise is a change in which verifier branch runs, not a hidden logarithmic arc loop. On the exact prefix build, connected sampled trees bypass forest partitioning. A disconnected nonempty sampled forest triggers adjacency construction and a component DFS that charges each of its two directed arcs exactly once. At 1M, hierarchy G1/G2 have five such calls out of 31 verifier calls. This is a real implementation transition within the measured range, but it is neither an asymptotic change nor evidence that all elapsed-time curvature comes from this branch.

This independent scalar audit reads only completed [full-work01](../../benchmark/results/prefix-label-depth-2026-10-16/full-work01/capture.json) and [phase01](../../benchmark/results/prefix-label-depth-2026-10-16/phase01/capture.json), both bound to build `45935beafe2dc26f0c29c6feff66caf6123ec7dcb1f20c4fcdc0f3f0d4a7ac26` with composed/depth parent `92ff6eb3e4cc33e1d082f0b05f1985465314aa23`; the accepted prefix source/evidence was later committed as `031062b944b6d060b7549f2d1a0925c8343e5d20`. It verifies all 132 work stdout hashes, both calls per policy, the complete 66-input matrix, exact identities and the existing prefix 63-equal/+3V/+2V contract. The phase join covers both policies, all 24 inputs, all 192 raw calls and matching partition/tree/FBT/LCA entry counts. It does not re-run the owned-capture validator or import experiment modules. No native jobs, tests, new timing or partial Google outputs were used.

## Source and reconstruction

[heavy_edge_marks_impl:543](../../verifier/verifier_v2.cpp#L543) charges calls/vertices/forest edges before the early return. Line 548 returns when the query graph or sampled forest is empty. Under these KKT inputs, [the caller:366](../../kkt/kkt.cpp#L366) already establishes a nonempty loop-free query graph and at least two vertices, so such a return means an empty sampled forest. The connected-tree test at 558 is `forest.size()==n-1`. All other nonempty forests follow the component code at 564–677. Both DFS increment sites (599,605) advance an adjacency cursor once; each forest edge therefore contributes exactly two arc events. The subsequent remapping also scans every query edge in that invocation, which the arc counter alone does not measure.

Let L,V,F,C,T be verifier_calls, verifier_vertices, verifier_forest_edges, verifier_components and verifier_tree_calls. Let B be fbt_output_vertices; A be verifier_arc_visits. Use subscript d for disconnected-branch totals, e for empty early returns, and c for the tree shortcut.

- `F_d=A/2` exactly.
- The compressed helper charges one set-depth visit and one answer-offset visit per FBT vertex ([header:32](../../verifier/experimental_compressed_queries.hpp#L32), [144](../../verifier/experimental_compressed_queries.hpp#L144)). Subtracting `2B` leaves partition vertex visits `P_v=2V_d+C_d`. Since every forest has `C_d=V_d-F_d`, `V_d=(P_v+F_d)/3` and `C_d=V_d-F_d` exactly.
- Empty-return vertex total is `V_e=V-F-C`. All 66 inputs have V_e either 0 or 2. Because each KKT verifier invocation has at least two vertices, the latter proves exactly one empty-return call. Hence `L_e=V_e/2`, `L_d=L-C+C_d-L_e`, `L_c=L-L_d-L_e`. These are reconstructions from existing aggregates and the valid-forest source contract, not newly captured per-invocation traces.
- `verifier_tree_vertices-T=F`, `sampling_calls=L` and `kkt_calls=2L+1` hold for every input. The isolated vertices in nonempty forests total is `C-T`; nontrivial disconnected components total `T-L_c`. G1 at 1M has six nontrivial components across five disconnected calls, so it would be incorrect to assume every disconnected forest is one giant tree plus isolates.
- With M=verifier_edges and M_t=verifier_tree_edges, subtracting tree construction/gather/scatter and forest passes gives `R=verifier_edge_visits-2(B-T)-2M_t-A`. R is exactly the disconnected query-edge scan plus its within-component result-remapping scan. If L_e=0, `M_d=(R+M-M_t)/2` exactly. In the two empty cases, their query-edge counts are not separately identifiable; the table retains the conservative `ceil(R/2) <= M_d <= min(R,M)` bound instead of inventing an exact count.

All divisions/integer identities and nonnegative bounds above were checked on both policies and both work calls. No comparison of clock durations enters these reconstructions.

## All 11 hierarchy sizes

A is the arc count; D/E are reconstructed disconnected/empty calls. `R/N` covers the two disconnected query-edge passes described above, with N=n+m. The CSV retains all 66 inputs and exact rational rates.

| G | n | L | D | E | A | A/N | R/N |
|---|---:|---:|---:|---:|---:|---:|---:|
| G1 | 1,024 | 6 | 0 | 0 | 0 | 0.000000000 | 0.000000 |
| G1 | 2,048 | 7 | 0 | 0 | 0 | 0.000000000 | 0.000000 |
| G1 | 4,096 | 7 | 0 | 0 | 0 | 0.000000000 | 0.000000 |
| G1 | 8,192 | 10 | 1 | 0 | 124 | 0.000458688 | 0.013099 |
| G1 | 16,384 | 12 | 2 | 0 | 110 | 0.000203451 | 0.008404 |
| G1 | 32,768 | 15 | 1 | 0 | 2,042 | 0.001888391 | 0.052936 |
| G1 | 65,536 | 15 | 2 | 0 | 4,342 | 0.002007687 | 0.058794 |
| G1 | 131,072 | 18 | 4 | 0 | 9,146 | 0.002114498 | 0.064519 |
| G1 | 262,144 | 21 | 4 | 1 | 22,364 | 0.002585209 | 0.077486 |
| G1 | 524,288 | 27 | 4 | 0 | 44,688 | 0.002582897 | 0.077031 |
| G1 | 1,048,576 | 31 | 5 | 0 | 86,410 | 0.002497182 | 0.075147 |
| G2 | 1,024 | 6 | 0 | 0 | 0 | 0.000000000 | 0.000000 |
| G2 | 2,048 | 6 | 0 | 0 | 0 | 0.000000000 | 0.000000 |
| G2 | 4,096 | 9 | 0 | 0 | 0 | 0.000000000 | 0.000000 |
| G2 | 8,192 | 10 | 0 | 0 | 0 | 0.000000000 | 0.000000 |
| G2 | 16,384 | 13 | 1 | 1 | 50 | 0.000092478 | 0.004711 |
| G2 | 32,768 | 14 | 2 | 0 | 536 | 0.000495679 | 0.013729 |
| G2 | 65,536 | 16 | 1 | 0 | 4,090 | 0.001891165 | 0.054382 |
| G2 | 131,072 | 18 | 3 | 0 | 10,664 | 0.002465450 | 0.073544 |
| G2 | 262,144 | 22 | 6 | 0 | 22,796 | 0.002635147 | 0.079247 |
| G2 | 524,288 | 26 | 4 | 0 | 43,132 | 0.002492962 | 0.075302 |
| G2 | 1,048,576 | 31 | 5 | 0 | 89,596 | 0.002589255 | 0.077069 |

The 16K→1M arc-rate factors are exactly 8641/704=12.2741477273 for G1 and 22399/800=27.99875 for G2. At 1M A/N is 0.002497181748 and 0.002589254668; the largest rate across **all** sizes is 0.002635146632 at hierarchy G2/262K. These are counts normalized by input size, not time shares.

At 1M the disconnected calls contain 43,266/44,861 vertices, 43,205/44,798 forest edges and 1,301,299/1,334,679 query edges (G1/G2). Their forest edges are 23.4099%/24.2625% of all verifier forest edges, whereas the arc rate began near zero at 16K. D is not monotone in n; the ordered hierarchy has a finite branch-mix transition, not a newly discovered per-arc log factor.

The exceptions matter. The two empty-forest returns are hierarchy G2/16K and hierarchy G1/262K, each on two vertices. **Shuffled G2/262K is not an empty return:** it has one disconnected call, 589 vertices, 587 forest edges, 1,174 arc visits and 114,943 query edges. Every other shuffled input and every random input uses only the connected-tree shortcut. Thus “the other four curves are zero” is true for their 16K/1M endpoints, but not for the complete size matrix.

## Completed phase evidence

`partition` is exclusive wall time by [Scope:63](../../common/phase_stats.hpp#L63): entering nested tree_setup/FBT/LCA/query phases pauses its charge. It includes shared branch checks, disconnected adjacency/DFS/remapping and destruction of its local vectors/marks before the scope ends. Consequently it is not an isolated timer for the disconnected branch. All below are means over the three timed calls in the existing phase build; warmups and individual calls remain in CSV, and no phase measurement substitutes for uninstrumented solver timing.

| Family | G | n | Partition ns/N | Partition / total mean |
|---|---|---:|---:|---:|
| gnm_random | G1 | 1,024 | 0.005610447 | 0.021991% |
| gnm_random | G1 | 16,384 | 0.000448788 | 0.001474% |
| gnm_random | G1 | 262,144 | 0.000087439 | 0.000205% |
| gnm_random | G1 | 1,048,576 | 0.000033509 | 0.000080% |
| gnm_random | G2 | 1,024 | 0.002412684 | 0.010564% |
| gnm_random | G2 | 16,384 | 0.000397327 | 0.001441% |
| gnm_random | G2 | 262,144 | 0.000109130 | 0.000285% |
| gnm_random | G2 | 1,048,576 | 0.000028087 | 0.000066% |
| leaf_hierarchy4 | G1 | 1,024 | 0.010258838 | 0.015613% |
| leaf_hierarchy4 | G1 | 16,384 | 0.064501213 | 0.157190% |
| leaf_hierarchy4 | G1 | 262,144 | 0.278235349 | 0.644854% |
| leaf_hierarchy4 | G1 | 1,048,576 | 0.298292545 | 0.641472% |
| leaf_hierarchy4 | G2 | 1,024 | 0.007358744 | 0.028103% |
| leaf_hierarchy4 | G2 | 16,384 | 0.021350591 | 0.077267% |
| leaf_hierarchy4 | G2 | 262,144 | 0.273621029 | 0.682532% |
| leaf_hierarchy4 | G2 | 1,048,576 | 0.332562543 | 0.762085% |
| leaf_shuffled4 | G1 | 1,024 | 0.001647333 | 0.007459% |
| leaf_shuffled4 | G1 | 16,384 | 0.000205917 | 0.000684% |
| leaf_shuffled4 | G1 | 262,144 | 0.000038571 | 0.000095% |
| leaf_shuffled4 | G1 | 1,048,576 | 0.000018081 | 0.000043% |
| leaf_shuffled4 | G2 | 1,024 | 0.002890230 | 0.012541% |
| leaf_shuffled4 | G2 | 16,384 | 0.000386556 | 0.001558% |
| leaf_shuffled4 | G2 | 262,144 | 0.056642320 | 0.150654% |
| leaf_shuffled4 | G2 | 1,048,576 | 0.000014421 | 0.000037% |

For hierarchy G1/G2, partition ns/N grows 4.624603633×/15.576268823× from 16K to 1M. Its largest-input mean shares are 0.6415%/0.7621%; individual timed shares there range 0.6372–0.6450% and 0.6889–0.8694%. The shuffled interior exception has a 0.1507% mean share. The other curves' 16K→1M partition ns/N falls, despite their nonzero fixed phase-transition/check overhead.

This establishes a small, measurable exclusive partition contribution and one finite source-level mechanism for nonconstant normalized work. It does **not** establish the entire causal runtime cost of disconnected forests, a cache explanation, or an asymptotic log. The branch can change downstream helper sizes; phase overhead and machine history also remain. Even attributing the whole measured partition scope to this path would bound only that scope in this instrumented run. A logarithmic time-fit selection must still be assessed against the complete workload and all other phases.

Artifacts: [all 66 work](../../benchmark/results/prefix-label-depth-2026-10-16/verifier-branch-audit01/all-66-work.csv), [all 48 policy phase summaries](../../benchmark/results/prefix-label-depth-2026-10-16/verifier-branch-audit01/all-48-policy-phase.csv), [all 192 phase calls](../../benchmark/results/prefix-label-depth-2026-10-16/verifier-branch-audit01/all-192-phase-calls.csv), [six endpoint pairs](../../benchmark/results/prefix-label-depth-2026-10-16/verifier-branch-audit01/16k-to-1m-endpoints.csv), [independent script](../../benchmark/results/prefix-label-depth-2026-10-16/verifier-branch-audit01/analyze_completed.py), [hash manifest](../../benchmark/results/prefix-label-depth-2026-10-16/verifier-branch-audit01/audit.json). The initial script's overly strong assertion that each disconnected forest had one nontrivial component failed on actual data; its source is retained as analyze_completed-attempt01.py. The final script instead checks the valid bound D<=nontrivial_components<=C_d and exports the actual count. This correction changed no source data.

The archived audit is unchanged; this copy uses repository-relative links. Root reviewed the source identities and all reported exceptions.
