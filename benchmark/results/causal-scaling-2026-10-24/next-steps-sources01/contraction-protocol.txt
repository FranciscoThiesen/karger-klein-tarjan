# Actual first-contraction degree-pass address replay

This diagnostic extracts a real first-contraction component map from the selected031 retained-parallel/composed helper. It then calls one standalone, noinline degree-pass function with two physical placements of that same map. It is not a solver optimization and does not time a full contraction or KKT invocation. Production files and prior experiments remain unchanged.

`selected/` contains nine byte-identical headers from prefix worktree commit883be8c0b7723fc9e0d5aefb51fb84c28c6fe5bf (the selected031 production code, later documentation commit). `SELECTED_ORIGINS.json` records the exact source/copy hashes. The helper and fixture generators are inline, so **no production object relink is necessary**. The new driver and kernel are the only native translation units. The V6 header is the unchanged memory-calibration observer.

## Extraction and oracle

Generate the existing leaf_hierarchy4, leaf_shuffled4 and gnm_random fixtures at n=16384,262144,1048576, seeds19000013/19000043. Densities are32n for the two attachment families and16n for random. No fixture/RNG code changes. Original weighted/topology fingerprints use the existing byte-wise fingerprint definition.

Call the production `retain_parallel_step_compose_quotient_map` before timing. Resolve its selected edge IDs through the fixture's distinct contiguous-ID lookup. An independent DSU includes every original vertex, including isolates. Union selected endpoints, then assign component IDs by first encountered original vertex in ascending order. This matches production's ascending first-unassigned component numbering; DSU representative IDs themselves never become component IDs.

Compute independent degrees/crossings from the original edge stream, compact active components in ascending raw-component order, and compare **every production quotient record**, including stable order, normalized endpoints, cost and ID. Compare quotient vertex/edge counts and max_edge_id. Original graph immutability and fingerprints are checked. Only after this exact join succeeds does replay begin. Quotient/selected-ID/DSU/ID-index temporaries die before replay allocation and timing.

The production helper returns before its degree pass when raw component_count<=1. Such a measurement input is explicitly ineligible and fails before observation; it is not replaced or given invented work. component_count>1 with zero crossings remains a real m-visit pass. The tiny fixtures test both cases. This extraction validates the actual first pass only, not all recursive helper populations.

## Physical placement and observation

Allocate one editable Edge vector, one16*n-int backing map and one raw-component degree vector for both modes. Keep the original Edge vector immutable. Allocation addresses and the single kernel address are recorded and must stay fixed throughout the child.

- Dense: write map[i]=component[i]; replay endpoints remain original vertex indices.
- Padded: write map[16*i]=component[i]; replay endpoints become16*original endpoints.

The selected physical positions overlap, so encode only the chosen mode before each call. Rewrite the same Edge buffer outside timing, preserving cost, ID, orientation and array order. Map values and degree indices remain **logical raw-component IDs**. Reset the same degree buffer to zero outside timing. All shifted endpoints remain below2^24 for n<=2^20. No stride or mode enters the timed function, and there are no timed assertions, map rewrites or new queues.

`kernel.cpp` copies the selected production degree-loop body; only its contiguous range adapter changes to a pointer/count loop. It visits all m original edges, loads the same two component values, takes the same crossing branch, increments the same degree cells in the same order, and returns the same crossing count in both modes. The entire degree vector is checked against the independent oracle after every call, along with active map values and every rewritten edge. A degree fingerprint is retained, but the full vector equality is the actual check. Do not infer a pure cache or TLB cause: the intervention changes map access spacing, page footprint and cache indexing together. At native128B lines,64B padded slots place two map values per line; this is not one vertex per cache line.

One recorded warmup plus four measured rounds per mode gives10 calls/child. Warmup order is dense/padded, then measured orders dense/padded, padded/dense, dense/padded, padded/dense. Setup writes and the preceding validation can affect residency; there is no cold-cache/equal-residency assertion or flush. `SCHEDULE.json` freezes18 children in a randomized first-seed case order and the reverse second-seed order:18 metadata rows,180 calls,36 warmups and144 measured calls. Keep every call/failure. Root may choose a shorter matrix only by a separate pre-capture recipe, not after outcomes.

Report natural edge visits=m, logical map loads=2m and degree updates=2*crossings. These agree exactly between modes; instruction/cycle counts may differ with execution conditions. The denominator is m for per-edge costs; neither the fixture size n nor a fixed synthetic load count substitutes for it. Compare within each seed/fixture and preserve both CPU/wall clocks, V6 raw task deltas, P shares, timebase and count/CPU rate context. No confidence interval, fit or direct full-solver claim follows from these repeats.

The V6/UTC/CPU/continuous boundaries match the other controls. All extraction, graph generation, allocation, remapping, zeroing and oracle work are outside them. The V6 envelope is wider than kernel timing and includes clock calls. Native128B/16KiB geometry and per-level cache metadata are recorded; no affinity, power or thermal settings change.

At largest hierarchy input, the two live Edge vectors contain1GiB of payload in total. The map backing adds64MiB; original component and two degree arrays add at most12MiB. This is a live payload accounting statement, not RSS: fixture hash tables, allocator retention and extraction temporaries have additional memory cost. The unchanged bounded owner enforces12GiB sampled RSS and300 continuous seconds per child,7200 seconds total, including setup. No trace binary payload is archived; fixtures and all derived inputs regenerate from exact source/seed bindings.

## Finite root build and launch

From the fusion worktree, after creating `.build/contraction-address-replay`, root may compile:

```sh
/usr/bin/arch -arm64 /usr/bin/clang++ -std=c++17 -O3 -march=native -Wall -Wextra -UNDEBUG -isysroot /Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk -L/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk/usr/lib benchmark/contraction_address_replay/main.cpp benchmark/contraction_address_replay/kernel.cpp -o .build/contraction-address-replay/native
/usr/bin/arch -arm64 /opt/homebrew/opt/llvm/bin/clang++ --driver-mode=g++ -std=c++17 -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer -UNDEBUG -isysroot /Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk -L/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk/usr/lib benchmark/contraction_address_replay/main.cpp benchmark/contraction_address_replay/kernel.cpp -o .build/contraction-address-replay/sanitizer
```

No LTO. Review the actual single degree-pass entry/call target before timing. Native/SAN `--self-test` expects `PASS contraction_address_replay cases=12 terminal_cases=3 kernel_calls=37 negative_cases=8`: hand cases include isolates, loops, parallel edges, signed costs, zero crossings and terminal paths; six small frozen fixtures supplement them. Repeated1/16/16/1 encoding uses the same allocations. Corruption checks reject wrong degrees/crossings, maps, endpoint/cost records, stride, duplicate IDs and invalid endpoints. This source author has not compiled or executed these checks.

`make_recipe.py --binary-sha256 SHA --output /ABSOLUTE/FRESH/recipe.json` binds a root-reviewed binary and frozen sources, writes a released recipe and launches nothing. Use canonical Python `/usr/local/opt/python@3.14/bin/python3.14`, then the unchanged continuous-clock `guarded_recipe.py`. Its acceptance is owned-lifecycle/timing-quality evidence, not host quietness or a hardware-cause certificate. `HELD_RECIPE.json` stays unchanged and unreleased.
