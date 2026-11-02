# Which work becomes expensive as KKT grows?

The November follow-up examines two concrete access paths in the first contraction: **indexed reads of the vertex-to-component map, and indexed read/modify/write updates of component degrees**. Loop variants containing either path become more expensive per edge as the graph grows. Removing the map from the timed computation removes its sensitivity to the map's physical spacing. The remaining degree-update loop still has a rising cost. This is a stronger result than observing that the complete solver slows near a nominal cache capacity.

It is a statement about these measured loops and sizes, not a cache-miss census or a complete attribution of whole-solver time. The assumption under pressure is the practical approximation that each RAM operation costs the same number of nanoseconds across the benchmark range. The abstract expected-linear work bound and this finite-range execution-cost growth can both hold.

## Keep the graph; change the dependency

The experiment uses the same eighteen first-contraction traces as the October address replay: three families, two graph seeds, and 16K, 256K and 1M vertices. The hierarchy and shuffled families have 32 edges per vertex; random has 16. An independent union-find reconstruction checks the production helper's complete ordered quotient, including costs and IDs. Every kernel call checks its full degree output, return value, component map and encoded edge records.

All four arms use the same physical allocations and 16-byte edge records within a child process:

| Arm | Timed path |
| --- | --- |
| Original scalar degree pass | Edge endpoint → component-map load → crossing test → degree load/add/store |
| Eight-edge tile | Gather sixteen component values, then perform the same tests and degree updates in edge order |
| Map-only control | Edge endpoint → component-map load → checksum; no crossing test or degree update |
| Predecoded control | Component IDs already in edge endpoints → crossing test → degree load/add/store; no map read |

Decoding, allocation, map encoding and zeroing occur outside timing. Predecoding is an intervention for diagnosis, not a free production optimization. Both checksum sums are independently computed from the immutable logical trace; their aggregate checksum is not a collision-free record of every load. Assembly inspection confirms that the intended loads survive.

Each arm runs with a dense map and with entries spaced sixteen integers apart. At 1M vertices, useful map values remain 4 MiB while their address span grows from 4 MiB to nearly 64 MiB. For the predecoded arm these are **negative-control labels**: setup still writes the two map placements, but the timed function reads neither. It keeps the same allocations and logical degree-update sequence.

Four measured rounds rotate the kernel order and alternate dense/padded order. A second campaign reverses the eighteen-child order. Each complete campaign retains 720 calls, including 144 warmups, and is analyzed separately. The common setup now reads source component values for every arm; October timing rows are not pooled with these new observations. [Protocol and source](../../benchmark/contraction_dependency_replay/PROTOCOL.md).

## The upstream reads grow expensive without the downstream work

The table gives CPU time per edge at 1M vertices divided by that at 16K, with dense maps. Each range covers six separate family/seed curves; it is not a confidence interval.

| Arm | Forward campaign | Reversed campaign |
| --- | ---: | ---: |
| Original scalar pass | 2.59–3.12× | 2.54–3.03× |
| Eight-edge tile | 2.54–2.94× | 2.56–2.93× |
| Map-only control | **3.75–3.91×** | **3.67–3.83×** |
| Predecoded degree updates | **1.89–2.22×** | **1.84–2.20×** |

Map-only has no data-dependent crossing branch, degree update, recursion, sorting or allocation inside the timed loop. Across these endpoints its counted instructions per edge fall slightly, by about 0.4–0.8%, while cycles per edge grow 3.61–3.77× across the two campaigns. Thus those removed mechanisms are not necessary for this loop's rising cost. The compiler unrolls four edges and accumulates eight partial sums, so it already exposes multiple independent map reads.

The predecoded loop establishes a second limit: removing upstream map reads does not make the downstream pass flat. Degree state grows from a small array to about 1 MiB, and its indexed updates remain. The full original pass combines these dependencies; it cannot be understood just by counting edge visits.

![Dense CPU cost, forward campaign](../../benchmark/results/contraction-dependency-2026-11-01/figures-forward01/dependency-dense-cpu.png)

The [reversed plot](../../benchmark/results/contraction-dependency-2026-11-01/figures-reverse01/dependency-dense-cpu.png) retains the second campaign independently. Both plots include every arm, seed and size, with observed four-round ranges.

## A negative control connects the penalty to map access

At 1M vertices, the padded/dense CPU ratios are:

| Arm | Forward campaign | Reversed campaign |
| --- | ---: | ---: |
| Original scalar pass | 2.05–2.74× | 2.06–2.71× |
| Eight-edge tile | 2.20–3.14× | 2.19–3.06× |
| Map-only control | 2.24–4.03× | 2.25–3.78× |
| Predecoded, no map access | **0.994–1.005×** | **0.998–1.013×** |

