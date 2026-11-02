# First-contraction dependency replay

This is a standalone diagnostic, not a production optimization or a full-solver benchmark. It reuses the frozen first-contraction extraction, fixture generators, selected031 helper, DSU reconstruction and complete ordered quotient oracle from `../contraction_address_replay/trace.hpp`. Existing files are unchanged. The eighteen inputs are the same three families, sizes 16K/262K/1M, and graph seeds 19000013/19000043. Hierarchy/shuffled have m=32n; random has m=16n. The production helper must actually reach its degree pass (raw components >1); zero crossings remain eligible. No input is substituted after observing a result.

## Four arms, one physical allocation set

| Kernel | Timed work per original edge | Intended comparison |
|---|---|---|
| `scalar` | Two vertex→component reads, one crossing test, two ordered degree increments per crossing | Exact existing standalone degree function; its source is linked unchanged. |
| `tile8` | The same logical map reads/tests/increments; gather up to eight endpoint pairs, then update in original order | Changes scheduling with 64 bytes of explicit scratch, one bounded tail and no extra full-input pass. |
| `map_only` | Two map reads and two unsigned checksum accumulations; no crossing test or degree update | Tests the upstream stream with a different instruction/dependency graph. |
| `predecoded` | Two direct component values from Edge endpoints, one crossing test, original ordered updates; no map reads | Tests downstream updates after decoding outside timing. |

All functions take the same pointer/count interface, live in separate translation units from the driver, and are noinline. No LTO, prefetch, atomics, volatile loads or compiler barriers are added to timed kernels. The map-only two-lane sums are mixed once after the scan and consumed through the driver's volatile sink and independently checked result. The oracle computes the sums from the immutable original trace, not the encoded input. Actual assembly must confirm both map loads survive; a checksum alone is not emitted-code proof.

Every arm uses the same editable 16-byte Edge array, 16*n-int map backing and raw-component degree array at fixed addresses. Original edges stay immutable. Dense encodes map index v; padded encodes 16*v. Map values and degree addresses remain logical raw-component IDs. Predecoded records instead store those component IDs in the same Edge endpoints, preserving cost, ID, orientation and order. Its dense/padded labels are **duplicated semantic controls**: it never reads either map placement during timing. They retain the different map-setup history and must not be described as a map-access intervention for this kernel.

Before every observed call, prepare writes the chosen map placement, rewrites the one Edge buffer, reads logical source components and verifies their sums for every arm, then zeros the same degree buffer. Those common component reads are additional setup compared with the October 24 address replay: the scalar kernel source is unchanged, but setup is not byte-identical, and old timings must not be pooled with this campaign. There is no allocation, encoding, validation or second pass inside the observation. The predecoded encoding changes endpoint values and their dependency path; setup and preceding validation can change residency. We make no cold-cache or identical-residency claim. The map-only aggregate checksum is not a collision-free per-load output oracle; full input validation and actual retained-gather inspection remain necessary.

After every call, compare the full degree vector (or exact all-zero vector for map-only), the return value, all active map values and every encoded edge against independent expectations. Retain fingerprints, physical addresses, function addresses and the original production quotient proof. Only the first/root pass is covered; nothing here measures its recursive population or its fraction of whole-solver runtime.

## Finite schedule and quantities

Each child emits one metadata row and 40 calls: four kernels × two placement labels × one warmup plus four measured rounds. Warmup is scalar/tile8/map_only/predecoded with dense then padded. Measured kernel order rotates left by round 0/1/2/3, so each kernel occupies each position once. Placement order is dense/padded on rounds 0/2 and padded/dense on rounds 1/3. Retain all 720 calls: 144 warmups and 576 measured. The first campaign uses the frozen old eighteen-child order; a second, separately retained campaign may reverse that exact order with `--order reverse`. Do not pool campaigns or pick a favorable order.

