# Two-round fusion focused oracle (unexecuted)

One C++17 TU includes `../after/kkt/experimental_multigraph_contraction.hpp`, whose unchanged original helper is the fresh sequential comparator. Both use the same physical after/common WORK and PHASE definitions. The exact work registry dependency is copied under `oracle_dependencies`; its identical WorkStats include is suppressed by the already-loaded common include guard. Compile with assertions, `-DKKT_ENABLE_WORK_STATS -DKKT_ENABLE_PHASE_STATS` in both native and sanitizer profiles. No production TU, linker alias or new native harness is needed for this focused test.

The slow independent oracle computes per-vertex argmin by an O(nm) scan, emits selected IDs through its own edge bitmap, and numbers selected-edge components using adjacency/BFS. It materializes the exact stable quotient and then independently repeats that oracle when the first quotient is nonempty. It does not use the production packed key, functional-walk maps, successor rule, DSU or a solver to compute expected answers. The existing packed-key boundary check is separate.

Every input compares the fresh sequential pair and the fused helper against exact edges1, edges2, second_started, complete final Edge records/order, vertex count and max_edge_id. Input immutability is checked. Both invocations compare all65 WORK fields with independent expected counts. Candidate counts apply exactly the four reviewed piecewise deltas; an explicit loop confirms the other61 fields are unchanged. All20 phase-entry fields are checked: ordinary contraction/minimum scopes are1 or2, fused contraction is1 and minimum is2 exactly when first BFS component count exceeds1 (including zero first crossings). Wall/allocator values are not compared.

All13,011 prior graph/order fixtures are retained:6 fixed+4 composition graphs,4096 exhaustive tie graphs and7×33 generated graphs, each in original/reversed/rotated order. Two additional graphs in3 orders yield13,017 pairs. They share four active pair components separated by isolates and a final surviving edge, with x1/m above and below1/3. The latter has20 internal parallel records, deliberately making physical scan visits increase. All four early/nonterminal branches and both nonzero scan-delta signs are required. There are784 packed-key comparisons. This checks one two-round pair per input; it does not assume progress on helper-only self-loop cases.

Helper ties, self-loops and repeated external IDs test baseline compatibility only. Full-solver correctness/expected-complexity claims retain the selected loop-free, distinct-ID, distinct-weight domain. Complete RNG state, ordered full-solver IDs, immutable public input and future recursive graph equality require the separately reused full-solver observation/certificate gate; no such execution is claimed here. No new assertion-death modes are invented by this focused source.

Exact success line:

```
PASS two_round_fusion graph_cases=13017 legacy_cases=13011 extra_cases=6 pair_comparisons=13017 key_pairs=784 branches=4 scan_delta_signs=2 work_fields=65 changed_fields=4 phase_fields=20
```

This package has not been compiled or executed. Source counts are a prepared contract, not native PASS. Root is the sole native launcher.
