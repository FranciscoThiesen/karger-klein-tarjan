# Could Lean establish KKT's expected linear complexity?

Yes: Lean can check an expected-work theorem for a precise KKT model. That would be useful here because the sampling assumptions, verifier amortization, graph domain and cost accounting would become explicit obligations. It would not, by itself, prove that this C++ program has linear CPU time or wall time. The practical first milestone is a theorem about a cost-instrumented algorithm with ideal random samples, followed by a separate implementation correspondence argument.

This is a source proposal, dated 1 November 2026, against repository HEAD `1d3fbaec27a1e5fe129ab490e4dc4804a4998073`. No Lean/Lake executable was found in PATH, `~/.elan`, the standard Homebrew binary locations, or the inspected Desktop/package roots. No installation, Lean invocation, compilation, benchmark or dependency download was performed. The accompanying [Lean source](../../lean/kkt_recurrence/KKTRecurrence.lean) is **prepared and unverified**; its small conditional arithmetic proof is not a completed KKT formalization. [The preparation record](../../lean/kkt_recurrence/PREPARATION.json) binds the inspected sources and tool inventory.

The target must be named precisely. The [selected source audit](../prefix-label-depth/ALGORITHM_AUDIT.md) concerns the assertions-on prefix/composed/packed policy derived from `031062b944b6d060b7549f2d1a0925c8343e5d20`, with retained parallel edges and sampling probability **1/8**. The current [driver](../../kkt/kkt.cpp) also has opt-in two-round fusion. Neither target is the public default. The proof should initially retain loop-free undirected inputs, distinct weights, unique IDs and the represented integer/shift domain; an extension to ties needs a consistent total edge order across contraction, sampling and verification.

## The recurrence and its constants

Write `m,n` for the current graph size, `v` for vertices after two contractions, and `S,L` for the sampled and retained F-light children. Under the graph invariants and ideal independent Bernoulli sampling with fixed `0<p<1`, the required size facts are

\[
v\le n/4,\quad \mathbb E[m_S]\le pm,\quad
\mathbb E[m_L]\le v/p\le n/(4p),\quad
n_S,n_L\le n/4.
\]

