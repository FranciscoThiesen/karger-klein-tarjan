# Prefix-word LCA depth: isolated query candidate

Prepared source only, based on accepted composed/depth revision
`92ff6eb3e4cc33e1d082f0b05f1985465314aa23`. This is an independent sibling of
boundary minima and first-visit records. No candidate import, compilation,
test, installation, code-generation inspection or benchmark has run.

## Intervention and exact controls

`prefix_label_depth_lca` always constructs the unchanged `depth_lca` first.
It then allocates two uint64 label fields per vertex and one temporary uint64
leaf-weight entry per vertex. Two simple recursive traversals compute weights
and labels. Each traversal skips the actual parent in an undirected input;
directed child lists also work. Child order, topology, RNG and verifier gather
order are unchanged. The old depth header and all common counters are exact
before/after copies. Both shared verifier overload instantiations select the
new class only under `KKT_EXPERIMENT_PREFIX_LABEL_DEPTH`, which requires both
DEPTH_QUERIES and COMPRESSED_QUERIES and belongs only on the verifier TU.

The first experiment deliberately retains all old Euler, logarithm, sparse and
microtable preprocessing, even when labels fit. This isolates a new query
mechanism and charges its added construction honestly. It does not test table
elision, boundary minima, a new traversal stack, narrower depths, or the active
component byte change. A later attempt to remove reference construction would
be a separate intervention with a different work contract.

All word queries use the same tree-wide eligibility decision. If any root path
exceeds 64 bits, every query delegates to the retained reference. Encoding still
visits every node; an overflow length65 propagates to descendants without any
unsafe shift. Labels on later independent branches may still be formed, but no
label in a failed helper is queried. `maximum_label_bits()` is capped at65,
not an exact measurement above64. The test-only use of the read-only
`label_words()` accessor requires eligibility and valid vertex indices.

## Encoding and decoder

The two independent proof notes are preserved under `proof/`. A rooted leaf has
weight1; other weights sum positive child weights. A child of weight w owns
[a,a+w) in its parent's weight W partition. At a branching parent set
k=max(0,floor(log2(w))−1), unit=2^k, and align a upward to `start`. The code
is start/unit written in exactly ceil(log2(W))−k bits, including leading zeros.
The chosen dyadic interval [start,start+unit) is contained in [a,a+w), so sibling
intervals are disjoint and their codes are prefix-free. A sole child uses the
one-bit code0. Equality w==W identifies that case because every other rooted
child would have positive weight.

The high-aligned code word C stores the concatenated path. Boundary word B sets
bit64−length at each completed edge. The root has two zero words. For endpoints
u,v, the decoder returns `popcount(Bu & Bv & common_prefix_mask(Cu XOR Cv))`.
If paths diverge, sibling prefix-freeness makes the first differing bit occur
before either next edge ends. If one endpoint is an ancestor, intersecting
boundary masks suppresses its descendant's extra boundaries even when appended
zero bits leave both stored C words equal. Thus rank counts original-tree edges
to the LCA, rather than code bits. The formula covers root, self, ancestor,
internal-node and leaf queries; it does not return an ancestor vertex ID.

Zero XOR returns an all-ones mask without a zero CLZ. A differing highest bit
returns zero without a shift by64. Appending checks used>64 or width>64−used
before any addition/shift. Exactly64 bits are valid and shift by0. Overflow
returns a zero record and sentinel65. All bit operands are unsigned64. Width
calculation guards zero; tree weights themselves are positive by contract.

## Integer, traversal and storage scope

Compile-time requirements fix signed32 vertex indices, a 64-bit builtin operand
domain, and a standard-layout 16-byte two-word record. Valid trees have at most
`n <= INT_MAX` descendant leaves. Hence all positive weights, cumulative child
offsets, the at-most-n sum in the weight pass, and aligned interval endpoints
fit uint64. The implementation uses the bounded remainder-based alignment,
not unchecked signed addition. It never constructs the conceptual `2^M`
universe. New internal assertions express these valid-tree invariants.

There is no new constructor-domain hardening: the retained depth constructor
keeps its existing count/root/size assertions, valid-tree precondition, signed
Euler-size limitations and recursive stack assumptions. In particular, this
candidate does not claim arbitrary INT_MAX-sized tree support just because
the label arithmetic is wide. Root explicitly chose simple recursive passes
for this first candidate. They execute sequentially after the legacy DFS,
but stack-frame sizes can differ and deep trees still require the existing
bounded native execution and 512MiB stack setup. The focused depth2047 fixture
is coverage, not proof of unlimited recursion depth.

