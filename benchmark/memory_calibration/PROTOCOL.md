# Fixed-load memory calibration

This standalone diagnostic changes target-array size while keeping the emitted kernel and the number of target loads fixed. It does not modify KKT or identify a cache level from timing alone. Root owns compilation, self-tests, disassembly inspection and all launches. The five C++ source files are frozen in `SOURCE_BINDINGS.json`.

## Work and storage

The native campaign has 30 fresh children: all 15 powers of two from 4 KiB through 64 MiB, with permutation seeds 19000013 and 19000043. `SCHEDULE.json` fixes the first seed's randomized size order and the exact reverse order for the second seed. These are permutation seeds, not graph fixtures. Every call performs **2^24 = 16,777,216 target loads**. The CLI can accept a larger common count, but this campaign never changes the count by size. Measurement counts must cover an integral number of full cycles.

Each child allocates one aligned `uint32_t next[n]` target and one equally sized `order[n]` array, where n=W/4. Fisher–Yates generation constructs a single randomized cycle. Before observations, an independent bitmap checks that the order is a permutation, that every successor agrees with it, and that following successors visits every vertex once before closing. Setup and validation are outside all clock/counter intervals. The permutation-derived checksum and terminal-head oracle covers partial and multiple cycles in the tiny self-test.

| Kernel | Target loads | Timed active arrays | Dependency |
|---|---:|---:|---|
| `chase1` | L | W bytes | One next address depends on the previous target value |
| `chase8` | L total | W bytes | Eight chains, starting n/8 positions apart in the same cycle |
| `indexed8` | L | W target + W index | Eight target loads obtained from a sequential index stream; also L index loads |
| `scan8` | L | W bytes | Eight sequential target loads per iteration |

At the largest size, each chase8 lane visits n/8 successive positions, so the eight lanes together cover the entire target. At smaller sizes they cover it repeatedly. This is equal total target footprint, not eight separate W-byte arrays. Both arrays exist in every child, but the index array is read inside timing only by `indexed8`. Thus indexed-gather comparisons include extra loads and active storage. Cross-kernel comparisons also change dependencies and instruction overhead; they are not pure latency-only experiments.

The largest explicit owned-array peak is **130 MiB**: two 64 MiB arrays plus a 2 MiB bitmap. The bitmap is destroyed before measurement; normal allocator/runtime/observer memory is additional. Native measurement children have a 256 MiB RSS cap and a 300-second continuous deadline. The shared campaign cap is 7,200 continuous seconds. Sanitizer validation uses only the small self-test, not the measurement campaign.

## Observation and schedule

Each child emits one metadata row and 20 call rows: four warmups followed by four measured rounds of four kernels. Measured rounds rotate the kernel order so every kernel occupies each ordinal position once. The complete campaign therefore has **30 metadata rows, 600 kernel rows, 120 warmups and 480 measured rows**. Retain all rows, including warmups and failed/rejected children; do not replace or silently drop a size, seed or call.

Before every call, the same untimed setup reads the complete index array and then the complete target array. This explicitly prepares/warm-touches both allocations. It neither flushes caches nor establishes equal residency across working-set sizes. The final target touch is common to all kernels. Oracle comparison, array fingerprint, JSON formatting, and result destruction are outside the observation interval.

The reused, byte-identical V6 observer encloses the UTC/CPU/continuous-clock boundary. The timed kernel itself is between two `CLOCK_MONOTONIC_RAW` reads. CPU uses `CLOCK_PROCESS_CPUTIME_ID`; UTC is contextual. V6 user/system times are raw Mach ticks, with timebase retained. Instructions/cycles and P subsets are task counters; the V6 envelope includes the intervening clock calls and is slightly wider than kernel wall/CPU timing. No overhead subtraction is applied. PID/task identity, monotonic fields, positive instruction/cycle deltas and P-subset bounds are checked. Zero P or kernel deltas are permitted.

Runtime metadata requires native arm64, `sysctl.proc_translated == 0`, page size from both `getpagesize()` and `hw.pagesize`, cache line size, and each performance level's name/L1D/L2/CPUs-per-L2. Missing or inconsistent required metadata rejects the child. The program does not infer Performance-core capacity from generic L1/L2 fields or hardcode observed capacities. Shared L2 sizes are contextual, not exclusive capacity guarantees. Core mix, translation, TLB effects, host activity and clock-rate changes remain interpretation constraints.

For analysis, use target loads as the denominator. Report CPU/wall ns/load, instructions/load, cycles/load and coherent sumC/sumI, plus P and system shares. Indexed load count and active index bytes remain separate. Logical target bytes divided by time are not measured DRAM bandwidth. Changes near reported capacities are observations, not proof of L1/L2/DRAM causality. Two seeds and four within-process rounds are not independent machine replicates or a basis for a fitted asymptotic class.

## Root launch

`HELD_RECIPE.json` contains the exact finite command list and source/guard hashes, with only the native binary digest null. `make_recipe.py` checks the frozen source and guard files, verifies the supplied native digest, writes a new released recipe exclusively, and launches nothing. The held template remains unchanged.

```sh
/usr/local/opt/python@3.14/bin/python3.14 /Users/random_person/Desktop/kkt-fused-boruvka-rounds/benchmark/memory_calibration/make_recipe.py --binary-sha256 NATIVE_SHA256 --output /ABSOLUTE/FRESH/memory-recipe.json
/usr/local/opt/python@3.14/bin/python3.14 /Users/random_person/Desktop/kkt-fused-boruvka-rounds/benchmark/continuous_clock_guard/guarded_recipe.py --recipe /ABSOLUTE/FRESH/memory-recipe.json --recipe-sha256 RECIPE_SHA256 --output /ABSOLUTE/FRESH/memory-capture
```

Use the existing continuous guard without modifying historical controllers. It shares a continuous campaign clock, rejects detected suspension/clock ambiguity and checks owned process deadlines/resources. Detection and cleanup can only occur after wake. Its acceptance is not a quiet-host, fixed-frequency or thermal-safety certificate. No power, QoS, affinity or thermal-control changes are part of this diagnostic.

The tiny `--self-test` marker is `PASS memory_calibration cases=60 kernel_calls=240 negative_cases=8`. Root reports both native and ASan/UBSan builds passed this marker, and reviewed retained target loads/dependencies in actual disassembly; those actual receipts are separate from this source protocol. Root retained an initial sanitizer driver/link failure and a successful retry using `--driver-mode=g++`, with the same frozen C++ sources. No compilation, test, native execution or capture was performed by this package's source author.
