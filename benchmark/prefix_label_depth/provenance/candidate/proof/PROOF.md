# Prefix labels for LCA depth: feasibility and exact bounds

Status: mathematical/source review only, 2026-10-16. No candidate implementation, compilation, test, or benchmark accompanies this note. It makes no novelty or prior-art claim. The proposed first experiment is independent of the boundary-minimum lineage: retain the unchanged legacy depth-LCA construction, add the labels below, and use word queries only when every label fits.

## Definition and preconditions

Let a valid finite rooted tree have a fixed order of children. A leaf has weight 1; every other vertex has weight equal to the sum of its children's positive weights. Thus a vertex's weight counts descendant leaves. Tree topology validity remains a precondition; this construction does not validate cycles, multiple parents, or disconnected input.

For a branching parent of weight W, child weights partition the integer interval [0,W). A child of weight w occupies [a,a+w). Define

    k = max(0, floor(log2(w)) - 1)
    unit = 2^k
    start = ceil(a / unit) * unit
    M = ceil(log2(W))
    L = M - k

Its edge code is the integer start >> k written in **exactly L bits**, including leading zeros. A unary parent's only edge instead has the one-bit code 0. The root's label is empty; a vertex's label concatenates its root-to-vertex edge codes.

Store a label left-aligned in a 64-bit unsigned word. A second 64-bit word marks completed edge-code endpoints: an edge ending after ell emitted bits sets bit 64-ell. The root has both words zero. This mask counts edges, so its population count is the vertex's depth.

## Sibling codes are prefix-free

For w=1, unit=1 and the chosen interval is exactly [a,a+1). For w>=2, unit<=w/2 and integer alignment gives 0<=start-a<=unit-1. Consequently

    start + unit <= a + 2*unit - 1 <= a + w.

The dyadic interval [start,start+unit) therefore lies inside its child's interval. Siblings' chosen intervals are disjoint. They also lie in [0,2^M), where an aligned interval of length 2^k corresponds exactly to a binary prefix of length M-k. Prefix-comparable binary strings would describe nested, intersecting dyadic intervals. Disjointness therefore proves that no sibling code is a prefix of another. Every branching edge has positive code length; the explicit unary code also has positive length and is vacuously prefix-free.

The factor-of-two slack in the choice of unit is part of this proof. Replacing k by floor(log2(w)) does not preserve containment in general: with a=1,w=2, the next aligned length-2 interval is [2,4), outside [1,3).

## Query proof

For word labels of vertices u,v, let ell_u,ell_v be their true lengths. Define

    c = min(common-leading-bits(word_u, word_v), ell_u, ell_v)
    answer = popcount(endpoint_mask_u & first_c_bits_mask).

The root-to-LCA edge codes and their boundaries coincide. If one vertex is an ancestor of the other, the shorter label is a prefix and the length cap stops exactly at that ancestor's endpoint. If neither is an ancestor, their first different edges belong to siblings. Prefix-freeness makes the shared prefix of those sibling codes shorter than both complete codes. Thus the common prefix ends before either next endpoint. In both cases, the endpoints counted are exactly the edges from the root to the LCA.

This covers equal vertices, arbitrary numeric root IDs, the root itself, unary paths, and leading-zero edge codes. Equal padded 64-bit words alone do **not** identify equal vertices: an ancestor and a descendant can differ only by appended zero bits. The length cap is essential for this particular formula.

An independently checked simplification, suggested by the parallel reviewer, avoids both length decodes:

    c = common-leading-bits(word_u, word_v)  // 64 when the XOR is zero
    answer = popcount(endpoint_mask_u & endpoint_mask_v & first_c_bits_mask).

For non-ancestor vertices the mismatch still occurs before either divergent edge completes, so the prefix mask excludes every later endpoint. For an ancestor pair, the shorter endpoint mask has no endpoints beyond the ancestor, regardless of how far padded zero bits extend the common prefix. The intersection retains every shared ancestor endpoint. Equal vertices give all their endpoints; a root query gives an empty intersection. Thus the intersection replaces the explicit length cap without treating zero padding as real edges. This is a mathematical simplification only; emitted code and performance remain untested.

## Exact width accounting and a sufficient bound