Label payload remains16V bytes per live helper; scratch adds8V during label
construction and is destroyed before `prepare_labels` exits, inside lca_build.
The unchanged reference storage remains live in both modes. The old build and
new label pass use two sequential lca_build scopes, so phase instrumentation
records two entries per helper instead of one; the65-field work contract below
is unchanged by that phase-entry difference. These are logical
payload/lifetime statements, not RSS, allocator capacity, global peak or cache
measurements. There are two added vector allocations and scalar eligibility/
maximum fields. Whole-helper fallback pays the added preprocessing/storage too.

## Exact common65 work contract

For each constructed helper with V vertices:

| Field | Candidate minus depth reference |
|---|---:|
| initialized_slots | +3V |
| lca_block_scan_visits | +2V |
| Other63 fields | 0 |

The initialization charge counts both initialized scalar record fields and the
zero-initialized scratch entries. Each additional traversal charges one actual
node entry, including every overflow descendant and later branch. This is the
existing logical vertex-scan convention; it is not an instruction count or an
assertion that adjacency and bit operations are free. Standard LCA vertices,
Euler/table cells and calls are still charged by the unchanged reference build.
An eligible query adds one lca_queries; an ineligible query delegates once and
adds no separate charge. Thus each full-solver row has exact +3*lca_vertices and
+2*lca_vertices, with the other63 fields equal, regardless of eligibility.

Both additional traversals process each vertex and adjacency a bounded number
of times without sorting. With the fixed-word operations and inherited helper
bounds, construction remains linear and queries constant time. This is a source
bound, not a measured Google Benchmark fit. The extra build cost may exceed
query savings, especially for small/few-query inputs or fallback trees. Query
records are larger than a single first-visit index but remove Euler/micro/sparse
lookups on eligible queries. No hardware instruction/latency or speedup claim
is made before actual code-generation and balanced measurements.

## A sufficient full-solver fit condition

The proofs give path bits <=ceil(log2(F))+2h, with F rooted leaves and h edge
height. In the current FBT source, the initial n component IDs become leaves;
each contraction creates a fresh parent above nonempty active components. It
does not add leaves. The connected-tree helper therefore has exactly that
component's original n leaves. Forest partitioning and KKT contraction do not
increase a helper's original vertex count beyond the input graph's n.

Every successfully constructed verifier helper subsequently executes
compressed `compute_answer()`, whose path_max_height update records its full
tree height. Therefore, for a complete successful work row with at least one
helper, `ceil(log2(input_n))+2*path_max_height<=64` is a sufficient guarantee
that all helpers' labels fit. The bound is conservative; failure does not prove
an actual overflow. This note checks the source chain, not the condition on a
particular captured row, and does not report actual maximum path widths or
fallback frequency. Runtime eligibility remains checked on every tree.

## Prepared independent oracle and required later gates

`prefix_label_depth_test.cpp` includes the frozen reference, the byte-identical
after reference, and the new class as three distinct definitions. No verifier
objects or mixed-definition helper symbols are linked into this focused TU.
Assertions are not used to validate expected answers, charges or coverage, so
native/ASan runs can also check an NDEBUG build later.

The main matrix is27 sizes ×6 shapes ×3 root/adjacency layouts (486 trees).
Sizes include power-of-two boundaries and2048; layouts include reversed IDs,
an interior numeric root, reversed/rotated child order, and undirected parents
first or last. Additional chain sizes66,67,513 and weighted/late-overflow trees
plus a hand-computed4/1/3-weight tree give **504 trees and6,276,084 query pairs per policy**. Queries are all pairs
through257 vertices; larger trees include root/self/reversed root pairs and
16,384 deterministic pairs. Answers come from an independent parent walk.

A separate string oracle accumulates leaf counts from fixture parent arrays,
uses division and incremental alignment, checks sibling prefix-freeness and
exact code/boundary words, and independently determines whole-tree eligibility
and capped maximum width. Weighted children1,2,3,4,5,7,8,9 exercise unaligned
intervals and unequal edge widths. The hand tree additionally checks literal words
00,100,101,0000,0010 and boundary positions, including padded-equal ancestor
labels and a common prefix ending inside sibling codes. Zero-code unary ancestors at63/64/65 bits,
overflow before a final short sibling, and depth2047 fallback are required.
Every case checks retained preprocessing, topology/order preservation, single
query charging and the exact two-field work delta. Scalar oracles add201 width
checks,66 prefix masks,84 append/overflow cases and4,289 boundary-rank queries.

Before any timing, root must run focused native/ASan tests, the existing full
MSF/independent positional-mark gates and both verifier overloads, exact
whole-solver work joins, source/flag bindings, native/phase dispatch inspection,
and compiler-rejection checks for either missing prerequisite. Real codegen
must establish the word branch and retained fallback; correct answers alone
cannot prove the candidate was dispatched. No runner or campaign is added by
this preparation, and none of those gates is claimed complete.
