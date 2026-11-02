# Root emitted-code review

Reviewed native binary `78fd2cb0eaa40fae3a5d780f8cc2d99dd4be10cd912fce7c8fd8c6d8ce6461ee`, built with Apple Clang 15 at O3, assertions on. Both native and ASan/UBSan self-tests passed 23 fixtures, three terminal cases, 163 calls and ten rejection checks. All three check children exited successfully with continuous guard acceptance.

`stream_checksum` at 0x100011654 has no stack frame. Its four-edge body (0x100011690–0x1000116b8) loads the endpoint pairs sequentially into four SIMD registers, accumulates unsigned widened values in four vector accumulators, then reduces them. Neither map argument x2 nor degree argument x3 is dereferenced. Remainders and the final checksum mix remain.

`map_checksum` at 0x100011a40 uses a 16-byte save area and a four-edge body (0x100011a94–0x100011aec) with eight actual indexed map loads and eight scalar partial sums. It is the existing source-identical kernel; no crossing branch or degree update occurs.

This confirms the intended intervention, but the compiler also changes instruction count and vectorization. Compare each arm's size trend and retain instructions, cycles and clocks. Do not subtract the two times as a standalone map latency, or interpret their ratio as a production speedup. Predecoding and setup remain outside timing. Full disassembly and raw self-test output are adjacent.
