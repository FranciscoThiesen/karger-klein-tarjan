# The checked Lean result

The original [standalone recurrence proof and compiler receipts](https://github.com/FranciscoThiesen/karger-klein-tarjan/tree/016534527d8d2606c06e7ff205ae05330d018299/lean/kkt_recurrence) are public at commit `01653452`. The expanded **15 November proof project**, explanations, referenced C++ snapshots and receipts are in [this download](lean-implementation-proof.zip). The broader native experiment and blog remain in the local research checkout.

Checked with Lean 4.24.0 and mathlib commit
`f897ebcf72cd16f89ab4577d0c826cd14afaafc7` on 15 November 2026. All 43 printed
declarations depend only on the ordinary logical axioms `propext`,
`Classical.choice` and `Quot.sound`; none uses an admitted proof or a custom
KKT axiom. The original ten-declaration recurrence build was checked on 5 November;
the new receipt binds all six modules and the referenced C++ source hashes.

Download these nine files into one directory, or extract the proof archive:

- [KKTRecurrence.lean](KKTRecurrence.lean)
- [ExpectedWork.lean](ExpectedWork.lean)
- [MedianTable.lean](MedianTable.lean)
- [FullBranchingCost.lean](FullBranchingCost.lean)
- [ImplementationWork.lean](ImplementationWork.lean)
- [PathSearchBudget.lean](PathSearchBudget.lean)
- [lean-toolchain](lean-toolchain)
- [lakefile.toml](lakefile.toml)
- [lake-manifest.json](lake-manifest.json)

With Lean's toolchain manager installed, run `lake exe cache get`, then
`lake build` in that directory. The compiler, mathlib revision and transitive
dependencies are pinned. Dependencies and compiled outputs are not part of
these downloads.

The first file checks the affine arithmetic step for general sampling
probability and the half/eighth specializations. The second defines a finite,
well-founded randomized cost recursion and proves the full affine expected-work
bound by strong induction. Child outcomes can be correlated. The local-work
and expected child-size bounds remain explicit hypotheses.

The four new modules establish the following; `L` counts tree leaves and `R`
counts registered ancestor-path requests:

- The actual bitwise median recurrence, maintained highest-bit state, safe
  array addresses and correctness of the complete ascending table fill.
- A structural bound `2^(h+1) ≤ 2L` for table entries, with arbitrary branching
  of at least two and equal leaf depths. The initialization/loop ledger is
  bounded by `31L`; fixed setup and allocation are accounted separately.
- Composition of that ledger into the conditional expected-work theorem,
  leaving the remaining local-work bound explicit.
- A linear total search budget, at most `2L+2R` iterations, from candidate
  halving and per-level request mass. The typed-tree theorem also charges
  fixed work per vertex and includes every level.

These are algorithm-model and cost-ledger proofs. No C++ refinement, sampling
lemma, complete verifier-work theorem, machine-integer safety proof or PRNG-law
correspondence is complete. In particular the actual `down` bit expression and
request propagation have not yet been connected to the search-budget premises.
The archive contains detailed boundaries and the next concrete obligations.

At probability 1/8, the sufficient budget is `(8c/7)m + (46c/7)n` under those
premises. The coefficients are proof budgets, not measured runtime constants.
Empty-call overhead must be charged separately.

Additional results check the triangular all-colliding-bucket count and its
lack of a uniform linear bound in the unbounded natural-number model; the
transfer from linear work to linear cost under a uniform per-operation bound;
and the impossibility of a deterministic 32-bit seed covering all 33-bit
patterns. Repeated operations are indexed by their occurrences in the cost sum.

The native hash-table witness supplies the code-to-model evidence for its
specific library loop. It is not automatically extracted C++ verification.
Actual 32-bit edge IDs impose a finite range on the witness. The seed theorem
identifies a probability-model boundary and does not prove a PRNG slowdown.
The bounded-cost theorem means that varying cache latency alone does not
establish asymptotic nonlinearity.

The old prepared eighth-sampling script initially failed to compile in two
tactic steps. Explicit rational normalization repaired the proof scripts
without changing their statements. Initial failure logs, final build output,
source hashes and independent review are retained in the research repository
under `lean/kkt_recurrence/verification-2026-11-05/` and
`docs/complexity-proof/`. These downloads contain the final checked sources.
