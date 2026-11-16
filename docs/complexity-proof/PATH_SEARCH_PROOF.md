# Why the verifier's binary searches can have a linear total budget

15 November 2026. [`PathSearchBudget.lean`](../../lean/kkt_recurrence/PathSearchBudget.lean)
formalizes the arithmetic amortization behind the verifier's median searches.
The result explains how logarithmic work at an individual vertex can sum to
linear work over an equal-depth full-branching tree. Connecting every C++ bit
operation and request-propagation step to this model remains unfinished.

## The bound

Let `L` be the number of leaves and `R` the number of registered ancestor-path
requests. Index levels **upward from the leaves**: a vertex at depth `d` in a
tree of height `H` belongs to level `i=H-d`. Include all `H+1` levels.

At level `i`, let `b_i` be its population and `k_v` each vertex's number of
binary-search candidates. The needed facts are:

- Full branching and equal leaf depth give `2^i b_i ≤ L`. This population
  inequality is derived structurally in `FullBranchingCost.lean`.
- The total candidate mass on one level is at most `R`.
- Each search iteration retains at most `ceil(k/2)` candidates.

The checked cardinality trace gives at most `ceil(log2 k)` loop iterations.
The proof then uses an integer envelope, also checked in Lean:

\[
\lceil\log_2(k+1)\rceil\le i+\lfloor k/2^i\rfloor.
\]

Writing `S_i` for the sum of search iterations on level `i`, multiplication
and summation give

\[
2^iS_i\le iL+R.
\]

The finite sums of `1/2^i` and `i/2^i` are each at most two. Lean proves the
finite identities directly and concludes

\[
\sum_i S_i\le2L+2R.
\]

If each graph query registers at most two ancestor-path requests, `R≤2q`
gives at most `2L+4q` loop iterations. This last substitution requires the
registration correspondence. Search calls, final comparisons and traversal
also cost bounded work per tree vertex; there are fewer than `2L` vertices.
The loop bound alone is not the complete verifier cost.

The typed-tree corollary discharges the population inequality from
`EqualDepthTree` and proves that summing all `H+1` level populations counts
exactly the tree's nodes. For fixed per-vertex charge `a` and per-iteration
charge `b`, it gives

\[
W_{\text{search}}\le2(a+b)L+2bR.
\]

The [build receipt](../../lean/kkt_recurrence/verification-2026-11-15/VALIDATION.json)
binds these checked sources and their axiom reports.

## The remaining source correspondence

The relevant source is
[`experimental_compressed_queries.hpp`](../../verifier/experimental_compressed_queries.hpp).
Four concrete invariants would connect the arithmetic theorem to this code:

1. **Successor projection.** Prove that `down(A,B)` represents the set of strict
   successors in `B` of elements of `A`. Its output would then contain at most
   `popcount(A)` candidates. The exact fixed-width expression is still unproved.
2. **Request origins.** Prove that `init` propagates proper-ancestor requests
   originating in each subtree and removes a request at its target depth.
   At a fixed level those subtrees have disjoint origins, so OR/coalescing
   cannot increase the mass beyond `R`.
3. **Halving.** Connect the actual two bit-mask branches to the proved
   upper-median specification. The branch retaining the pivot has at most
   `ceil(k/2)` candidates; the other has at most `floor(k/2)`.
4. **Traversal and machine domain.** Establish one visit per tree node and
   valid shifts/indices. Height `<31` alone does not justify every shift:
   incoming path-state bits must lie at ancestor depths. That invariant
   bounds the returned search depth and hence `1 << (k+1)`.

These are smaller, testable formalization targets than an undifferentiated
assumption that the entire verifier is linear. Source review supports them,
but source review is not a Lean proof. No valid-input counterexample was
established by this investigation.

The construction of the full-branching tree, disconnected-forest partitioning,
LCA/query setup, allocations, and the other verifier passes also need complete
charging. The surrounding KKT proof still requires its sampling inequalities
and the sampler/distribution correspondence.

## Relation to the literature

The implementation cites Hagerup's
[2009 simplification](https://link.springer.com/chapter/10.1007/978-3-642-11409-0_16).
The publisher abstract and
[Zwick's lecture notes](https://www.cs.tau.ac.il/~zwick/grad-algo-0910/mst-verify.pdf)
help identify the tree and request invariants. The full Hagerup proof and D
source were not retrieved in this investigation. The finite dyadic derivation
above is what this Lean project checks; we do not claim to have verified the
paper's complete implementation proof or to establish novelty.
