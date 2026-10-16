# Independent source review: compose quotient IDs once per vertex

**Source/design PASS; no native correctness or performance result.** Reviewed
the complete patch and focused oracle on 2026-10-16 during the parent's quiet
native capture. No compiler, test, benchmark or hash sweep was launched.

## The inactive-component corner case is safe

Let c(v) be the old component ID and f(c) its final compact ID. The candidate
replaces each stored c(v) with f(c(v)) after the degree and compact-ID passes,
then tests and emits edges using the composed mapping.

The function f is not globally injective: inactive components retain zero and
may collide with active compact component zero. It is nevertheless injective
on components of positive crossing degree. For every actual edge (u,v):

- If c(u)=c(v), their composed IDs remain equal, so the edge is still removed.
- If c(u)!=c(v), that edge gives both components positive crossing degree.
  Both are active, receive distinct compact IDs, and the edge remains.

Thus equality is preserved for every pair the output loop actually tests,
which is the needed property. Global injectivity on arbitrary vertex pairs is
neither true nor required. The emitted endpoints equal the old f(c(u)) and
f(c(v)); normalization, weights, external IDs, order and exact reserve count
therefore remain unchanged.

Composition reads a separate, unchanged `super_node_new_id` table. Overwriting
one `super_node_id` entry cannot affect the old component stored in another
entry or feed a compact ID back through the composition. The original IDs
have no later consumer after this point. All array indices remain in range.

## Honest work difference

The new loop performs n vertex visits if the helper has more than one selected
component. This includes calls whose quotient has zero crossing edges. The
existing <=1-component early return skips composition and adds zero visits.
No terminal work is inserted merely to simplify a counter formula.

The focused independent BFS oracle returns exactly this eligible-n quantity
and adds it only to `contraction_vertex_visits`. All other 64 fields must match
exactly, as must all graph/output/input values. Its new fixtures explicitly
exercise inactive IDs surrounding active IDs, zero-edge nonterminal output,
terminal early return, and reversed/parallel crossing records. The declared
13,011 graphs and 784 key-pair comparisons remain unexecuted coverage here.

For full-solver checks the authorized exceptional-field criterion is a bound:
0 <= delta <= comparator.contraction_vertices. It is not an exact observed
sum of eligible per-call n values. A wrong-linked packed binary could satisfy
that bound with zero, so the two KKT dispatch sites, the added composition
loop and the removed output mapping chain require source/codegen verification.
Do not describe the full solver as all-65-identical or exact-delta-verified.

## Opportunity and limits

The candidate adds one n-element mapping pass and removes the semantic need
for two second-stage map loads per emitted crossing edge. This is a trade of
O(n) work for less dependency on O(C) crossing-edge operations. It is promising
when C/n is large, while sparse or terminal-heavy cases can lose. The code adds
no vector or reservation, and preserves the input graph/RNG trajectory.

Actual code generation may already retain parts of the old map efficiently;
the new pass adds reads and writes and changes machine state before output.
The residual contraction phase includes much more than the output mapping,
so its entire measured share is not a candidate speedup estimate. Keep the
accepted packed helper unchanged, use fresh controls, and retain every family,
size and loss before making a performance claim.