Write C(x)=ceil(log2(x)). For a branching edge W -> w, its length is

    L = C(W) - C(w) + delta(w),

where delta(1)=0, delta(w)=1 for a power of two w>=2, and delta(w)=2 otherwise. Indeed, for w>=2, L=C(W)-floor(log2(w))+1. In particular,

    L <= C(W) - C(w) + 2.

A unary edge has W=w and length 1. Summing along the path to vertex v telescopes:

    length(v) = C(weight(root)) - C(weight(v))
                + sum(delta(child_weight) over branching edges)
                + number_of_unary_edges

    length(v) <= C(weight(root)) - C(weight(v)) + 2*b(v) + u(v)
              <= C(weight(root)) + 2*depth(v).

Thus C(number_of_leaves)+2*maximum_depth<=64 is sufficient for every label to fit, though it is not necessary. Actual fit must be checked for every constructed helper. A chain of 64 edges fits exactly; a chain of 65 edges does not, despite having only one leaf. The method is not a universal 64-bit encoding for arbitrary trees. A shallow-helper observation from another run cannot replace this per-instance check, and this bound predicts no speedup.

## Exact 64-bit conventions and arithmetic hazards

* Number emitted bits from 1 at the most significant bit. For a nonzero endpoint mask, length=64-ctz64(mask); mask zero means length zero. Guard zero explicitly when using C/C++ builtins whose zero argument is undefined.
* For x=word_u XOR word_v, common-leading-bits is 64 when x=0, otherwise clz64(x). Use the 64-bit operation, not a 32-bit overload.
* The first-c-bits mask is zero for c=0, all ones for c=64, and UINT64_MAX<<(64-c) otherwise. Never evaluate a shift by 64.
* Before appending an L-bit code to a p-bit label, require L>0 and L<=64-p. Only then compute ell=p+L, word_child=word_parent OR (code<<(64-ell)), and mask_child=mask_parent OR (uint64_t(1)<<(64-ell)). Each actual shift is in [0,63], including a legal zero shift for an endpoint at bit 64. Preserve the declared L even when the code's leading bits are zero.
* Use unsigned weights and checked additions. Positive child weights must sum without overflow; check each cumulative a+w. In a valid n-vertex tree every weight is at most n, but the concrete implementation must bind its supported n domain to its integer type.
* For positive W, compute ceilLog(W) as 0 when W=1 and otherwise 64-clz64(W-1). Never take a logarithm of zero. A conceptual M=64 does not require computing 2^64.
* With uint64 weights, k<=62, so uint64_t(1)<<k is valid. Avoid the overflow-prone alignment expression a+unit-1. Instead use r=a&(unit-1), delta=(r==0 ? 0 : unit-r), then checked start=a+delta. Containment implies the addition fits when the parent partition is valid, but explicit checks avoid relying on unchecked intermediate arithmetic.
* Do not verify an L-bit code using 1<<L when L can be 64. Reject overflow before shifting or truncating. Once any label would exceed 64, choose the legacy helper for **all** queries of this construction; partially filled labels must never become query inputs.

## Construction cost and an isolated first experiment

One postorder traversal computes leaf weights; one preorder traversal assigns intervals, codes, and endpoint masks. Each vertex/edge performs bounded integer work, without sorting. This is O(n) time and O(n) additional storage in the fixed-word supported domain. Traversal order can be retained in an iterative stack/order array so a deep tree does not exhaust the call stack before triggering fallback. The logical two passes may include such linear bookkeeping. For an undirected tree representation, establish parent relationships and skip the parent edge consistently.

The proposed initial experiment always constructs the existing depth-LCA helper, then adds the labels. If all labels fit, queries use the word formula; otherwise they use the unchanged legacy query. Construction remains T_legacy(n)+O(n), storage is legacy storage plus O(n), and fallback still pays the additional construction/checking overhead. No unconditional label-success assumption is needed. All construction and destruction must stay within the existing solver timing boundary.

This isolates a possible query mechanism while retaining the legacy constructor and a directly testable fallback. It does not preserve the existing constructor counters by fiat: any future implementation must specify and validate the added work, cover the exact-64 and overflow paths, and retain the full external correctness/certificate gates before timing. This note establishes mathematical feasibility, not implementation correctness, novelty, a complexity-fit result, or a performance result.
