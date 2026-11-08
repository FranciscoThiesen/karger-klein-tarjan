# What the implementation's complexity claim actually requires

**7 November follow-up:** the [output and representation study](../output-refinement/RESULTS.md)
implements the vector API proposed below, checks its actual Google Benchmark
fits on the collision witness, and investigates tied weights and full-cost
locality changes. The 5 November observations below retain their original scope.

5 November 2026. The new evidence identifies a genuine quadratic public-output
case and experimentally moves a memory-cost transition. They are different
phenomena. Neither the Google Benchmark label nor cache-cost variability alone
establishes an asymptotic `N log N` bound for the repaired internal algorithm.

## A concrete failure of the generic API assumption

`kkt()` computes selected edge IDs in a vector, then inserts them into a default
`std::unordered_set<int>`. On the inspected libc++, integer hashing and bucket
selection allow distinct IDs to occupy the same bucket. A star with `k` edges,
IDs `0,b,2b,...,(k-1)b`, and distinct weights forces exactly `k(k-1)/2` existing-node
visits during that output conversion; `b` is the reserved bucket count.

At 8,192 edges, the actual instrumented library executes **33,550,336** visits.
Dense-ID twins execute zero. Both tested builds return the exact MST, perform
one contraction, and invoke neither sampling nor verification. The contraction
still visits 8,192 edges. These are operation counts, not fitted timings.

![Counted work in the collision witness](figures/hash-output-work.png)

The API header already qualifies its complexity with constant-time hashing.
This construction violates that extra assumption. It is an output-container
issue, not a defect in the paper's sampling theorem or a laptop limitation.
The finite examples fit signed 32-bit IDs; the unbounded quadratic theorem is
about the corresponding growing-word model. A vector-returning interface could
expose the existing internal result without this hashing assumption. We have
not changed production APIs or benchmark output contracts in this study.

The measured dense fixed-density inputs cannot produce these growing collision
chains. Therefore this witness does **not** explain their Google Benchmark fits.
[Witness, exact SDK instrumentation and retained runs](../../benchmark/complexity_witness/README.md).

## The dense-workload bend moves with the accessed representation

The first-contraction replay keeps the graph, edge order, component values,
map allocation, and emitted kernel fixed. It changes only the physical placement
of map entries and the corresponding encoded indices. In this family, one quarter
of vertices receives 98.828125% of map reads. Packing that quarter reduces its
occupied lines from 2,048 to 512 at 65,536 vertices: 256 KiB to 64 KiB, while the
full map remains 256 KiB in both placements.

Two oppositely ordered campaigns, each with seven sizes and two seeds, give
**0.348–0.370 times the original CPU cost** at that size. Instructions differ
by less than 0.027% across all mapped-loop placement pairs. A predecoded control that never
reads the map has no comparable gain. The steep increase shifts toward larger
graphs, as predicted before timing.

![Packing shifts the cost transition](figures/hotset-transition.png)

The advantage disappears at large sizes. In the reversed 1M-vertex observations,
packing is 1.6–6.5% slower on CPU time. All observations remain in the plots and
tables. This intervention postpones an expensive access regime; it is not a
whole-solver optimization, and encoding costs were outside observation.

Both captures passed native output oracles and continuous-clock/lifecycle
checks. Their 560 calls include 112 warmups. An independent reader recomputed
2,512 numeric cells directly from raw records. The host had background activity;
quietness, affinity and cache residency were not certified. Setup and validation
also influence cache state. Packing cochanges line utilization, translation
locality and prefetch opportunities, so the result identifies an access-layout
mechanism without assigning a particular miss rate or cache level.
[Full protocol, unpooled results and limitations](HOTSET_RESULTS.md).

## What Lean now checks

The pinned Lean 4.24.0/mathlib project checks ten declarations, with no admitted
proofs or additional axioms beyond the ordinary logical foundations reported by
Lean. A separate root invocation recompiled the actual repository sources.

- A well-founded finite-outcome recursive expected-cost model, with the full
  affine bound proved by strong induction. At sampling probability `1/8`, the
  sufficient bound is `(8c/7)m + (46c/7)n`, conditional on the supplied child-size
  and local-work bounds. Empty public-call overhead is charged separately.
- The exact triangular collision-chain cost, and its lack of a uniform linear
  bound in the abstract unbounded natural-number model.
- A uniform upper bound on each operation's cost transfers a linear operation
  bound to a linear total-cost bound. Identical latency for every operation is
  unnecessary.
- A deterministic 32-bit seed cannot cover all 33-bit patterns. This cardinality
  result exposes a boundary of the ideal independent-sampling model; it is not
  evidence that the PRNG causes the measured slowdown.

The initial compiler invocation rejected two tactic steps in the old eighth-
sampling script. Explicit rational normalization repaired them without changing
the theorem statements. The failed run is retained alongside the successful one.
[Proof sources, pins, commands and precise scope](../../lean/kkt_recurrence/README.md).

No Lean theorem yet connects the graph implementation, sampling lemma, verifier
amortization, allocator/library work or C++ semantics to that abstract cost model.
The checked recurrence makes those missing premises explicit; it does not supply
them automatically. [Implementation audit](IMPLEMENTATION_AUDIT.md) and
[independent review](INDEPENDENT_REVIEW.md).

## What the laptop does—and does not—invalidate

The [original paper](https://people.csail.mit.edu/karger/Papers/mst.pdf) analyzes
a unit-cost random-access machine and independent edge sampling. Its expected
work argument does not promise constant measured nanoseconds per represented
item across different memory regimes.

The observations invalidate a single flat time-per-item approximation over this
range. They do not show that memory-access cost grows without bound with `N`.
Indeed, the mapped loop approaches a plateau, and the checked bounded-cost lemma
explains why varying but uniformly bounded costs can still preserve linear
asymptotic growth. Finite RAM and fixed-width IDs require a stated modeling
boundary; they do not uniquely disqualify KKT.

The supported diagnosis is therefore: **a removable hashing assumption at the
public API, and size-dependent cost of indexed access on the dense workloads**.
We have not found an obligatory internal logarithmic work term on the inspected
default or selected paths. We have also not attributed every part of the whole
solver's curvature to one array. A claim that KKT fundamentally cannot be linear
on a laptop would go beyond both the measurements and the proof.

Historical families in which KKT beats compacting Borůvka remain a separate
finding: structured weight order can keep the residual graph expensive for
repeated contraction while sampling removes most of it. The controls and
Kruskal's wins are retained in [where KKT thrives](../causal-scaling/WHERE_KKT_THRIVES.md).

## Publication scope

The [standalone checked Lean project](https://github.com/FranciscoThiesen/karger-klein-tarjan/tree/016534527d8d2606c06e7ff205ae05330d018299/lean/kkt_recurrence) is published on `codex/kkt-checked-cost-model` at `01653452`, with the remote commit verified. This full investigation, its raw captures and the updated blog are retained in local research commits on `codex/kkt-lean-complexity`. The focused proof push introduces no rendered HTML or older benchmark archives.