Every mapped arm loses with padding on every one of the eighteen inputs in each campaign. At the largest size, the no-map control stays close to parity even though it retains the map allocation and its placement-dependent setup. This supports the map-access path as the cause of the large placement penalty under this protocol. Merely having the larger address span allocated is insufficient to reproduce it.

![Map-placement control, forward campaign](../../benchmark/results/contraction-dependency-2026-11-01/figures-forward01/dependency-placement-ratios.png)

The [reversed placement plot](../../benchmark/results/contraction-dependency-2026-11-01/figures-reverse01/dependency-placement-ratios.png) shows the same distinction. Smaller predecoded controls have more variation, which remains in the plots and raw tables; parity is not forced.

This does not isolate one physical cache level. Padding changes line utilization, page footprint, indexing and potential prefetch behavior together. The negative control narrows the causal statement to the accessed representation. It does not turn timing into a measured TLB miss rate.

## The attempted scheduling optimization loses

The tile preserves logical work, but the emitted code adds about 19–20% to instructions per edge. It uses a 96-byte stack frame, spills the gathered values into 64 bytes of temporary arrays, reloads them for updates, and retains per-lane tail tests. The scalar function has no frame. The actual code is preserved in the [assembly review](../../benchmark/results/contraction-dependency-2026-11-01/check01/CODEGEN_REVIEW.md).

At 1M, tiling makes the ordinary dense pass **5.8–7.9% slower** in the forward campaign and **7.0–8.2% slower** in the reverse. All twelve large arm/placement comparisons lose on cycles and both clocks in each campaign. The slightly smaller endpoint growth ratio of some tiled curves is not success: a curve can look flatter because its smaller inputs became more expensive. This candidate is not adopted.

The predecoded arm is faster than scalar, but its decoding work has deliberately been moved outside observation. Its ratio is not a deployable speedup. Likewise, map-only time plus predecoded time must not be added or subtracted to allocate scalar latency: removing work also changes overlap, instruction selection and execution state.

## Seven sizes reveal a transition, then a plateau

After the three-size experiment, I froze a follow-up at **every doubling from 16K through 1M vertices**, before compiling or timing it. The original eighteen traces remain an exact subset; twenty-four intermediate inputs receive the same full production/DSU/ordered-quotient checks. Each of two separate, oppositely ordered campaigns contains 42 inputs and 840 calls, including 168 warmups. No original observation is dropped.

The existing map-only checksum is compared with a sequential checksum of the **same component values predecoded into the same 16-byte edge records**. Both compute the same two unsigned sums and final mix. The sequential arm has no map access, crossing test or degree update. Its encoding is outside timing, so this remains a diagnostic intervention. [Source and protocol](../../benchmark/contraction_stream_replay/PROTOCOL.md).

| Dense-map endpoint growth | Forward CPU/edge | Reverse CPU/edge |
| --- | ---: | ---: |
| Map checksum, 16K → 1M | **3.79–3.86×** | **3.71–3.96×** |
| Sequential checksum, 16K → 1M | **1.24–1.38×** | **1.17–1.37×** |
| Map checksum, 256K → 1M | **1.015–1.036×** | **1.003–1.037×** |
| Sequential checksum, 256K → 1M | **0.963–1.027×** | **0.978–1.027×** |

Again these are ranges over six separate curves, not confidence intervals. Counted cycles confirm the contrast: map-only cycles/edge grow 3.68–3.76× forward and 3.68–3.76× reverse over the full range; the sequential control grows 1.22–1.32× and 1.11–1.31× respectively. Map-only instructions/edge decline about 0.4–0.8%. The mapped and sequential endpoints have different instruction mixes: the compiler gives the stream four SIMD accumulators and roughly half the instructions per edge. Their absolute-time ratio cannot be interpreted as pure map latency.

![Seven-size mapped versus sequential control](../../benchmark/results/contraction-stream-2026-11-01/figures-forward01/stream-dense-cpu.png)

The [reverse figure](../../benchmark/results/contraction-stream-2026-11-01/figures-reverse01/stream-dense-cpu.png) shows the same transition without pooling. In the forward campaign, the six dense map-reading curves run at 0.335–0.345 ns/edge at 16K, 1.039–1.122 at 64K, 1.212–1.290 at 128K, and 1.293–1.316 at 1M. The sequential curves rise much less, reaching roughly 0.22–0.24 ns/edge.

