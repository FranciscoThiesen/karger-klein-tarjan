# Checked KKT cost model and verifier obligations

**21 November 2026.** The [registration model](Registration.lean) checks the exact logical request count and its correspondence to per-vertex depth rows. The [build receipt](verification-2026-11-21/VALIDATION.json) covers 86 declarations. The [proof map](../../docs/kkt-blog-2026-11-19/PROOF.md) includes the finite cross-check against the C++ verifier and reproduction commands.

**19 November 2026.** This build checks 79 printed declarations. The ideal finite sampling bound now holds for any correct sampled MSF with strict weights. A combined theorem charges the median table and the modeled verifier traversal, then derives the expected cost of the recursive model. The C++ correspondence, residual cost and randomness premises are listed in the [proof map](../../docs/kkt-blog-2026-11-19/PROOF.md). See the [November 19 validation receipt](verification-2026-11-19/VALIDATION.json). The entries below describe earlier editions.

**Extended on 15 November 2026 with four checked modules.** The
[new validation receipt](verification-2026-11-15/VALIDATION.json) binds the
proof sources, pinned dependencies, referenced C++ source and axiom reports.
The new results verify an executable median-table model, derive its linear
word-RAM ledger from full branching, and prove a conditional linear total
budget for the verifier's binary searches. The full C++ refinement remains open.

**Checked on 5 November 2026 with Lean 4.24.0 and mathlib v4.24.0.**
The [validation record](verification-2026-11-05/VALIDATION.json) binds the exact
sources, dependencies and [successful Lake build](verification-2026-11-05/project-build.stdout).
All ten printed declarations depend only on `propext`, `Classical.choice` and
`Quot.sound`. There are no admitted goals or custom axioms in these sources.
This is not a verified C++ implementation or a proved KKT sampling lemma.

## The new implementation obligations

- [`MedianTable.lean`](MedianTable.lean) proves the actual bitwise expression's
  meaning, highest-bit maintenance, array access bounds, and correctness of the
  complete ascending array fill. The specification's set-bit lists are never
  enumerated by the modeled fill. There is exactly one body iteration per
  nonzero mask. An explicit word-operation ledger costs at most 14 per body,
  plus all initialization writes and the final guard. Fixed setup and allocation
  are outside that ledger; this is not Lean evaluator or compiled C++ cost.
- [`FullBranchingCost.lean`](FullBranchingCost.lean) derives `2^h ≤ leaves`,
  `nodes < 2*leaves`, the level populations and their sum, and the linear table
  budget from an equal-depth, arbitrary-arity full-branching tree type. The
  correspondence with C++ tree construction is not assumed to be verified.
- [`ImplementationWork.lean`](ImplementationWork.lean) combines the actual
  median ledger with the structural bound: initialization and loop work are
  at most `31*leaves` under the stated charging convention. It incorporates
  that result into the full expected-work recurrence. Every other local cost,
  the leaf budget and the sampling bounds remain explicit hypotheses.
- [`PathSearchBudget.lean`](PathSearchBudget.lean) proves a halving search's
  logarithmic iteration bound and sums those searches across tree levels to
  get at most `2L+2R` iterations. Its tree corollary also charges fixed work per
  vertex. Request propagation, candidate-mask semantics and actual search-trace
  correspondence remain unproved. Levels run upward from leaves, including
  all `H+1` levels for maximum depth `H`.

See the [median proof explanation](../../docs/complexity-proof/MEDIAN_TABLE_PROOF.md)
and [path-search explanation](../../docs/complexity-proof/PATH_SEARCH_PROOF.md).
These are local proof advances, not a proved end-to-end C++ complexity theorem.

## The original recurrence verification

[`KKTRecurrence.lean`](KKTRecurrence.lean) checks the affine arithmetic step and
its half- and eighth-sampling specializations. The original prepared file did
not compile: `linarith` could not normalize two rational-division expressions
in the eighth-sampling proof. Explicit normalization repairs those tactic steps
without changing the theorem statements. The original failed run is retained in
[`original-check.stdout`](verification-2026-11-05/original-check.stdout); its
`sorryAx` diagnostic belongs to a failed compilation, not the final proof.

[`ExpectedWork.lean`](ExpectedWork.lean) adds a recursive model with finite joint
outcomes, nonnegative normalized probabilities, nonnegative local costs, and
strictly decreasing vertex ranks. Lean checks termination and the full affine
bound by strong induction, including the finite sums of correlated child costs.
The expected child-size bounds and the linear nonrecursive-work bound remain
explicit hypotheses. No independence between the two children is needed for
addition of expectations. The intended KKT instantiation uses `0 < p < 1`;
the general arithmetic lemma deliberately states only the inequalities it needs.

For the selected eighth-sampling policy, the sufficient budget is
`(8c/7)m + (46c/7)n`, provided every local call costs at most `c(m+n)` and the
required mean-size bounds hold. The proof therefore identifies exactly where an
unaccounted superlinear library operation would invalidate the implementation
argument. Empty-call overhead must be charged to the parent or added as a
constant to the public bound.

Additional checked results establish:

- The all-colliding chain walk has `n(n-1)/2` previous-node visits and no uniform
  linear bound in the unbounded natural-number model. Applying that model to
  libc++ requires the separately inspected bucket-walk correspondence. Actual
  fixed-width edge IDs limit the realizable input sizes.
- A uniform upper bound on each operation's cost preserves a linear total-cost
  bound. Equal cycle costs are unnecessary. The finite set in
  `sum_cost_le_uniform` indexes **operation occurrences**, such as positions in
  an execution trace, so repeated operations are counted separately.
- A deterministic 32-bit seed cannot cover all 33-bit sampling patterns. The
  probability argument connecting this cardinality fact to nondegenerate iid
  Bernoulli sampling is separate. It does not prove PRNG-induced slowdown.

## Reproduce

With Lean's toolchain manager installed, run:

```sh
cd lean/kkt_recurrence
lake exe cache get
lake build
```

To retain a machine-readable receipt as well, choose a new output directory:

```sh
python3 check_proofs.py --output /tmp/kkt-lean-validation
```

The checker runs the complete build, checks every printed transitive axiom
report against the standard Lean axioms, rejects warnings/admissions, verifies
dependency revisions and source stability, and writes source/log hashes. An
optional `--build-dir` keeps dependencies in a separate project directory;
`--lake` selects the pinned Lake executable when it is not on PATH.

`lean-toolchain`, `lakefile.toml` and `lake-manifest.json` pin the compiler,
mathlib commit and transitive dependency commits. Dependencies and compiled
outputs belong under the ignored `.lake/` directory. This run instead used a
temporary project with the same sources and pinned manifests; no toolchain or
compiled library was added to the repository. The official native arm64 release
archive's SHA-256 was checked against its GitHub release metadata. Mathlib's
official precompiled cache supplied dependencies; the final declarations were
elaborated and checked using Lean's ordinary default trust settings.

The final `project-build.*` logs are authoritative. The separately retained
`intermediate-ExpectedWork.*` logs predate the final collision-growth lemma.
Historical `PREPARATION.json` and source-review records describe the earlier
uncompiled state and remain unchanged. The previous feasibility proposal is
useful for the remaining graph, sampling, verifier and C++ proof obligations;
its old statement that Lean was unavailable is superseded by this verification.
