# Fixed active lines, changed page span

This control calls the **unchanged `memory_calibration::chase1`** from `../memory_calibration/kernels.cpp`. Both modes use the same function address and one shared 128 MiB, 64 KiB-aligned backing allocation per child. No new production code or power/QoS/affinity changes are involved. This changes page distribution, cache indexing and potential prefetch behavior; it is **not a pure TLB identification experiment**.

The logical cycle has K=128,512,2048,8192 vertices. Native runtime geometry must report 128-byte cache lines, 16 KiB pages, arm64 and no translation. Performance-level cache capacities/sharing are recorded; generic cache capacities are not substituted.

| Placement | Byte address of logical vertex i | Distinct active lines | Distinct active pages |
|---|---|---:|---:|
| Dense | 128*i | K | K/128 |
| Sparse | 16384*i + 128*((17*i) mod128) | K | K |

Each mode reads one uint32 word per selected line. The active cache-line bytes are therefore equal (16 KiB,64 KiB,256 KiB,1 MiB), while sparse placement spans approximately 2,8,32,128 MiB. Sparse offsets cycle through all 128 line positions within a page, rather than always selecting one page offset. The entire 128 MiB allocation is initialized outside observations for every K. This fixes allocated/touched backing size, not cache residency, physical page assignment, page coloring or exclusive hardware resources.

The mode address sets overlap, so **only the selected cycle is encoded before each call**. Its K links map the same seeded logical permutation into the selected physical addresses. An independent inverse mapping and visited-vertex oracle checks the complete cycle. A K-step chase then warm-touches one full cycle and validates its checksum outside all observation boundaries. Other mode links left in unused locations are never assumed live. The timed call performs exactly **2^24 loads**, with no allocation, encoding, permutation generation or validation inside timing. Every mode covers its full active set an integral number of times. Physical-index checksums differ between modes by design; each is checked against an independent logical-permutation/mapping oracle, as is the terminal head. After timing, the active links and logical permutation are revalidated. There is no per-call full-backing fingerprint.

Each child emits one metadata row and ten call rows: one recorded warmup per mode, then four measured rounds per mode. Warmup is dense/sparse; measured orders are dense/sparse, sparse/dense, dense/sparse, sparse/dense. Within each round both calls receive their own re-encode, validation and complete-cycle warm touch. Seed19000013 uses the fixed randomized K order in `SCHEDULE.json`; seed19000043 reverses it. Eight children yield eight metadata rows,80 call rows,16 warmups and64 measured calls. Retain every row and failure; do not pool seeds or silently remove slow calls.

The byte-identical V6 observer encloses the same UTC/CPU/continuous-clock boundary used in memory calibration. `CLOCK_MONOTONIC_RAW` supplies kernel wall time; task CPU time is a separate clock; raw V6 task instructions/cycles/P subsets and Mach timebase are retained. These are task-wide counter totals with a slightly wider envelope, not kernel-only retired counts or direct physical-frequency measurements. Report CPU/wall/load, I/load,C/load,C/I,P and system-time shares, and dense/sparse paired ratios for every K/seed. Changes in physical index values do not change the timed source instruction schedule, but actual emitted code and counter counts still require inspection. A cost difference at equal active line count challenges an active-byte-capacity-only explanation; it does not establish one hardware cause or explain KKT by itself.

The fixed native recipe allows300 continuous seconds and256 MiB sampled RSS per child,3,600 continuous seconds for the campaign. Explicit allocation is128 MiB plus at most32 KiB for the logical order and small oracle metadata. The existing continuous guard owns lifecycle and sleep rejection. It does not certify host quietness or fixed frequency.

Root may compile the new main alongside the **unchanged** kernel TU (no LTO):

```sh
/usr/bin/arch -arm64 /usr/bin/clang++ -std=c++17 -O3 -march=native -Wall -Wextra -UNDEBUG -isysroot /Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk -L/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk/usr/lib benchmark/page_span_calibration/main.cpp benchmark/memory_calibration/kernels.cpp -o .build/page-span-calibration/native
/usr/bin/arch -arm64 /opt/homebrew/opt/llvm/bin/clang++ --driver-mode=g++ -std=c++17 -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer -UNDEBUG -isysroot /Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk -L/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk/usr/lib benchmark/page_span_calibration/main.cpp benchmark/memory_calibration/kernels.cpp -o .build/page-span-calibration/sanitizer
```

The small `--self-test` uses at most2 MiB backing, tests dense→sparse→dense→sparse reuse over three cycle lengths and three seeds, partial/full/multiple-cycle checksums/tails, inverse mapping and eight corruption/rejection cases. Expected marker: `PASS page_span_calibration cases=36 kernel_calls=144 negative_cases=8`. Source preparation has not compiled or executed it.

After root reviews actual code/self-tests, `make_recipe.py --binary-sha256 SHA --output /ABSOLUTE/FRESH/recipe.json` verifies the binary and frozen inputs, writes a new released recipe and launches nothing. Run it with `/usr/local/opt/python@3.14/bin/python3.14`, then use the unchanged `../continuous_clock_guard/guarded_recipe.py --recipe ... --recipe-sha256 ... --output ...`. `HELD_RECIPE.json` remains unreleased and unchanged. No extra controller or inherited benchmark execution chain is introduced.
