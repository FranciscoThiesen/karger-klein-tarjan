# Implementation complexity audit: measured work is not the full contract

Source inspected at `1bafb951d508ec43d309efe30159806fa3f0efdc` on 5 November
2026. This audit covers the public default and the opt-in
prefix/composed/packed/eighth/fused configuration. It adds a concrete output
boundary witness to the earlier source reasoning. It is not a formal
verification of C++ semantics.

## One precise failed assumption

The public `kkt()` function first accumulates selected IDs in a vector, then
reserves and fills `std::unordered_set<int>`
([source](../../kkt/kkt.cpp)). Identity integer hashing in the inspected libc++
does not guarantee constant bucket traversal length for arbitrary IDs.

The [star-tree witness](../../benchmark/complexity_witness/README.md) changes
only ID layout, keeping topology, edge order, distinct weights, the exact MST,
and all internal work unchanged. Bucket-multiple IDs produce exactly
`k(k-1)/2` actual insertion-loop node visits. Dense IDs produce zero such visits.
At 8,192 edges this is 33,550,336 versus zero. The result is the same in both
build configurations, with one contraction and no randomness or verification.

This demonstrates an implementation-level obstacle to an unconditional
arbitrary-ID expected-linear API theorem. The source header already states
the necessary qualification: “assuming constant-time hash table operations.”
The obstacle is independent of laptop memory behavior and independent of the
KKT sampling probability. A Lean theorem assuming that every output insertion
costs one step would omit the work exhibited here.

The 32-bit implementation is a finite domain. The retained cases fit that
domain exactly; the general quadratic formula describes the growing
word-RAM version of the same construction. Do not turn a finite machine's
maximum representable ID into an unlimited asymptotic claim.

## Why this is not the dense benchmark explanation

The timed connected generators use unique IDs in `[0,m)`, with `m=dn` for fixed
density `d`. If the result has `n-1` edges and reservation gives at least `n-1`
buckets, identity modulo/mask hashing can place at most approximately `d+1`
possible input IDs in a bucket. That bound rules out the witness's growing
collision chains in those cases. The source-specific library bucket policy
remains part of this argument.

The existing `hash_insert_items` field counts attempted insertions, not
collision probes. Its linearity alone is therefore insufficient. The retained
instruction and address-layout experiments are separate evidence about the
dense workloads; the witness neither contradicts them nor identifies their
cache/TLB cause.

## Rechecked implementation structures

| Structure | Current source behavior | Complexity boundary |
| --- | --- | --- |
| IDs inside recursion | Samples use positions in the current parent edge vector; forest recovery indexes those positions. `max_edge_id` remains metadata. | No remaining original-ID-sized allocation or scan found on this path. |
| Default contraction | One minimum-edge scan; successor walks mark/finalize every vertex once; stamped buckets process every crossing edge once. | The linked-list bucket layout can have poor locality, but loop work is `O(n+m)`. |
| Selected contraction | Packed minima and composed maps; optional two-round fusion. | Constant-many graph scans and amortized vertex walks. |
| Full-branching reduction | Fresh IDs per level; arrays allocated once; active forest contracts geometrically. | No full-original-size clearing on every level. Equal-depth leaves and at least two children per parent imply `2^h <= leaves`. |
| Median table | One constant-work recurrence per entry, with `2^(h+1)` entries. | Linear in the caller's leaf count because of the stronger full-branching property. A generic “logarithmic height” claim alone is insufficient. |
| Default LCA | Euler tour blocked with width about half `log2(E)`; sparse table is over blocks. | `B log B = O(E)` because `B = O(E/log E)`; this is not an ordinary all-vertices sparse table. Microtable upper bound `O(s^2 2^s)` is also `O(E)`. |
| Path maxima | One search per tree vertex in a median-indexed requested-depth set; propagated requests bound the total search work by the earlier level-sum argument. | The source argument needs a formal amortization proof; charging worst-case `log h` independently to every vertex is too loose. |
| Random stream | One seeded `mt19937` per public call, threaded through recursion. | Fixes repeated reseeding, but does not establish ideal independent Bernoulli sampling over all histories. |
| Public output | Default identity-hashed set of original IDs. | Exact quadratic witness above for sparse IDs; bounded collision occupancy on the measured dense fixed-density families. |

No mandatory uncancelled logarithm was found in the inspected internal default
or selected paths on their stated domain. This is a source audit, not a complete
machine proof. The original algorithm's ideal randomness assumption, a precise
costed model, verifier amortization, library operations, and C++ correspondence
remain separate proof obligations.

## Implication for the blog

The supported explanation has three distinct parts:

1. Earlier algorithmic defects were real and required code repairs.
2. The current generic set-returning API still has a concrete non-linear
   worst-case output stage unless its hashing assumption or ID domain is stated.
3. The dense benchmark curve is a different question: operation counts can
   remain nearly linear while average cycles per operation rise with address
   arrangement and working set. This does not establish an asymptotic
   `N log N` algorithm or a laptop-specific impossibility of KKT's abstract
   expected-linear theorem.

Any machine-checked Lean result should name which of these obligations it
actually proves, with the model-to-code connection stated explicitly.
