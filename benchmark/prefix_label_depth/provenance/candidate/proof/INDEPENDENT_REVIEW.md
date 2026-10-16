# Prefix-free path labels for LCA depth: independent mathematical review

Status: **mathematically sound under the conditions below; unimplemented and untested**. This is a proof and source-independent design review, not a performance result or a claim of a new general LCA algorithm. No code, native process, fixture simulation, or benchmark was executed for this review.

## Result

The proposed contained-dyadic-interval construction produces prefix-free codes for the children of each branching node. Concatenating these codes along root paths, with an explicit positive-length code for unary edges, permits exact LCA-depth queries from two 64-bit words per endpoint whenever every completed path label fits in 64 bits. A failed width check can select the existing linear-preprocessing, constant-query helper for the entire tree. This preserves its asymptotic bounds.

There is also a simpler decoder than separately recovering and clipping both label lengths:

\[
\operatorname{depth}(\operatorname{LCA}(u,v))
 = \operatorname{popcount}(B_u\mathbin{\&}B_v\mathbin{\&}P(C_u\oplus C_v)),
\]

where `C` contains a high-aligned path code, `B` marks completed edge boundaries, and `P(x)` marks the leading bits before the first set bit of `x`. Define `P(0)` as all 64 bits, and `P(x)=0` when the most significant bit of `x` is set. This avoids the two boundary trailing-zero length decodes. It still requires a reviewed, defined implementation of zero/64-bit cases.

## 1. Containment and prefix-freeness

Orient a valid tree from its supplied root. A leaf has weight 1; an internal node has the sum of its children's positive leaf weights. At a branching parent with weight `W`, retain any deterministic child order. A child of weight `w` occupies `[a,a+w)`, with `0 <= a <= W-w`.

Set `k=max(0,floor(log2(w))-1)`, `q=2^k`, and let `s` be the first multiple of `q` at or after `a`. For `w=1`, `q=1` and `[s,s+q)=[a,a+1)`. For `w>=2`, `2q<=w`, and integer alignment gives `0<=s-a<=q-1`. Consequently

\[
s+q\le a+2q-1\le a+w,
\]

so `[s,s+q)` is a nonempty aligned dyadic interval wholly inside the child's interval. Every sibling interval is disjoint.

Let `M=ceil(log2(W))`. Within the common universe `[0,2^M)`, `[s,s+2^k)` is precisely the interval represented by the `M-k`-bit binary prefix `s>>k`, including leading zeros. Dyadic intervals corresponding to prefix-related strings are nested. Disjoint nonempty sibling intervals therefore produce prefix-free sibling strings. At a branching parent `W>=2` and `w<W`, so every edge string has positive length. Use the explicit one-bit string `0` at every unary parent, including weight-1 chains. The root has an empty string.

The subtraction of one in `k` is substantive. Merely choosing an aligned *point* inside an interval need not contain the corresponding dyadic interval and does not prove prefix-freeness.

## 2. Why boundary rank is exactly the original-tree depth

Let `z=LCA(u,v)`. Their path strings and all edge boundaries agree through `z`.

If neither endpoint is `z`, their next edges are distinct children of `z`. Prefix-freeness means those two edge strings differ before either string ends. Their common bit prefix therefore contains no completed edge after `z`, even if it ends inside an edge. Counting the boundary bits in that prefix counts exactly the root-to-`z` edges.

If one endpoint is `z`, the other path extends its string. Zero padding may make the stored integers agree beyond the ancestor's actual end, even everywhere. Intersecting both boundary masks removes this ambiguity: the ancestor's mask has no later boundary. The same-node case returns its own depth; root queries return zero because the root mask is zero. This proves the decoder above for arbitrary nodes, not only leaves.

An alternative valid decoder clips the common bit count to each actual path length, then ranks either endpoint's boundaries. With boundary convention below, nonroot length is `64-ctz(B)`; root length is explicitly zero. The intersection formulation does not need these decodes.

`C` alone is not a node identifier: a root and an all-zero descendant path can have the same integer. `(C,B)` distinguishes nodes within one tree. Boundary rank is the **original tree's edge depth**, not binary-trie depth. Returning a predetermined vertex ID would require additional information; the present proposal only replaces a depth-returning interface. Labels from different trees must not be queried together.

## 3. A sharper width bound

Write `c(x)=ceil(log2(x))`. A branching edge from weight `W` to weight `w` has the exact length

\[
L=c(W)-c(w)+\delta(w),\qquad
\delta(w)=\begin{cases}
0,&w=1,\\
1,&w\ge2\text{ is a power of two},\\
2,&\text{otherwise}.
\end{cases}
\]

Unary edges have length 1 and do not change leaf weight. Telescoping along a path to `v`, containing `b` branching edges and `t` unary edges, gives

\[
\ell(v)=c(F)-c(w_v)+\sum\delta(w_{\rm child})+t
\le c(F)+2b+t,
\]

