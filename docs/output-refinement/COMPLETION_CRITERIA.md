# A finite finish line for the hardware investigation

9 November 2026. This is an evidence ledger for the now-completed bounded hardware
refresh. Completion means a defensible explanation for a
declared implementation, input domain and machine. It does not require every
possible optimization, a preferred Google Benchmark label, or a complete formal
proof of C++ and the processor.

## Separate the questions

| Question | Established | Remaining boundary |
| --- | --- | --- |
| Does KKT support repeated weights? | Yes. The published paper numbers edges and consistently breaks ties. The scalar implementation has a tested opt-in rank adapter. | The raw API still requires distinct numeric costs. A persistent pair-key implementation has not been integrated or benchmarked. |
| Can this implementation do superlinear work? | Exact output-collision and unrefined-tie witnesses identify two mechanisms. Earlier root-ID bookkeeping and median-table construction also needed repairs. | Neither witness explains the distinct-weight, dense-ID curves. The Lean recurrence still assumes the sampling and fully charged local-work premises. |
| Can linear work become more expensive per item? | Fixed-work address interventions establish locality sensitivity. The current-vector refresh finds instructions/item up 0.8–2.2%, CPI up 49.9–59.0% and CPU/item up 52.2–60.2% from 16K to 1M, independently replayed on one configuration. | Different historical configurations remain separate. The current accounting does not assign the increase among cache/TLB levels, instruction mix or individual solver phases. |
| Do the interventions improve the complete solver? | Full-cost degree packing loses. Narrow maps show a modest 32K benefit that fades at large sizes; all losses and forced-wide controls remain. | A fast isolated loop is not an end-to-end result. Any new policy must pay its complete construction, allocation and teardown costs. |
| Is one cache or TLB responsible? | Access layout is causal under the measured protocols. Capacity-only explanations are inadequate. | No trustworthy cache/TLB event counts were captured. Exact miss-level or stall-percentage claims remain unsupported. |
| Where is KKT practically useful? | Historical structured-weight families beat a shared-kernel retained-edge Boruvka; shuffled twins and Kruskal wins remain in the report. | Those are specific implementations and largely synthetic fixtures on one M3 Max, not universal conclusions about application graphs or hardware. |

The [published paper, Section 1.1](https://www.cs.cmu.edu/~guyb/paralg/papers/KargerKleinTarjan95.pdf#page=2)
settles the first row. [Current representation experiments](RESULTS.md),
[earlier whole-solver and memory controls](../causal-scaling/RESULTS.md),
[dependency interventions](../causal-scaling/DEPENDENCY_RESULTS.md), and the
[checked proof boundary](../complexity-proof/LEAN_RESULTS.md) support the rest.

## The completed bridge

The [November 9 refresh](../hardware-refresh/RESULTS.md) freezes one solver revision
and output contract and measures work and execution costs on the same inputs.
Both native campaigns close with all 672 recorded solves and 96 no-op observations
passing. The separate 24-input work run exactly matches the historical baseline's
65 fields on each input. The [independent replay](../hardware-refresh/CHECKS.json)
checks counter/timer scope, schedules, source identities and exact arithmetic.

The following scope was declared before collection; the cache/TLB extension in
item 5 remains conditional on a trustworthy collection method.

1. Freeze the current selected vector baseline, flags, compiler, native
   architecture, library, input representation and result-destruction policy.
   This refresh uses distinct weights. Any later tied-input performance claim
   must include its chosen ordering/preprocessing cost.
2. Use the existing hierarchy, shuffled twin and random families at 16K, 64K,
   256K and 1M vertices, with the same two graph seeds: 24 inputs per campaign.
   Retain a fixed declared sampler schedule, balanced orders, exact forest
   oracles and two complete opposite-order campaigns. Default-policy, sparse
   and larger-size extensions are separate studies, not completion gates for
   this minimum refresh.
3. Collect coherent whole-call instructions, cycles, CPU/wall clocks and the
   available core-subset facts through the existing counter backend, after
   checking its current availability and validity. Audit counter/timer
   envelopes and observer effects. Collect logical-work counters separately;
   do not splice instrumented work timings into the native timing series.
4. Reconcile coherent observations using
   `CPU/N = (instructions/N) * (cycles/instruction) / (cycles/CPU)`, with
   `N=m+n`. The last factor is a counted-rate ratio, not a direct frequency
   measurement. Preserve observer/envelope discrepancies explicitly. If
   instructions per item grow materially, use one bounded follow-up against
   logical-work counters. Comprehensive phase/allocation attribution is
   conditional follow-up, not a prerequisite to distinguish work volume from
   execution cost. Any phase analysis must avoid double-counting nested calls.
5. Attempt cache/TLB attribution only with a validated event collection method.
   A failed or unreliable counter run stays a failed attempt. The project can
   conclude with an experimentally established access-layout mechanism and an
   explicitly unresolved cache/TLB split; nominal cache sizes are not a substitute.

The result should identify whether the current complete solver develops extra
instructions per input item or executes comparable instruction volume at
increasing cost, with explicit limits on that interpretation. It should also
report which growth remains unexplained. A source-level logarithm should
be claimed only with a counted growing loop/structure or a proven bound, not
from a fitted curve label.

## What counts as completion

- Every headline claim names its revision, output contract, input family,
  size range, machine and evidence. Different studies stay separate.
- Genuine work failures have a reproducer and an explicit repair/contract
  boundary. Equal weights are supported by KKT's ordering rule; our omission
  is not presented as a limitation of the algorithm or of laptops.
- The remaining ordinary-input curve has a measured whole-call
  work-versus-execution-cost decomposition on one current configuration,
  independently replayed and connected to the existing causal controls.
  Counter envelopes and unexplained growth remain explicit. This is a finite
  stopping point even if Google Benchmark still selects `N log N`.
- Full-cost candidate wins, losses and negative controls survive independent
  replay. No benchmark is weakened to obtain a linear label.
- Claims about real application graphs require application-derived inputs with
  documented weight semantics. Assigning synthetic weights to a downloaded
  unweighted network is still a synthetic weighting experiment.
- Claims beyond this M3 Max require replication on other hardware; until then
  the conclusion is explicitly about this host. A complete C++/Lean refinement
  is a separate proof project, not an implication of finishing the empirical study.

The experimental bridge is closed for this configuration. No family/seed pair
triggers the declared repeated 5% instruction-growth follow-up. Plain-call controls
reproduce the timing bend, while observed/plain CPU ratios stay within about 1.2%
of one. The principal measured change is execution cost per instruction.

The paper's tie support is settled, removable work defects have explicit repairs
or contract boundaries, and current whole-solver accounting is independently
replayed. Exact cache/TLB attribution, application-derived inputs, other machines
and a full C++ refinement proof remain separate extensions. Completion does not
require turning this finite-range timing curve into a preferred fit label.

**13 November extension, explicitly requested:** the
[locality-preserving family experiment](../unit-cost-regimes/RESULTS.md) finds one
nontrivial near-flat regime among four predeclared layouts. Contiguous fixed-size
tiles pass the instruction/CPI/CPU screen; the grids and permuted tiles do not.
All work and correctness gates pass, including substantial sampling/filtering.
This closes that bounded control study without expanding the general proof claim:
bounded component size makes it a restricted family, not a test of every growing
connected graph.