The light-edge estimate comes from the sampling lemma, which requires `F` to be an actual minimum spanning forest of the sample; a merely acyclic approximate forest is insufficient. The original paper states the lemma for independent edge sampling and uses two Borůvka rounds in its recursive algorithm. Retained multiedges and the selected verifier still require their own correspondence proof. [Karger–Klein–Tarjan, Lemma 1 and Sections 3–4](https://people.csail.mit.edu/karger/Papers/mst.pdf).

Suppose the **nonrecursive charged work**, including the verifier, is at most `c(m+n)`. A uniform induction hypothesis for every smaller child graph is `E[T] ≤ a m + b n`. Linearity of expectation then gives

\[
\mathbb E[T(G)]\le(c+ap)m+
\left(c+\frac{a}{4p}+\frac b2\right)n.
\]

Thus sufficient coefficient conditions are `a(1−p)≥c` and `b/2≥c+a/(4p)`. Taking equality yields

\[
a=\frac c{1-p},\qquad b=2c+\frac c{2p(1-p)}.
\]

| Ideal sampling probability | Sufficient affine bound |
| --- | --- |
| `p=1/2` (paper's presentation) | `2c m + 4c n` |
| `p=1/8` (selected implementation's predicate) | `(8c/7)m + (46c/7)n` |

These constants describe an upper-bound proof with a common local-work constant, not predicted instruction or runtime coefficients. The eighth-sampling result also agrees algebraically with the audit's coarse edge-volume bound `8m/7+32n/7` plus total vertex volume `2n`. The three supplied Lean lemmas state only this arithmetic closure, including both specializations. They do not assert that the four size premises or local-work premise hold for the C++ program.

To turn that step into a theorem, induct strongly on the current vertex count, uniformly over all admissible graphs and reachable histories. Every nonterminal child has strictly fewer vertices after two contractions; terminal branches need an explicit bound covered by the chosen `c`. The two children's sizes are correlated, which is harmless for summing expectations. Fresh future coins must have the required conditional distribution. One must apply the affine bound *inside* expectation, not replace a nonlinear `T` by `T(E[m],E[n])`. Finite-support sampling at each node and the decreasing vertex measure give a direct finite construction, avoiding an unproved integrability assumption. An alternative is a fuel-indexed proof plus a termination/stabilization theorem.

There is a small base-case accounting issue worth preserving: a literal empty C++ call has nonzero overhead while `m+n=0`. Charge empty-child return overhead to its parent in the internal work model and add a constant for the public empty call, or state the final API bound as `K(1+m+n)`. Do not silently assert that an empty machine call costs zero.

## What must actually be formalized

| Obligation | Concrete source connection and remaining boundary |
| --- | --- |
| Graph and MSF correctness | Define multigraph records, edge identity, distinct-weight order, selected edge sequence/set and disconnected forests. Prove contraction safety, isolate removal, sample forest correctness and heavy-edge filtering. Existing oracle tests cover examples; they are not universal proofs. |
| Two contractions shrink vertices | Each surviving component contains at least two active vertices per round; loops and inactive components are removed. For fusion, prove the virtual first quotient and final ordered quotient match two calls before reusing the same size theorem. |
| Sampling lemma | Model independent Bernoulli coins, then prove the light-edge expectation (for example by the weight-ordered Kruskal exposure argument). Threaded `mt19937` and the [low-bit predicate](../../kkt/experimental_eighth_sampling.hpp) do not supply this theorem. A fixed seed is deterministic; choosing a seed uniformly from a finite state space is not an infinite iid coin stream. |
| Linear work per node | Prove counted array accesses, edge/vertex scans, allocation initialization, copies and assertions cost `O(m+n)` in the stated model. Establish the selected verifier's full-branching-tree size, median-table bound, amortized path requests and blocked RMQ preprocessing. Assuming this bound without proving it leaves the main implementation question open. |
| Total expected work | Combine those results with termination and the recurrence above. A cost monad can return `(answer, chargedSteps)` so the cost cannot be disconnected from the modeled computation. The current 65 overlapping counters are not a complete or disjoint cost semantics. |
| C++ refinement | Relate modeled records/IDs/array bounds and evaluation order to the selected macros, mutable vectors, alias/lifetime behavior and assertions; account for integer overflow and library calls. The public `unordered_set` conversion needs a stated hashing/ID-domain bound or a separate output contract. A manually translated Lean model plus tests alone leaves this correspondence unproved. |

For the verifier, the [existing audit](../prefix-label-depth/ALGORITHM_AUDIT.md) is a useful lemma checklist, not a substitute for Lean proofs. In particular, “balanced tree” alone is too weak for the median-table bound; the caller's equal-depth, full-branching construction is important. Generic helper tests on other tree shapes establish different facts. The fixed 64-bit fast path and its fallback must both be covered. An asymptotic family also needs a word-RAM abstraction whose word size can represent the input, with a separate finite-domain refinement to the actual 32/64-bit implementation.

## Available formalization tools

Lean's kernel checks a proposition represented by a proof term; the proposition's correspondence to the intended algorithm still needs human review. Its documentation recommends inspecting `#print axioms`, including dependencies, to distinguish ordinary logical axioms from admitted proofs or extra assumptions. The supplied source includes those checks; none has been run. [Lean proof validation](https://lean-lang.org/doc/reference/latest/ValidatingProofs/).

Mathlib supplies finite probability distributions, Bernoulli construction and sequential composition through `PMF.bind`. These are suitable building blocks for a finite randomized graph model. General integration is available too, but real-valued expectation must not be used without the appropriate finiteness/integrability argument. A finite sum of nonnegative costs is a simpler first target. [PMF constructions](https://leanprover-community.github.io/mathlib4_docs/Mathlib/Probability/ProbabilityMassFunction/Constructions.html), [PMF monad](https://leanprover-community.github.io/mathlib4_docs/Mathlib/Probability/ProbabilityMassFunction/Monad.html), [integration library](https://leanprover-community.github.io/mathlib4_docs/Mathlib/MeasureTheory/Integral/Bochner/Basic.html).

SampCert is a concrete Lean/mathlib project verifying randomized algorithms and distributions. It demonstrates feasibility of probabilistic formalization, not an existing KKT cost proof. Lean's current experimental `vcgen` can generate obligations for programs supplied with weakest-precondition specifications; it does not infer a C++ cost model or sampling lemma. [SampCert](https://github.com/leanprover/SampCert), [Lean `vcgen`](https://lean-lang.org/doc/reference/latest/The--vcgen--tactic/).

Explicit cost instrumentation is an established approach in proof assistants: a primary Coq library counts abstract steps in a monad. This is a design precedent, not a Lean dependency or automatic port. I have not established that a maintained, ready-made Lean library already contains the required KKT graph/sampling/cost development. [McCarthy et al., internal verification of running times](https://doi.org/10.1016/j.scico.2017.05.001).

The smallest useful sequence is: check the supplied arithmetic source in a pinned Lean/mathlib environment; formalize the finite random recursion and contraction/sampling lemmas; prove the selected verifier and per-node work bound; then address C++ correspondence. A checked first milestone should be called **conditional recurrence closure**, not “KKT is verified.” A complete abstract expected-linear theorem would coexist with rising cycles per operation, cache/TLB effects, scheduling and the measured finite-range timing fits. None of those hardware facts follows from a unit-cost RAM theorem.
