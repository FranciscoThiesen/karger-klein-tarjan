# Which KKT theorem can I use today?

The finite model now derives the sampling bound from graph connectivity, proves minimum sampled weight, and charges the median-table build and compressed verifier search loops on the same component forest. Its final recursive theorem bounds expected work by

$$
(8c/7)m+(46c/7)n,\qquad c=r+4a+31.
$$

Here a bounds the word operations in one search-loop body. The coefficient 31 comes from the existing median-table charging convention. The parameter r is the outstanding uniform local-work bound per input item for everything outside both ledgers. These numbers have no units of seconds. The blanket substitution for the loop allowance is conservative. [Integrated theorem](../../lean/kkt_recurrence/VerifierRecurrence.lean)

| Layer | What Lean checks | Interface to the executable |
|---|---|---|
| Sampling | Each coin's conditional hit chance is p. A successful eligible edge spends one component. The canonical forest spans every sampled prefix without cycles. Its expected survivor count is at most q/p. | Supply the ideal conditional distribution or develop a weaker expected-size bound for the actual sampler. Strict order is represented by list position. The production verifier must implement that same order. |
| Forest optimality | Prefix dominance bounds how many cheap edges any acyclic sampled competitor can accept. Expressing weights as a starting weight plus successive increments proves minimum total weight over spanning subforests. Strictly increasing weights make the membership mask unique. This transfers the light-edge bound to any correct sampled MSF. | Identify the recursively returned forest and its original IDs in the parent graph. The cost of sorting edges in this conceptual proof scan is absent from the executable because the solver uses its recursive sample MSF. |
| Table build | A previously filled mask supplies each upper median. There is one fill per nonzero mask. Initialization and the explicit word ledger cost at most 31L for L leaves on the modeled forest. | Charge allocation, lifetime and any additional writes separately. Establish the reducer's equal-depth, full-branching tree shape and the leaf budget. |
| Verifier search | At finite word width, the exact carry expression cannot create more candidates than propagated request bits. A parent clears and ORs child masks. The modeled whole-tree traversal executes at most 2L+2R search iterations for R registered requests, including duplicates. | Map the indexed C++ forest and registration arrays to this tree and its request lists. Establish the signed arithmetic/shift bounds, lookups, and correctness of the answers used for heavy-edge marks. |
| A complete recursive call | Given the same tape-to-children correspondence, the two expected edge budgets follow from sampling. An induction over a decreasing vertex rank bounds the full recursion, including correlated children. | Supply the quartering and per-outcome child bounds, L≤n, R≤2m, a price per loop, and a linear charge for the remaining operations. Charge fixed empty-public-call overhead separately. |

**How the charges compose.** With a forest per invocation, sum the proved search bound over components. Its loops cost at most a(2L+2R). The registration and leaf budgets give a(2n+4m), at most 4a(n+m). A median ledger at most 31L adds at most 31(n+m). If everything else costs at most r(n+m), the local allowance is c(n+m). The sample and continuation child edge means are at most m/8 and 2n, and each child's vertex mean is at most n/4. The two affine inequalities in the post then give the stated coefficients. Each interface is a hypothesis visible in the theorem type. [Ideal tape correspondence](../../lean/kkt_recurrence/SampledRecurrence.lean) · [Full recursion](../../lean/kkt_recurrence/ExpectedWork.lean)

**Why the seed issue remains.** A uniform 32-bit seed cannot exactly realize the full support of 33 independent binary decisions with any 0<p<1. That support result leaves open weaker bounds on this generator's particular workload. The clean theoretical target is a costed solver parameterized by a fresh-coin source. To verify the actual binary one could instead prove conditional mean bounds under a specified input/seed distribution, or charge random-bit acquisition for a different sampler. A fixed benchmark seed samples neither of those expectations.

**Where to work next.** Establish a representation relation between the C++ reducer's arrays and the typed tree, and count emitted request entries from their edge origins. Prove correctness of the path answers, including component partitioning and disconnected sampled forests. Account for LCA setup, traversals, copies, initialization, allocation and vector growth under a stated word-RAM model. Finally relate the input domain, recursion, ID preservation and randomness to the C++ API. A proof-generating frontend or verified rewrite can help with program correspondence, provided its source semantics and cost preservation cover the emitted code. The current modules are hand-written Lean models. The checked bit-vector statements are extensional cost ledgers, independent of Lean evaluator runtime.

Two research precedents illuminate these choices. SampCert separates probabilistic semantics from the external randomness implementation. Expectation-based resource verification treats expected costs as program quantities that can be bounded compositionally. The project currently uses a finite coin-tape interpreter, explicit ledgers and kernel-checked induction in pinned Lean 4.24.0. [SampCert](https://doi.org/10.1145/3729294) · [Mechanized foundations for probabilistic verification, ITP 2026](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.ITP.2026.29)

The combined build passed on 19 November 2026. Lean reported dependencies for **79 declarations**, up from 43 in the preceding receipt.

**Reproduce.** Install the toolchain specified in the Lean project and fetch the pinned mathlib dependencies and cache. In a checkout of the measured research branch run the following, choosing a fresh output directory. The checker builds the default targets, verifies source and dependency hashes, and examines every requested axiom report. It allows only the three standard dependencies `propext`, `Classical.choice` and `Quot.sound`. [Build receipt](../../lean/kkt_recurrence/verification-2026-11-19/VALIDATION.json) · [Search walkthrough](../../lean/kkt_recurrence/STATUS_SEARCH.md) · [Sampling walkthrough](../../lean/kkt_recurrence/STATUS_SAMPLING.md)

```sh
cd lean/kkt_recurrence
lake exe cache get
python3 check_proofs.py --output /tmp/kkt-proof-review
```
