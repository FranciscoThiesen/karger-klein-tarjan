# Why linear KKT work does not guarantee a practical win

**Historical scope.** This note predates the [fresh-seed eight-solver confirmation](../../benchmark/results/all-solver-frontier-2026-11-15/README.md). See the [current proof and hardware synthesis](../kkt-blog-2026-11-19/POST.md) for the subsequent results.

15 November 2026. This analysis reconciles existing measurements, current
source, and the proof boundary. It adds no timing observations or new curve fit.

## Do we have a family that beats every implementation?

**Not yet under the strongest measured comparison.** The
[competitive audit](COMPETITIVE_SCOPE_2026_11_15.md) found no family/size case
whose pooled paired medians beat all five controls on both clocks across 172
case/variant configurations in eleven archived six-solver studies. Two
individual graph instances narrowly win against all controls; their companion
instances lose. The older bipartite result omits a later strong contraction
control and does not settle the stricter question.

The closest recorded cases are distance-ranked leaf/core graphs:

- `n=131,072, m=16n`: KKT trails Kruskal by about 0.93%, while beating the other
  four controls by paired medians.
- `n=262,144, m=32n`: KKT trails Prim by about 2.06%, while beating the other
  four controls in every recorded paired trial.

These are promising search regions, not robust victories or extrapolated
crossovers. They use October builds. A new comparison must use current code,
fresh graph and sampling seeds, matched output contracts, and strong controls.

There is a concrete fairness issue to address before such a rerun: the selected
November KKT uses packed minima, composed quotient maps and fused contraction,
while `benchmark/retention_boruvka.hpp` still calls the wrapper dispatching to
`retain_parallel_step_policy<false>`. Reusable contraction improvements must be
available to the continuation control too. An old shared-kernel comparison does
not automatically establish fairness for a newer KKT build.

## What bends the measured curve?

The [current vector-solver refresh](../hardware-refresh/RESULTS.md) uses one fixed
revision and configuration, three families with `m=32n`, two graph seeds and
both size orders. From 16K to 1M vertices:

| Quantity, normalized by N=m+n where applicable | Endpoint increase |
| --- | ---: |
| Instructions/N | 0.8–2.2% |
| Counted cycles/instruction | 49.9–59.0% |
| Process-CPU time/N | 52.2–60.2% |

The counted-cycles/CPU-time ratio barely changes over those endpoints, and
plain calls reproduce the timing bend. These coherent observations support
**execution-cost growth with little instruction-volume growth** on those
inputs. They do not prove linear work on all graphs or identify the physical
cause of every additional cycle. The runs use a fixed sampler seed, not an
estimate over the ideal independent sampling distribution.

The [hot-entry intervention](HOTSET_RESULTS.md) establishes one actual mechanism.
In a map-reading kernel replaying a production contraction trace, packing the
frequently used entries changes neither graph values, read count, emitted loop,
nor allocation sizes. At 64K vertices it changes the hot footprint from 2,048
cache lines to 512 and reduces CPU cost by roughly 63–65%, with essentially
unchanged instruction counts. The slowdown moves to larger sizes. A control
that never reads the map lacks that large improvement.

That identifies accessed-data locality as causal in this kernel. It does not
isolate L1 versus L2 versus TLB events, nor attribute a percentage of the whole
solver's curve to the map. Packing changes cache-line utilization, page footprint,
address indexing and possible prefetch behavior together. Its encoding was
outside the diagnostic timer; charging full preparation in a general solver
layout did not reproduce the kernel's large gain. Those failed optimizations
are retained in the [output-refinement report](../output-refinement/RESULTS.md).

No complete cache/TLB/stall-event attribution has been obtained. Instruction
mix, dependencies, branch prediction, allocator behavior and interference can
also change whole-solver CPI. The host was not certified idle or fixed-frequency.
The measured attribution is narrower than "all extra time is cache misses."

## This does not refute the unit-cost RAM theorem

