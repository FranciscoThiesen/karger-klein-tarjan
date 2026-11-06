# Native kernel review before timing

Binary SHA256: `0741032b0d012672bb644452c994e0e43d45aa909faa1a71258687a07ff46630`.

The native build uses Apple Clang 15, O3, assertions enabled and no LTO. The retained kernel-only disassembly shows:

- `map_checksum` at `0x100011890`: the four-edge loop at `0x1000118e4` through `0x10001193c` performs eight indexed `ldr w*, [x2, x*, lsl #2]` map loads, with eight scalar partial sums. There is no crossing test or degree update. Original and packed placements call this exact function pointer.
- `stream_checksum` at `0x1000114a4`: the four-edge loop at `0x1000114e0` through `0x100011508` reads sequential endpoint pairs into four SIMD accumulators. It never dereferences the map pointer x2 or degree pointer x3. Both placement labels call this same function on identical decoded edge bytes.

Both functions retain the same unsigned sum/checksum semantics, but their instruction mixes differ. Only within-kernel placement comparisons hold emitted code constant. Cross-kernel subtraction is not a latency decomposition. Exact addresses are specific to this binary; the recipe checks its digest before each launched child.

Native and ASan/UBSan self-tests passed; stdout/stderr and compiler identities are adjacent. No timing was run by this source review.
