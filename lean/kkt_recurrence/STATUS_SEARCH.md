# Charging every median search in the verifier

Start with seven candidate depths. The upper median is candidate number four.
The two updates keep three or four depths. With two candidates, the pivot is
the second and either update keeps exactly one. A singleton exits the loop,
and a zero input returns before any median lookup. This explains one query.
Bounding a whole traversal requires a second argument, because a single
request can propagate up many tree levels.

[SearchRefinement.lean](SearchRefinement.lean) reads the actual array produced
by the existing upper-median table model. For a nonempty width-bounded mask
with k set bits, the low update retains floor(k/2) and the high update retains
k − floor(k/2). Each weight comparison can take either branch. The model proves
termination for all choices and counts at most ceil(log₂ k) loop iterations
for each nonempty mask. It counts zero for an empty mask.

[DownRefinement.lean](DownRefinement.lean) uses the fixed-width add, bitwise
AND, OR, complement and XOR from the compressed verifier's `down(a,b)`. Read
the bits from low to high. An input bit in a sets a pending carry. A bit in b
emits that carry and consumes it. If a is also set at the same position, a new
carry remains pending. Lean proves, for every prefix, that its emitted bits plus
the pending carry are bounded by its input a bits. Thus the output of `down`
contains at most as many candidates as the propagated request mask a.

[PropagationCost.lean](PropagationCost.lean) starts with a list of requested
depths at every vertex, including duplicates. The local OR coalesces repeated
depths. A parent clears its own depth from the propagated masks of its children
and ORs them into its own mask. Clearing can only decrease the count. An OR
has at most as many bits as its two inputs combined. This bounds a node's
propagated bits by the number of requests anywhere in its subtree.

At level i above the leaves, each node has at least 2ⁱ leaves below it. The
local search cost obeys 2ⁱ · iterations ≤ i · 2ⁱ + candidate count. Summing over
disjoint children charges at most i · L + R on this level after scaling, where
L counts leaves and R counts all requested-depth entries. Dividing back by 2ⁱ
and summing levels gives at most 2L + 2R iterations. Lean independently checks
that this sum counts all loop bodies in a direct root-and-children traversal.

The public theorem `KKTPropagationCost.traversal_loops_le_linear` accepts any
annotated equal-depth tree with at least two children at every internal node.
The effective width can vary with the input. Each requested depth fits the word.
Each vertex may carry any incoming path-state word and any pivot-comparison
function. This generality suffices for the cost result even though the
mathematical model does not reconstruct the C++ path array or certify
answers to path-maximum queries. The lookup in the model refers extensionally
to one completed table. The production implementation builds that table once,
and its separate initialization and fill costs have their own theorems.

For the production cost result one must still establish the reducer's
representation invariants (indexed forest is the modeled equal-depth tree),
request and leaf counts in terms of that verifier call's graph, and bounds for
every remaining phase. BitVec addition is modular. Relating it to C++ signed
arithmetic also requires defined expressions in the supported domain. For
nonnegative input masks a and b with clear sign bits, a | ~b is negative.
Adding that signed word to a nonnegative a stays within signed range. Shift
counts, array bounds, and preservation of these input constraints still belong
to the C++ correspondence proof. Wall time per indexed access is an independent
measurement question.

The three modules print dependencies for 15 audited declarations. Each was
checked with the project's pinned Lean 4.24.0 and mathlib. Their dependencies
use the standard Lean axioms `propext`, `Classical.choice`, and `Quot.sound`.