The denominator is natural m visits per call. Log true per-arm counts: map loads 2m except predecoded=0; degree updates 2x except map-only=0; crossing tests m except map-only=0; checksum accumulations 2m only for map-only. Explicit tile scratch is 64 bytes; actual compiler frame/spills remain an emitted-code question. `encoded_map_span_*` describes the prepared mapping, including when it is unused; `timed_map_reads_present` distinguishes that case. Degree payload/span fields describe the allocated array, not measured traffic or necessarily all touched cache lines. Native cache-line/page geometry and per-level metadata are retained without asserting a cache-level cause.

Compare tile8/scalar within each placement, padded/dense within each kernel, and predecoded's duplicated controls. Report both clocks, I/m, C/m, C/I, P-subset shares, kernel shares and counted-cycle/CPU-time rates, all four individual measured rounds and all losses. Do not subtract arm timings to estimate additive map/RMW latency: changing the dependency graph changes overlap, instructions and potential cache state. A speed difference is not a pure TLB result or proof of a specific cache level, and cannot certify a whole-solver improvement.

V6 snapshots enclose the existing UTC/CPU/CLOCK_MONOTONIC_RAW boundary and include clock overhead. The unchanged continuous-clock guard supplies a shared 7200-second campaign budget, 300-second child deadline and 12-GiB sampled RSS cap. Timing acceptance is not quietness, frequency or affinity certification. Largest persistent payload remains two Edge vectors (1 GiB at hierarchy 1M), 64 MiB backing map plus small component/degree arrays; no third Edge/predecoded vector is allocated. Extraction temporaries/allocator retention are additional and bounded by the existing cap.

## Root-only finite build and checks

Create `.build/contraction-dependency-replay`, then use the same SDK/toolchains as the previous replay:

```sh
/usr/bin/arch -arm64 /usr/bin/clang++ -std=c++17 -O3 -march=native -Wall -Wextra -UNDEBUG -isysroot /Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk -L/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk/usr/lib benchmark/contraction_dependency_replay/main.cpp benchmark/contraction_dependency_replay/kernels.cpp benchmark/contraction_address_replay/kernel.cpp -o .build/contraction-dependency-replay/native
/usr/bin/arch -arm64 /opt/homebrew/opt/llvm/bin/clang++ --driver-mode=g++ -std=c++17 -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer -UNDEBUG -isysroot /Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk -L/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk/usr/lib benchmark/contraction_dependency_replay/main.cpp benchmark/contraction_dependency_replay/kernels.cpp benchmark/contraction_address_replay/kernel.cpp -o .build/contraction-dependency-replay/sanitizer
```

Both binaries' `--self-test` should print exactly:
`PASS contraction_dependency_replay cases=23 terminal_cases=3 kernel_calls=325 negative_cases=10`

These are prepared counts, not executed results. The original twelve fixtures retain signed weights, loops, isolates, parallel edges and zero-crossing/terminal cases. Eleven extra edge counts 2/3/7/8/9/15/16/17/31/32/33 exercise tile boundaries and repeated component updates. Every eligible fixture runs four arms at strides 1/16/16/1; four zero-edge entry calls and one negative-setup call are included in 325. Ten corruption/domain checks cover degrees, returns, map/edge data, stride, IDs/endpoints, predecoded records and map-only checksum. No live test or compiler has been invoked by the source author.

Before timing, root inspects actual scalar/map/tile/predecoded entries: retained two map gathers in mapped arms; no map dereference in predecoded; actual tile ordering/frame/spills; observed crossing/update behavior; no optimized-away scan. Scalar source is byte-identical to the old kernel, but linker layout need not be identical. Keep source change and execution-state claims separate.

`make_recipe.py --binary-sha256 SHA --order forward --output /ABSOLUTE/FRESH/recipe.json` binds the exact reviewed binary and sources without launching. Use `/usr/local/opt/python@3.14/bin/python3.14` and the unchanged `benchmark/continuous_clock_guard/guarded_recipe.py` entrypoint. The template remains unreleased until root supplies the actual binary hash. Reverse order is selected before a separate campaign; old recipes/results remain immutable.
