# A verified local work bound for the repaired median table

15 November 2026. The Lean project now verifies an executable model of the
repaired median-table algorithm and derives a linear word-RAM ledger for it.
This closes a specific mathematical obligation behind a production repair.
It does not establish the complete C++ KKT complexity bound.

## From a bit trick to a checked algorithm

The production routine is [`verifier/median_table.hpp`](../../verifier/median_table.hpp).
For a tree of height `h`, it allocates `T = 2^(h+1)` entries, initializes them
to zero, and fills masks `1,...,T-1` in order. It maintains the highest set bit
and its index. Each entry either returns that index or reads an earlier entry
after removing the lowest and highest set bits.

[`MedianTable.lean`](../../lean/kkt_recurrence/MedianTable.lean) proves:

1. The actual natural-number expression
   `(mask & (mask-1)) & (2^highest-1)` removes precisely the intended set-bit
   positions. This correspondence is proved, not supplied as an assumption.
2. Removing both extremes preserves the upper median when an interior remains;
   the one- and two-bit cases return the highest position.
3. Maintaining `highestBit` and `highestIndex` implements the power-of-two
   interval invariant. The modeled loop does not calculate logarithms or
   exponentiation at each entry.
4. The interior address is strictly less than the current mask. Both reads and
   writes stay in range. Induction establishes correctness of the entire
   ascending, preallocated array fill; the final theorem does not assume that
   earlier table entries are correct.
5. Filling `count` nonzero masks invokes the body exactly `count` times.

Lists of set-bit positions appear only in the specification and proofs. The
modeled fill does not enumerate those lists. This distinction matters: using
the specification as the executable algorithm would reintroduce the original
logarithmic work.

## The operation ledger

The explicit charging convention counts arithmetic, comparisons, indexed
reads/writes and the loop guard/increment. The body has ten fixed charges,
three possible highest-bit-maintenance charges, and one possible indexed read:
at most 14 charges per entry. Initialization writes all `T` entries and the
final failed loop guard adds one. Lean proves

\[
W_{\text{init+loop}}\le 1+T+14(T-1)\le1+15T.
\]

This is a declared word-RAM ledger, not an emitted-instruction count, a cycle
count, or the runtime of Lean's evaluator. Register access and branch dispatch
are not separately charged; charging them changes the constant. Fixed pre-loop
setup, allocation and surrounding verifier work are outside this ledger and
must be included elsewhere. All represented values and addresses must fit a
RAM word. C++ integer, allocator and compiler semantics have not been refined.

## Why the exponential table is linear here

[`FullBranchingCost.lean`](../../lean/kkt_recurrence/FullBranchingCost.lean)
defines trees whose leaves have equal depth and whose internal nodes have at
least two children. Branching may have arbitrary arity. Structural induction
derives, rather than assumes,

\[
2^h\le L,\qquad \text{nodes}+1\le2L,
\qquad T=2^{h+1}\le2L,
\]

where `L` is the number of leaves. Combining the checked algorithm ledger with
this structural theorem gives `W_init+loop ≤ 31L`. The numerical constant
belongs only to the stated ledger. A more general theorem includes fixed setup,
per-slot initialization, and any uniform body charge. Summing over disjoint
components preserves linearity in their total leaf count.

The C++ full-branching reduction creates fresh parents in rounds. The intended
invariant is that every active root in round `h` represents original leaves at
depth `h`; connected-tree inputs ensure each new group contains at least two
active roots. This is the source correspondence to the Lean tree type. Proving
that the actual graph/DFS code establishes the invariant remains a separate
obligation. The type does not silently assert that correspondence.

## Connection to the expected-work theorem

[`ImplementationWork.lean`](../../lean/kkt_recurrence/ImplementationWork.lean)
connects the actual `fullWordCost` ledger to the structural tree bound and then
to the previously checked complete expected-work recursion. If the modeled
tables represent at most `n` total leaves, and **all remaining local work** is
at most `r(m+n)`, the local budget becomes `(r+31)(m+n)`. With the existing
eighth-sampling child-size premises, Lean derives

\[
\mathbb E[W]\le\frac{8(r+31)}7m+\frac{46(r+31)}7n.
\]

The remaining-work bound is a hypothesis, not a newly proved statement about
the whole verifier. It must cover tree construction, query processing and
partitioning, allocation, fixed setup, contraction, output and every other
local operation. The sampling lemma, correct random distribution, shrinking
recursion and C++ correspondence are still required. This composition records
exactly which part of the old local-work premise has been discharged in the
model.

## Reproduction and scope

Use the pinned [Lean project](../../lean/kkt_recurrence/README.md).
`lake build` checks all registered modules. The project's `check_proofs.py`
additionally records compiler/dependency revisions, proof-source and referenced
C++ hashes, build logs and the printed declarations' transitive axiom lists.
Successful receipts must contain no admitted proof or custom axiom dependency.
Standard Lean kernel/import trust and official cached mathlib dependencies are
used.

The strongest claim is: **Lean verifies the repaired median-table algorithm
model and proves its charged word-RAM work linear in the leaves of an
equal-depth full-branching tree.** The whole implementation's expected-linear
bound remains open. Cache latency cannot invalidate this unit-cost theorem;
it changes the relationship between this work ledger and physical runtime.
