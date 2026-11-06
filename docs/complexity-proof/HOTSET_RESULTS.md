# Moving the hot entries moves the slowdown

The new intervention supports a specific cause for the contraction map's rising cost: **the physical footprint of frequently accessed entries**. Moving those entries together postpones the steep increase in cycles per edge, while the graph, instruction sequence, map allocation size and number of reads stay the same. This identifies an access-locality mechanism inside an actual KKT contraction trace. It does not prove that the algorithm has a logarithmic work bound or isolate a particular cache/TLB event.

## What changed

Each input is the same checked `leaf_hierarchy4` graph used in the earlier trace experiments: `m=32n`, two existing graph seeds, and all seven doublings from 16K through 1M vertices. The first contraction's component-map accesses concentrate 98.828125% of their loads on the `n/4` star centers. The original shuffled labels disperse those centers. The new placement stores them consecutively, followed by the leaves, preserving every logical vertex and component value.

Both placements reuse the same n-integer map allocation and the same 16-byte edge buffer at fixed addresses within each child. Endpoints are encoded with a bijection outside observation; every decoded endpoint is checked afterward. The timed loop is the unchanged `map_checksum` function, with two map loads and two unsigned accumulations per edge. It contains no sorting, recursive calls, crossing branch, degree update or allocation. A second unchanged kernel reads the same values already decoded in the edge stream; its two placement labels are an exact no-map semantic control.

The [predeclared protocol](../../benchmark/contraction_hotset_replay/PROTOCOL.md) predicted that shrinking the frequently used line footprint by approximately four would postpone the transition. It did not predict an end-to-end solver speedup. Encoding and permutation costs are excluded from these diagnostic timings.

## The predicted shift appears in both campaigns

Each campaign has 14 inputs and 280 calls, including 56 retained warmups. The second reverses the child order. Four measured rounds per child balance kernel and placement order. The campaigns remain separate; ranges below span the two graph seeds, **not confidence intervals**.

Packed/original process-CPU time for the mapped loop:

| Vertices | Forward campaign | Reversed campaign |
| ---: | ---: | ---: |
| 16,384 | 1.007–1.014× | 1.012–1.026× |
| 32,768 | 0.544–0.601× | 0.575–0.611× |
| 65,536 | **0.353–0.369×** | **0.348–0.370×** |
| 131,072 | 0.551–0.555× | 0.565–0.599× |
| 262,144 | 0.941–0.943× | 0.926–0.932× |
| 524,288 | 0.995–1.004× | 0.989–0.992× |
| 1,048,576 | 1.003–1.008× | **1.016–1.065×** |

At 64K vertices, the original map-only loop costs 1.003–1.052 ns/edge across the four separate seed/campaign observations. Packing reduces that to 0.362–0.376 ns/edge: approximately **2.7–2.9 times faster for this kernel**. Counted-cycle ratios are 0.359–0.363× forward and 0.358–0.370× reverse. Instructions per edge are essentially unchanged: over all mapped placement pairs the largest deviation from equality is less than 0.027%.

This is a moved transition, not a uniform acceleration. The original curve rises substantially at 32K vertices and is near its upper regime by 128K. The packed curve stays near its small-input cost through 64K, then rises substantially at 128K and 256K. At 1M the benefit has disappeared; the reversed campaign records a 1.6–6.5% CPU loss and a 3.5–7.9% cycle loss. Those losses remain in the table and raw data.

The address counts give the intervention its meaning. At 64K vertices, the same 256-KiB map allocation has **2,048 hot cache lines before packing and 512 afterward**, using the measured 128-byte line size. The frequently used line footprint changes from 256 KiB to 64 KiB; occupied hot pages change from 16 to four under the measured 16-KiB page size. No vertices or logical map reads disappear. At 128K vertices, the packed hot prefix reaches 128 KiB, the reported P-core L1D capacity scale. That correspondence is consistent with the shifted curve; it is not a measured cache-hit boundary, because the edge stream, cold-leaf accesses, replacement and execution overlap also matter.

## The no-map control does not reproduce the large gain

At the most informative 64K size, the predecoded stream's packed/original CPU ratios are 1.016–1.025× forward and 0.983–1.010× reverse. Its cycle ratios are 1.009–1.030× and 0.992–1.012×. The roughly threefold mapped gain is absent when the timed loop does not access the map.

The control is not perfectly flat at every size. Across the complete matrix its CPU ratios range from 0.938 to 1.116, with the largest relative differences at the smallest size; cycle ratios range from 0.937 to 1.040. These variations are retained. The original/packed stream has identical timed edge bytes, but preparing the differently arranged map can leave different processor state. Both placements write map slots in ascending physical order; their source reads follow different inverse permutations. The negative control bounds the observed residual under this protocol rather than establishing identical cache state.

## What this says about the proof and the fit

The experiment exposes the limitation of translating a unit-cost RAM work count directly into a single nanoseconds-per-operation coefficient across memory regimes. It provides a concrete operation, a controlled change to its access locality, a predicted displacement of the slowdown, and a no-map control. It is stronger evidence than observing that a fitted curve changes near a nominal cache size.

It **does not establish asymptotically nonlinear execution on a laptop**. Size-dependent memory costs can remain bounded and coexist with expected `O(m+n)` abstract work. Nor does it identify the fraction of the whole solver's curvature caused by this map: later contractions and verifier accesses have different working sets. The older whole-solver Google Benchmark results still selected `N log N`; this diagnostic is neither a replacement fit nor a production optimization.

Packing changes line utilization, page locality, address bits and possible prefetch behavior together. No cache/TLB miss events were collected. The narrower supported conclusion is that hot-entry placement causes a large, size-specific execution-cost difference in this concrete contraction kernel. A Lean proof of the abstract operation count would complement that result; it would not prove flat wall-clock cost per operation.

## Validation and retained evidence

Both complete campaigns passed the continuous-clock/process-lifecycle gate and every native output check. Their graph, selection, component-map and ordered-quotient identities match all fourteen previously retained traces. Native and ASan/UBSan self-tests passed 23 fixtures, 163 kernel calls and ten rejection checks before timing; the [code-generation review](../../benchmark/contraction_hotset_replay/validation/CODEGEN_REVIEW.md) verifies the intended mapped loads and no-map stream.

The [independent arithmetic checker](check_hotset_results.py) recomputed **2,512 numeric cells** from raw stdout using exact rational arithmetic, importing no project analyzer. It checked every aggregate, placement ratio and adjacent-size growth entry, and verified all bound raw/export hashes. The [check receipt](HOTSET_ARITHMETIC_CHECK.json) retains both campaign hashes and the checker hash. Run it from any checkout containing the same result tree:

```sh
python3 docs/complexity-proof/check_hotset_results.py
```

The [forward](../../benchmark/results/contraction-hotset-2026-11-05/analysis-forward01/analysis.json) and [reverse](../../benchmark/results/contraction-hotset-2026-11-05/analysis-reverse01/analysis.json) analyses retain every individual call and measured-round range. [Host observations before](../../benchmark/results/contraction-hotset-2026-11-05/host-before.json) and [after](../../benchmark/results/contraction-hotset-2026-11-05/host-after.json) show background activity; this was not a certified idle machine. Performance-core counter shares were one throughout the forward aggregates and at least 99.982% of instructions / 99.954% of cycles in the reversed aggregates. Those shares do not establish affinity, fixed frequency or exclusive cache ownership. The result is therefore bounded to this native M3 Max, binary, inputs and paired protocol.
