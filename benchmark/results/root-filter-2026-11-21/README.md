# What did the first KKT filter actually discard?

On the archived discovery graph with 262,144 vertices and 4,194,304 edges, KKT discarded **3,704,411 of 3,964,928** edges after two contractions. Its shuffled-weight twin discarded an even larger fraction. The ordered case gives KKT its all-solver lead despite the shuffled case having the more selective root filter. On this same pair, fused Borůvka's contraction takes 17 logical rounds with ordered weights and eight with shuffled weights. [Timing and contraction evidence](../all-solver-frontier-2026-11-15/README.md)

In the original discovery timing run, shuffling moved KKT's median CPU time from **208.2 to 180.7 ms**. Fused Borůvka fell from **269.3 to 147.2 ms**. Both benefited and their ranking flipped. Each value is the median of eight plain, non-warmup calls on the exact input used by this diagnostic. The raw rows are in `discovery1/004-leaf_distance4-n262144-d16-g35000011-s350003.jsonl` and `discovery1/003-leaf_shuffled4-n262144-d16-g35000011-s350003.jsonl`. [Tracked evidence archive](../all-solver-frontier-2026-11-15/evidence.tar.gz)

| Input vertices | Ordered survivors / edges entering the filter | Shuffled survivors / edges entering the filter |
|---:|---:|---:|
| 4,096 | 4,164 / 61,952 (6.72%) | 1,940 / 61,496 (3.15%) |
| 16,384 | 16,797 / 247,808 (6.78%) | 8,493 / 246,649 (3.44%) |
| 65,536 | 63,999 / 991,232 (6.46%) | 33,334 / 986,941 (3.38%) |
| 262,144 | 260,517 / 3,964,928 (6.57%) | 130,839 / 3,948,365 (3.31%) |

All cases have 16 edges per input vertex, graph seed 35000011 and solver seed 350003. At the largest size the ordered quotient had 32,768 vertices. Its sample contained 495,314 edges and its sampled tree had 32,767 edges. The shuffled quotient had 16,377 vertices, 493,319 sampled edges and 16,376 sampled tree edges. With independent sampling at probability 1/8 per edge, the expected number of survivors is bounded by eight times the remaining vertex count. An individual sample can exceed this bound, as the smaller ordered examples illustrate. [Exact counts and fingerprints](discovery.json)

## Check every discarded edge

The untimed driver uses the original trace program and its graph/solver seeds, compiler switches, and independent MST certificate. It checks every archived C++ source/header digest, then instruments a temporary copy of the solver immediately after the actual filter has written its survivors. The observation sees the sampled graph, its recursive forest's parent-position IDs, the entire quotient, its verifier marks, and the survivor vector. Each input produces three checks.

1. Sort quotient edges by increasing weight. Before each edge, a disjoint-set structure holds connectivity using only cheaper edges from the actual sample. If the endpoints are already connected, the edge is heavy. Check this decision against the verifier's mark at that position.
2. If a sampled edge joins two different components, merge them and require the recursive sampled forest to contain that edge. Require every other edge to be absent from the sampled forest. This checks the forest membership itself, including which sample edges were rejected.
3. Walk all quotient edges in input order. Check the endpoints, weight, and original ID of every survivor in the materialized output. The complete solver then finishes its second recursive call and returns the independently certified MST. Every original JSON record in the archived trace, including all work counts, must reproduce.

For example, on a triangle with edge weights 2, 3, and 9, suppose only the 2 and 3 enter the sample. When we reach 9, its endpoints already connect. Checking connectivity *before* considering the current edge also explains why 2 and 3 themselves survive. The sort and extra memory belong to the checker, outside benchmarking.

The replay reads `trace-build01/BUILD.json`, `build01/compiler-version.stdout`, `trace.jsonl`, and `trace-n{4096,16384,65536}.jsonl` directly from the tracked archive. It checks the archive SHA-256 and the Apple clang version (15.0.0, clang-1500.3.9.4), selects arm64, and resolves the active macOS SDK through `xcrun`. To reproduce on that toolchain, run these commands from the repository root.

```sh
python3 benchmark/all_solver_frontier/root_filter.py > /tmp/kkt-root-filter.json
diff -u benchmark/results/root-filter-2026-11-21/discovery.json /tmp/kkt-root-filter.json
```