This is more informative than a complexity label: **most of this loop's cost increase occurs early, then its per-edge cost changes little despite another fourfold growth in input size**. That observation does not show a plateau for the complete solver, nor promise that this loop remains flat beyond 1M.

The dense map spans 64, 128, 256 and 512 KiB at the first four sizes. The steep rise around the reported **128 KiB P-core L1D capacity** is consistent with cache-capacity pressure. Even the 128 KiB map must compete with the edge stream and other state. It is not a measurement showing that all accesses fit below the boundary or miss above it. The largest dense map is 4 MiB, while the edge payload is 256–512 MiB; nominal capacity of the shared 16 MiB L2 alone cannot describe their reuse or contention.

Padding still hurts map-only on all 42 cases in both campaigns. The sequential control remains much less sensitive, but its smaller setup-dependent differences are retained rather than rounded away. [Forward placement figure](../../benchmark/results/contraction-stream-2026-11-01/figures-forward01/stream-placement-ratios.png), [reverse placement figure](../../benchmark/results/contraction-stream-2026-11-01/figures-reverse01/stream-placement-ratios.png). This result, together with the prior fixed-load memory calibration and matched placement intervention, supports **size-dependent execution cost associated with indexed access**. It does not identify a unique cache/TLB event or assign an additive fraction of full contraction time to the map.

Both stream campaigns passed every native output check and the continuous guard. Native and ASan/UBSan tests each passed 23 fixtures, three terminal cases, 163 kernel calls and ten rejection checks. [Forward analysis](../../benchmark/results/contraction-stream-2026-11-01/analysis-forward01/analysis.json), [reverse analysis](../../benchmark/results/contraction-stream-2026-11-01/analysis-reverse01/analysis.json), [emitted-code review](../../benchmark/results/contraction-stream-2026-11-01/check01/CODEGEN_REVIEW.md).

## What is established, and what remains open

The previous whole-solver campaigns found nearly linear instruction volume with rising cycles per instruction. These interventions now locate substantial size and placement sensitivity inside a concrete contraction access path. They rule out recursion, sorting and the crossing branch as necessary explanations for the map-only curve. They also show that the predecoded degree-update loop retains size-dependent cost.

The completed sequential-stream follow-up above separates the growing edge scan from the mapped gather more directly. It also reveals that the map-only curve is approaching a plateau within the measured range. This is a local result; the earlier whole-solver Google Benchmark curves still selected `N log N`.

The experiments do not yet assign a percentage of the whole solver's curvature to either array. Other contraction and verifier passes contain their own indexed accesses. A production improvement must remove or overlap expensive accesses while charging all encoding, copying, storage and cleanup costs. The next plausible changes are a truly register-resident bounded gather schedule, or consuming a private quotient while emitting survivors to avoid a later original-vertex-map scan. Neither is a measured improvement here.

Direct hardware-event attribution also remains open. A bounded stock Instruments CPU Counters attempt exited with SIGKILL and no diagnostic before producing a trace. Its cause is not established; it supplies no cache/TLB counts. The [capability receipt](../../benchmark/results/contraction-dependency-2026-11-01/CAPABILITY.json) preserves that failure. No claim that all supported counter collection is impossible follows from it.

## Validation and reproduction

Native and ASan/UBSan self-tests each passed 23 fixtures, including three terminal cases, 325 kernel calls and ten rejection checks. The first compile caught a mixed-type `auto` declaration; the original source and failure were retained, the declarations were split, and both builds then passed. That correction changed metadata construction, not a timed kernel.

Both performance campaigns passed their continuous-clock and process-lifecycle checks. All eighteen old input/quotient identities match, and all observed output checks passed. Native line/page geometry remains 128 bytes/16 KiB on this M3 Max. Acceptance does not certify host quietness, fixed frequency, affinity or cache residency. The keep-awake assertion attempt failed; the supervisor still checks for suspended intervals rather than assuming the machine stayed awake.

The complete [forward analysis](../../benchmark/results/contraction-dependency-2026-11-01/analysis-forward01/analysis.json) and [reverse analysis](../../benchmark/results/contraction-dependency-2026-11-01/analysis-reverse01/analysis.json) bind raw streams, recipes, source and every exported table. Independent readers recompute the observations and contrasts from raw records. The four-arm study uses three sizes; the stream follow-up uses seven. Both are diagnostic comparisons, not another Google Benchmark complexity fit or a changed whole-solver implementation.

For the blog, see the separately scoped [where KKT thrives](WHERE_KKT_THRIVES.md) sidebar and [Lean proof plan](LEAN_FEASIBILITY.md). The historical family wins, current causal diagnostics and proposed formalization answer three different questions.