where `F` is the root's number of descendant leaves. Thus `ceil(log2(F))+2h<=64` is sufficient for a tree of edge height `h`; the exact accumulated lengths may fit even when this sufficient bound fails. For example, **conditionally**, at most `2^20` leaves and height at most 7 imply at most 34 bits. This is not a measurement of the current benchmark's eligibility. Eligibility and maximum encoded length still need to be recorded on actual trees.

The exact edge lengths depend on subtree weights, not on sibling positions. Changing child order changes code bits, but cannot change whether this construction fits in one word. No child sorting or search for a favorable order is needed.

This is not a universal `O(log n)`-bit labeling theorem: a unary chain consumes one bit per edge and a 65-edge chain must fall back. Even a branching tree can exceed the word limit. Never truncate, saturate, or silently use labels after a failed width check.

## 4. Exact unsigned representation requirements

For an edge completing at total path length `l` in `[1,64]`, set boundary bit `uint64_t(1) << (64-l)`. Root code and boundary mask are zero. Appending a right-aligned edge code of length `L` to parent length `p` uses its shift `64-(p+L)`, and inherits the parent code and boundaries.

- Check `L <= 64-p` **before** forming `p+L`, a shift, or any label. Edge lengths are positive. A completion at exactly 64 is valid and shifts by zero; an edge after it triggers fallback.
- Preserve leading zeros by using the declared edge length, not the integer bit width of `s>>k`.
- For XOR zero, use an all-ones prefix mask without calling a legacy zero-undefined CLZ builtin. For common-prefix length zero, use a zero mask without shifting by 64. For length 64, use all ones or shift by zero. All shifted operands must be unsigned 64-bit values.
- Compute integer logarithms with explicitly guarded nonzero bit operations, never floating-point logarithms. `ceil_log2(W)` can be `bit_width(W-1)` with `W=1` handled.
- Store/sum weights and child offsets in a sufficiently wide unsigned domain; validate positivity and checked sums against the represented vertex-count bound. Current `int`-indexed tree sizes fit within `uint64_t`; do not rely on signed additions in an alignment formula.
- A generally safe alignment expression is `delta=(q-(a & (q-1))) & (q-1)`, followed by `s=a+delta`. The proof above bounds that addition. The common `(a+q-1)&~(q-1)` spelling needs a separate overflow argument.
- Do not materialize `1<<M` merely to describe the dyadic universe. A theoretical `M=64` would make that expression invalid even when the label itself fits.
- Tree orientation must skip the actual parent, independently of vertex numbering, and leaf status means zero rooted children. Retain the existing valid-tree/domain contract and query-index checks. Use an iterative traversal or the existing bounded traversal mechanism if supporting adversarial depth; an unchecked recursive DFS is a separate stack-risk regression.

## 5. Complexity, integration limits and useful tests

One postorder computes all leaf weights; one top-down traversal computes child offsets and labels. Every adjacency/edge is processed a constant number of times, with constant-word arithmetic. Storage and initialization are `O(n)`. Abort the label attempt on the first width failure and build the unchanged fallback once; the failed attempt plus fallback remains `O(n)`. Choose one query mode for the whole tree. With the existing fallback's stated bounds, every query remains `O(1)`.

Release abandoned label/weight temporaries before fallback construction if possible; retaining both structures would still be linear but could increase peak memory. A proof of linearity does not establish a favorable constant.

The fast mode needs only its endpoint records, XOR, leading-bit handling, a mask and population count at source level. This is a promising removal of dependent lookup chains, **not evidence of lower instructions, latency, cache misses or total solver time**. Sixteen bytes per endpoint, label-building work, fallback frequency, changed allocation lifetimes and compiler code generation all need measurement. Honest preprocessing counters will differ from the Euler/sparse implementation; do not manufacture unchanged table/Euler charges or infer dispatch from answer equality alone.

A future focused oracle should cover root/ancestor/self/leaf/internal pairs; zero-valued codes; nonnumeric roots and reversed labels; mixed-degree and unary trees; partial edge common prefixes; every completed length around 63/64/65; weights around powers of two and unaligned child intervals; and a tree that fails only on a late branch. Check all answers against independent parent walking in both forced modes, plus exact dispatch/eligibility and represented-domain failures. Existing solver certification, graph/order/RNG checks and unchanged performance workloads remain necessary.

## 6. Relation to known work

The primary [Alstrup–Gavoille–Kaplan–Rauhe paper (2004), §4.1–4.2](https://dept-info.labri.fr/~gavoille/article/AGKR04.pdf) develops weighted alphabetic encodings and an `O(log n)`-bit general-tree NCA labeling scheme using heavy paths. Its particularly simple aligned-point construction permits prefix-related strings; its example includes `11` and `1111`. Therefore that construction is not a substitute for the contained intervals proved here. The same paper discusses earlier bit-label and common-prefix ideas for shallow trees.

This proposal is an untested height-sensitive specialization with an explicit fallback and a boundary-rank decoder. The literature connection supplies context, not a proof that the exact proposed implementation has already been published, tested, or made faster. The proof above is the independent justification for this specific construction.
