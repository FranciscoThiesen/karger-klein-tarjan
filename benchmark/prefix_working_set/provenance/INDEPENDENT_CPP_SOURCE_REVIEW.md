# Independent C++ source review: prefix working set

**SOURCE PASS.** No imports, compilation, tests, disassembly, timing or rendering
were performed. This review covers only `diagnostic.cpp`, `query_loop.cpp` and
`query_loop.hpp`, against the prospectus and the actual production prefix
header. It does not substitute for the separate runner/parser review or the
required emitted-code and native/sanitizer gates.

## Geometry and input identity

The bounds at diagnostic lines 95–112 keep H in [2,22], Q in [256,2^20] and
W<=2^(H-2). Thus all shifts and signed vertex conversions fit their domains.
The directed heap tree at lines 114–119 is a valid complete binary tree.
For H=22, n=8,388,607 and the Euler length is16,777,213. The inspected encoder
uses two bits per non-bottom binary edge and one bit at the bottom, yielding
2H-1=43 bits. Actual eligibility and maximum length are checked before timing.

Lines 54–72 use disjoint first/second-quarter leaf windows. Both endpoints are
under the root's left child, while their next edges differ, so their LCA is
depth1. The highest differing code bit is61: `difference>>61 == 1` proves
nonzero XOR and exactly two leading common bits. The boundary intersection
restricted to these two bits is exactly bit62. Every generated pair also calls
the production method outside timing and requires answer1. The independent
geometry argument supplies the expected answer; a checksum alone is not used
as the correctness oracle.

SplitMix64 consumes exactly two words per pair and resets to the same seed for
every condition; only the mask changes. The endpoint digest serializes both
uint32 values in explicit little-endian byte order. No PRNG or masking is in
the measured wrapper. A target W64 and its anchor therefore have identical
ordered streams, not merely the same distribution.

## Fixed objects, coverage and measurement

The graph, actual helper including its legacy depth RMQ, pair vector and
maximum-width byte bitmap remain alive throughout the curve. Their construction
precedes the width loop. The pair buffer is8MiB and the bitmap2MiB in the full
declaration. No per-condition allocation appears in the three reviewed files;
only the relevant bitmap prefix and existing pair elements are overwritten.

The coverage scan visits unique records in increasing vertex/address order
across two non-overlapping windows. Counting all virtual line/page units from
record start through end and remembering the last unit therefore deduplicates
both adjacent records and a shared unit spanning the window boundary correctly.
Both uint64 fields are included, including a possible granule straddle. Native
line/page sizes are validated positive powers of two. The Darwin scalar-width
handling relies on the runner's declared little-endian arm64 domain, as stated.

Addressable payload32W and actual touched payload16*unique are distinct fields.
The full label allocation remains16n=134,217,712 bytes. These are logical/requested
address counts, not measured misses, resident bytes, or a peak working set.
The fixed sequential endpoint stream and setup/validation history can still
affect locality; the protocol correctly does not claim to isolate a cache level.

Lines 126–155 retain all target/anchor conditions and every warmup/timed call.
For15 widths, two conditions and four calls there are120 rows per process,
hence480 rows for the four declared seed/order processes. Reversing15 positions
preserves parity; rotations0..3 give each width two target-first and two
anchor-first processes. `CLOCK_MONOTONIC` brackets only the wrapper call;
process CPU also includes the two wall-clock reads. All sums and positive
durations are checked with throwing `require`, then serialized outside timing.

## Real query loop and remaining evidence

The separate-TU noinline wrapper receives runtime helper, pair pointer and
count, calls the actual inline `query_depth` once per pair, and accumulates
uint64 answers. Both TUs reject NDEBUG and work/phase instrumentation. The
eight-byte endpoint layout is asserted, and the production header asserts its
16-byte label/int domains. With the required no-LTO build, the caller cannot
communicate its constant expected answer to this loop through whole-program
specialization. Actual compiler behavior still requires the planned inspection:
endpoint reads, both label records, guards or valid hoisting, XOR/prefix/popcount,
checksum, and the common wrapper call must remain. No performance conclusion
is available from this source review.

## Exact source bindings

| File | SHA-256 |
|---|---|
| diagnostic.cpp | 96f802426725fe088be0975be68d919df46a1c064d585cf6a3b971e50e131044 |
| query_loop.cpp | 5e4e28e2f18f99fd39230d6fcff048ff2951fa3cf63ed9021dd1b074c4ccc940 |
| query_loop.hpp | 62c57fd638f1ade2c52391582e7e39aa4bdf94274e8b2aed5d2504b99e3227c4 |
| /tmp/kkt-prefix-working-set-prospectus.md | 36b1ba5a13d4f890feac61dc42dc6b31f1b2af1e116d56ae2c713c95a90ec995 |
| verifier/experimental_prefix_label_depth.hpp in prefix worktree | e7a8d6db14a513b7760263d972fa89e98c3dd3cc53217f6d1c8846860b5955ed |

The three operational sources were left unchanged.

