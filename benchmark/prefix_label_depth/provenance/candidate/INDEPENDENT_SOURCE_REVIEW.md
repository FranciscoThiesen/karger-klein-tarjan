# Independent prefix-label source and oracle review

Source-review verdict: PASS for the bound sources below. No experiment module was imported, no C++ was compiled or executed, and no performance result is implied. Only source reads, tiny independent fixture-count arithmetic and file hashing were performed. The parent is the composed/depth revision `92ff6eb3e4cc33e1d082f0b05f1985465314aa23`; this candidate is a sibling of boundary minima.

The contained aligned dyadic interval proof applies directly to the header's remainder-based alignment and exact-width child codes. Positive descendant-leaf weights make `weight == total` identify a unary parent. Prefix-free sibling codes ensure that the first differing bit precedes completion of either divergent edge. The intersection of both boundary masks caps zero-padded ancestor/self cases, so the rank decoder returns original-tree LCA depth, including root and all-zero paths. The independently reviewed proof is preserved in `proof/INDEPENDENT_REVIEW.md`.

The zero-XOR branch avoids zero CLZ, first-bit differences avoid shift64, and append checks overflow before subtraction-dependent shifts or length addition. Exactly64 bits is supported. Sentinel65 propagates to every overflow descendant; later branches are still visited and the whole helper falls back. Valid-tree weights and offsets fit the represented integer domain. Invalid graphs and larger signed Euler sizes do not gain new support. The two recursive traversals preserve the inherited tree/stack assumptions but can have different frame sizes.

The full unchanged depth helper is constructed first. Each new traversal enters every vertex exactly once, including overflow cases. Two initialized label scalars and one scratch scalar give exactly `+3V initialized_slots`; the two node passes give exactly `+2V lca_block_scan_visits`. The other63 work fields remain unchanged, and either query mode charges one `lca_queries`. There are two sequential `lca_build` phase entries per helper, not one; future phase gates must retain this distinction. Persistent label payload is16V bytes and scratch adds8V during construction; unchanged reference storage remains live. No table-elision or memory-peak claim is implied.

Both verifier overload instantiations use the shared opt-in member/constructor dispatch. The flag requires depth and compressed queries and belongs on the verifier TU. Before/after depth, work and phase headers are byte-identical. The original valid-input FBT starts with precisely the component's original vertices as leaves and only adds fresh parents. Forest partitioning, contraction and sampling cannot increase a component's original vertex count beyond input n. Each successful helper subsequently runs compressed `compute_answer()`, which records the complete tree height in `path_max_height`. Thus `ceil_log2(input_n)+2*path_max_height <= 64` is a sound sufficient condition for every helper in a complete successful row; it is not a measured maximum-label-width or fallback counter.

The focused TU isolates frozen-reference, after-reference and candidate definitions without linking verifier objects. Its expected answers use independent parent walking. The separate string oracle uses fixture-parent leaf accumulation, division/incremental alignment, exact strings/boundaries, and pairwise sibling prefix checks. It checks every eligible record as well as whole-tree eligibility and capped maximum width. Directed and undirected adjacency, reversed/rotated child order, relabelled roots, arbitrary/internal/root/self pairs, widths63/64/65, late overflow and depth2047 are present.

The hand tree's4/1/3 children produce00,100,101, and A's2/2 children extend to0000,0010. Its literal word/mask assertions agree with these strings and include a common prefix ending inside divergent edge codes. All-zero ancestor paths are independently tested for every pair of lengths0..64.

Independent count arithmetic gives `27*6*3 + 6*3 = 504` trees and `6,276,084` query pairs per policy. Scalars give `9+64*3 = 201` width checks,66 masks,`7*6*2 = 84` append cases, and `65*65+64 = 4,289` rank queries. These are source-derived planned counts, not executed coverage. The extra allocations, recursive passes and fallback branch may outweigh query savings. Native/ASan correctness, both public overloads, full-solver work joins, compiler prerequisite rejection, actual dispatch/codegen and balanced timings remain mandatory and pending.

## Bound sources

- `DESIGN.md`: `851718f43c638855939b781fc4f1d5d019e2203b97016e1421aeaa20238d2e65`
- `prefix_label_depth_test.cpp`: `a1ecb97ebadb0bf148cf8527a487590c8a1cf98f394b253849616fb010b3eb22`
- `after/verifier/experimental_prefix_label_depth.hpp`: `e7a8d6db14a513b7760263d972fa89e98c3dd3cc53217f6d1c8846860b5955ed`
- `after/verifier/verifier_v2.cpp`: `a0c400e450c440cc88e519640b1ab028f5dcdaff0502de938ce2ab77c68e9eb6`
- `before/verifier/verifier_v2.cpp`: `368e57ad31d34599aed621c4e08e8cf3a6d95449eb438dffdf488d08df6f8be4`
- `before/verifier/experimental_depth_queries.hpp`: `20c7db6642329d3911c29fcf976478f39712a0b5d986ba6dac03ccf304fa1fd8`
- `after/verifier/experimental_depth_queries.hpp`: `20c7db6642329d3911c29fcf976478f39712a0b5d986ba6dac03ccf304fa1fd8`
- `before/common/work_stats.hpp`: `85f6aca4f517cccef93a01c22005808834e66dbbc6b9dba448bb6b7b4574c1d0`
- `after/common/work_stats.hpp`: `85f6aca4f517cccef93a01c22005808834e66dbbc6b9dba448bb6b7b4574c1d0`
- `before/common/phase_stats.hpp`: `1c4775ee6a650fbdafdc4d56e2feb2d0cefd3deab8cd94563c082ff718f0943a`
- `after/common/phase_stats.hpp`: `1c4775ee6a650fbdafdc4d56e2feb2d0cefd3deab8cd94563c082ff718f0943a`
