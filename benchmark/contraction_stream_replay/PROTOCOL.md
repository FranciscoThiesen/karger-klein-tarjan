# Mapped gather versus sequential component stream

This standalone control asks whether CPU/cycle cost per edge grows when the same checksum scans predecoded components sequentially, with no component-map dereference. It is not a production optimization, a complete contraction, or an additive estimate of map latency. All currently frozen dependency/address replay files remain unchanged.

The two timed arms use the same 16-byte Edge array, original record order and component values:

| Arm | Timed inputs and work |
|---|---|
| `map_only` | Exact existing `contraction_dependency::map_checksum`, compiled from unchanged `../contraction_dependency_replay/kernels.cpp`: two encoded vertex endpoints, two dependent map loads, two unsigned sums per edge, one final mix. |
| `stream` | New `stream_checksum`: two predecoded component endpoints, the same two unsigned sums and final mix; no map load, crossing branch or degree update. |

Only the two endpoint expressions differ in the accumulation bodies. This does not guarantee the same emitted instructions: the stream can vectorize while indirect gathers may be unrolled differently. Root must inspect actual entries and retain I/edge along with cycles and both clocks. The existing mapped kernel is source-identical, but layout/setup and invocation schedule differ across campaigns; do not pool old timings or multiply separate-run ratios.

## Shared extraction, setup and oracles

Reuse the exact frozen `contraction_dependency_replay/replay.hpp` and its `contraction_address_replay/trace.hpp` dependency. The original selected031 helper and fixture generators are unchanged. Production selected IDs reconstruct the first/root component map by DSU; the independent complete ordered compact quotient check retains endpoints, costs, IDs, max metadata and input immutability. Only actual first/root degree-pass inputs (raw components >1) are eligible. The expanded matrix has42 fixtures: three families × all seven dyadic n=16K/32K/64K/128K/256K/512K/1M × seeds19000013/19000043; m=32n for hierarchy/shuffled and16n for random. The original18 inputs are an exact subset; the24 new intermediate-size traces receive the same standalone production/DSU/ordered-quotient oracles.

Both arms keep one editable Edge buffer, one16*n-int map backing and the same zeroed degree buffer at fixed addresses. Both arm Specs set checksum=true; `Replay.prepare` receives decoded=false for map-only and true for stream. It writes the selected map layout, reads original component endpoints and checks both sums for every arm, encodes into the same Edge storage, and zeros degrees. Original edges remain immutable. No setup, allocation, graph pass or validation occurs inside the observation.

Dense/padded encodes map at v/16v. For stream these are explicitly **duplicated semantic controls**: timed code reads neither prepared map layout; its decoded Edge sequence is byte-identical in both modes. Setup history still differs. Map-only's aggregate checksum is not a collision-free per-load proof: it is observable and independently computed from the immutable trace, while full map/edge and exact-zero degree checks occur after every call. Actual codegen must retain both mapped gathers and the sequential scan. All sums/mixing use defined unsigned arithmetic.

Warmup is map-only then stream, each dense/padded. Four measured rounds use kernel order map/stream, stream/map, stream/map, map/stream (ABBA); placement order is dense/padded, padded/dense, dense/padded, padded/dense. Each arm therefore appears in both kernel positions with each placement order once. Twenty calls per child produce840 total,168 warmups and672 measured. SCHEDULE.json freezes a new21-case first-seed shuffle (tag contraction_stream_7sizes_v1, seed20261101), mirrored for the second seed; an optional second campaign reverses all42 commands and stays separate. No trimming or replacement.

Report m natural visits,2m checksum accumulations and zero crossing tests/degree updates for both arms. Map-only has2m logical map loads; stream has0. The source retains encoded map and degree allocation span fields, with `timed_map_reads_present=false`/`decoded_semantic_control=true` on stream; these are prepared footprints, not measured transfers. Native128B lines/16KiB pages and per-level geometry are recorded. Existing V6/UTC/CPU/continuous boundaries and300-second/12GiB child/7200-second campaign limits remain. The original18-case subset must join the closed eighteen-input fingerprint ledger. The24 newly added size/seed/family traces have no historical fingerprint claim; their standalone native oracles are retained. Inputs at powers of two from16K through1M are admitted, with the same upper bounds and no extra arm. No more than the existing two Edge arrays and64MiB largest backing are live persistently; no third predecoded array.

Interpret separately: map padded/dense sensitivity, stream's duplicated placement control, stream cost growth with n, and stream/map ratios at each fixed input/placement. Retain coherent four-call totals and every individual round, warmups, both clocks, P/kernel shares, counted-rate context and failures. Do not subtract stream time from map time as an additive latency estimate. Different instruction scheduling, vectorization, overlap and setup effects prevent a unique cache/TLB cause or direct whole-solver prediction.

## Root-only build, source checks and recipe

Four translation units are linked: the new driver/stream kernel plus the unchanged dependency-kernel TU and original scalar TU. The latter resolves shared inline Spec references; only the two declared arms are called by this driver. No LTO or production objects are needed. Create `.build/contraction-stream-replay` and use:

```sh
/usr/bin/arch -arm64 /usr/bin/clang++ -std=c++17 -O3 -march=native -Wall -Wextra -UNDEBUG -isysroot /Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk -L/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk/usr/lib benchmark/contraction_stream_replay/main.cpp benchmark/contraction_stream_replay/stream.cpp benchmark/contraction_dependency_replay/kernels.cpp benchmark/contraction_address_replay/kernel.cpp -o .build/contraction-stream-replay/native
/usr/bin/arch -arm64 /opt/homebrew/opt/llvm/bin/clang++ --driver-mode=g++ -std=c++17 -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer -UNDEBUG -isysroot /Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk -L/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk/usr/lib benchmark/contraction_stream_replay/main.cpp benchmark/contraction_stream_replay/stream.cpp benchmark/contraction_dependency_replay/kernels.cpp benchmark/contraction_address_replay/kernel.cpp -o .build/contraction-stream-replay/sanitizer
```

Both `--self-test` runs should produce:
`PASS contraction_stream_replay cases=23 terminal_cases=3 kernel_calls=163 negative_cases=10`

Prepared counts:20 eligible fixtures ×2 arms ×4 alternating layouts =160 calls, plus2 empty entry calls and1 negative-setup call. The original12 fixtures and11 tile-boundary-sized fixtures are retained; although stream has no tile, they cover tiny/empty/parallel/signed/isolate/loop inputs. Ten negatives cover degree mutation, checksum return, map, cost, mapped endpoint, stride, duplicate ID, invalid endpoint, decoded endpoint and ID mutation. Tests are prepared, not executed by this source author.

`make_recipe.py --binary-sha256 SHA --order forward --output /ABSOLUTE/FRESH/recipe.json` only binds the reviewed binary and exact sources. Use canonical `/usr/local/opt/python@3.14/bin/python3.14`; root launches through the unchanged continuous guard. The pending template has exactly one null binary pin. Native self-tests and emitted-code review precede any measurement release. The entire unexecuted18-input package, including its independent review, is preserved byte-exact in preparation18/ before this expansion. Its review covers those historical bytes; a separate42-matrix review binds the new CLI/schedule. No observations were discarded, and no current capture output was read while preparing this package.