The [paper](https://www.cs.cmu.edu/~guyb/paralg/papers/KargerKleinTarjan95.pdf)
proves a bound in an abstract unit-cost RAM. Translating that work into time
with one measured nanoseconds-per-operation coefficient across working sets
is a stronger empirical approximation. That approximation fails here.

Even variable operation costs preserve a linear upper bound if every charged
operation costs at most a uniform constant. A transition between cheap and
expensive memory regimes can bend a timing curve while remaining bounded.
Our checked Lean cost-transfer lemma captures exactly that distinction.

For an illustrative mathematical example, not a KKT fit,

\[
T(N)=N\left(a+b\frac{N}{N+K}\right),\quad a,b,K>0,
\]

has increasing time/item but always lies between `aN` and `(a+b)N`: it is
Theta(N). The existing [finite-fit demonstration](../packed-minimum/FINITE_FIT_EXAMPLE.md)
shows how an `N log N` candidate can nevertheless win a finite model menu.
Our actual historical Google Benchmark labels remain unchanged; they concern
the older set-returning configuration, not a fresh fit of the vector refresh.

Earlier ID-range scans, median enumeration and colliding output hashes really
could add superlinear work, and unsupported ties can invalidate the filtering
bound. Those are implementation/domain problems. Their existence does not
make them explanations for the current distinct-weight, dense-ID vector runs.

## When does an eventual crossover actually follow?

Two upper bounds, `E[W_K(N)] ≤ aN` and `W_C(N) ≤ bN log N`, do not imply a
crossover. The competitor might also use linear work on this family. To derive
eventual dominance, we need a lower bound on the same family, for example

\[
\mathbb E[T_K(N)]\le aN,\qquad T_C(N)\ge bN\log N,
\]

with uniform positive constants in the same cost model. Then KKT wins in
expectation once `log N > a/b`. That conclusion is mathematically valid under
those stronger premises. It does not locate a runnable crossover, guarantee
every random run wins, or extend to every competitor simultaneously.

The source gives concrete reasons to distinguish the alternatives:

- Kruskal uses comparison `std::sort`, then scans every sorted edge with
  union-find. It does not use radix sorting. Comparison-hard input orders are
  a plausible source of an unavoidable sorting logarithm, but an upper bound
  alone is not a measured lower bound for each benchmark family.
- Prim uses a `std::set`, with updates only for successful improvements. On a
  path the frontier stays bounded, so its algorithmic work can be linear.
- Retained Boruvka scans shrinking quotient graphs. Geometric edge shrinkage
  gives linear total contraction work, as on trees; a star finishes in one
  round. The legacy ID-set output has its separate hashing assumption.

The hierarchical family makes crossing edges persist, which penalizes repeated
contraction and gives filtering an opportunity. It must also make sorting and
priority-queue processing sufficiently expensive to produce an all-solver win.
Saving contraction visits alone does not pay for every verifier access.

Even a genuine logarithmic disadvantage grows slowly. At `m=2^25` edges, one
doubling raises `log2(m)` only from 25 to 26, a 4% increase. A working-set
transition can exceed that benefit over many measured sizes. This arithmetic
is not a projected crossover. Available RAM, temporary storage and fixed-width
indices also limit which larger graphs the current executable can represent.

## What Lean and measurement should each resolve next

The [new proofs](MEDIAN_TABLE_PROOF.md) derive the median-table work bound and a
[conditional linear total search budget](PATH_SEARCH_PROOF.md). They narrow the
remaining algorithmic question to concrete bit-mask, request-propagation,
tree-construction, sampling and fully charged implementation obligations.
They do not diagnose cache events.

For the practical question, the useful measurement is a fair all-solver
comparison near the two closest cases, coupled with work and instruction counts
for **each** solver. KKT-only counters cannot establish a competitor's growth
rate. Hardware attribution should separately test indexed-access latency,
translation footprint and overlap, without treating nominal cache capacities
or an automatic fit label as a diagnosis. The two targets remain: a repeatable
all-control winner, and an explanation of its relative work and execution cost.
