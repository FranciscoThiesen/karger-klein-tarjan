# Next representation candidate: colocate request masks and checked depths

Source-only proposal, 2026-10-16. No implementation, native job or performance
claim. This is separate from the prepared flat depth sparse-table candidate.

## Why this target

After packed minima, the six largest diagnostic inputs spend 24.1–31.1% of
their time gathering queries and 13.4–15.7% scattering heavy-edge decisions.
These are whole-phase shares, not the time attributable to one metadata load.
Query gathering includes both LCA and request registration. The proposed
change targets the latter plus the shared lookup metadata used by scattering.

In `compressed_tree_path_maxima`, three independent arrays currently hold
depths, requested-depth masks and answer offsets. Assertions are enabled in
the actual O3 configuration. Therefore `add_request_depth(lower, d)` performs
a random read of `depth_[lower]` for its proper-ancestor check, then a random
read/modify/write of `requested_[lower]`. `lookup_depth` reads depth and mask,
the adjacent start/end offsets, and then the dependent answer value.

## Concrete first candidate

Replace only the separate depth and requested-mask arrays with an array of
eight-byte records:

```cpp
struct RequestState {
    std::uint32_t requested = 0;
    int depth = 0;
};
```

Keep `offsets_` as the existing `vector<size_t>` with n+1 entries. Keep all
other arrays, tree traversals, request order, prefix offsets, answer layout,
bit arithmetic and phase boundaries unchanged. Use the same signed `int`
depth domain, with no narrowing or fixed-depth specialization.

In the depth API, a checked lower index selects one record. The existing
proper-ancestor assertion reads its depth, and the existing mask operation
reads/writes its requested field. Lookup retains the requested-bit assertion
inside `rank`, the same popcount expression, and the existing next-offset
bound check. The ID API must retain its checked upper and lower indices and
its same depth comparisons as well.

This preserves checks instead of removing them to make a benchmark faster.
It creates no new search or traversal. Every actual request, duplicate
coalescing decision, computed answer and returned heavy mark stays identical.

## Loads and storage

| Operation | Current representation | Proposed representation |
|---|---|---|
| Register one depth request | Checked depth in one array; mask OR in another | Depth and mask in the same 8-byte record |
| Look up one depth request | Depth, mask, two neighboring offsets, dependent value | Same fields; depth and mask colocated, offsets unchanged |
| Set tree depths | Write one 4-byte-stride array | Write depth field at 8-byte stride |
| Read masks during propagation | Read one 4-byte-stride array | Read mask field at 8-byte stride |

Depth-plus-mask payload remains 8n bytes. With offsets it remains 16n+8 bytes
on the tested 32-bit-int, 64-bit-size_t ABI. There is one fewer vector allocation
and header, without an increased array payload. Explicitly count both
initialized scalar fields of each record, so the existing initialization
charge remains `4*n + 1`, including propagated state and offsets. All 65
logical work fields should remain exactly equal; physical allocations differ
and must not be mislabeled as identical memory behavior.

The useful prospect is fewer independently scattered metadata locations per
endpoint, especially the depth read that assertions make real. It does not
remove the rank-to-value dependency or the LCA data structure's pointer
chains. Whether emitted code uses one wide load, two narrow loads or paired
instructions requires code inspection; source layout alone guarantees none
of those choices.

The main risk is that mask-only and depth-only passes now stride eight rather
than four bytes. Depth setup and mask propagation can get worse even as the
edge-heavy phases get better. The unchanged total footprint does not guarantee
unchanged cache behavior. Another risk is that the existing independent loads
already overlap effectively, leaving little measurable gain.

## Why not pack all metadata immediately?

A record containing `size_t begin`, `uint32_t requested`, and `int depth` can
occupy 16 bytes on this ABI. With n+1 records to retain the next-offset check,
its payload is 16n+16 versus the current combined 16n+8; the dummy record adds
two unused initialized fields. That is a possible later representation, not
an inherent four-byte-per-vertex penalty. By contrast, packing only offset
and mask into a padded 16-byte record while leaving depth separate would add
4n payload bytes.

Even the compact all-three-field record makes query gathering traverse a
16n-byte metadata span although gathering does not use offsets. Its start/end
offsets also become sixteen bytes apart instead of eight. Its changed prefix
storage and dummy-field initialization require additional accounting. Start
with the eight-byte record to test colocation of the two fields already
accessed together, without bundling the offset layout intervention.

## Why not a dense leaf-by-depth answer table?

Direct indexing could replace `offset + popcount` by `lower*stride + depth`.
It does not remove all mask accesses while retaining the original assertion
that the queried bit was actually requested. Correct checked lookup still
needs request/depth validity; replacing it by an unchecked dense read would
change the domain contract.

If the stride is tree height h and every answer slot is initialized, setup
does Theta(n*h) work and reserves Theta(n*h) memory, including unrequested
entries. Since h can grow logarithmically, that adds the very size-dependent
factor this investigation is trying to remove. Restricting the allocation to
leaves or using each leaf's depth does not remove that worst case.

A fixed stride of 32 is a different tradeoff. Under this implementation's
bounded signed-mask domain, it is constant-factor linear, but reserves up to
128 bytes per vertex for answers alone. A fixed small cap plus compressed
fallback can also retain a linear bound; it creates an additional policy and
may leave the large instances on the original path. The word-size/domain and
initialization costs would have to be explicit. Allocating uninitialized
storage and filling only requested entries changes the initialization tradeoff
again; it does not eliminate reserved memory or justify dropping checks.

None of those variants is ruled out forever. They are less controlled first
experiments than an unchanged-payload colocation of existing scalar fields.

## Isolation and validation if selected

Preserve the accepted compressed class as the comparator. Introduce an opt-in
private variant selected only in `verifier_v2.cpp`, with current depth and
compressed-query flags still required. Do not first refactor the comparator
through a common template: the current old-source control shows why a fresh
unchanged comparator matters. A later cleanup can be independently validated.

The focused oracle should compare actual ancestor path maxima and every
request/answer against a simple parent walk, retaining repeated requests,
different request orders, signed-extreme weights, all supported depths,
singleton trees and existing rejection/domain checks. The current verifier
and full-solver native/sanitizer gates remain required. Inspect the timed
register/lookup loops with assertions enabled. Work capture must match all
65 fields, and request masks, offsets and answers must agree exactly.

Then use the existing fixed graph matrix and timing boundary, retain all
phase changes and losses, and freshly check the unchanged comparator. Never
infer the optimization's benefit from its phase share, or declare a hardware
cause without corresponding evidence.
