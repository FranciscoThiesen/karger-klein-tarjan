# Family locality in the root contraction replay

The leaf fixtures concentrate **98.828125% of component-map loads on one quarter of the vertex labels**. That quarter is dispersed by label shuffling: at 1,048,576 vertices its 1 MiB of integer values is expected to occupy about **4 MiB of dense cache lines or 28 MiB of padded cache lines**, under a uniform-label model. Its page coverage is expected to span essentially all 4 MiB or 64 MiB, respectively. This is a source-derived explanation worth considering alongside the observed family difference; it is **not a measurement of cache/TLB misses or a causal attribution**.

The closed replay contains all 18 cases and 180 calls. The [independent raw audit](../../benchmark/results/causal-scaling-2026-10-24/contraction-audit01/NOTE.md) reproduced every exported cell. This note adds exact source counts, finite-population expectations and cross-family metadata checks. The [evidence record](../../benchmark/results/causal-scaling-2026-10-24/family-locality01/EVIDENCE.json) binds the source files, all 18 raw metadata/receipt pairs, completed analysis and audit, and retains every calculated value. Its [stdlib derivation](../../benchmark/results/causal-scaling-2026-10-24/family-locality01/derive.py) does not generate another graph or launch a native workload. No active Google results were read.

## Why the leaf families have a frequently used quarter

In the frozen [attachment generator](../../benchmark/contraction_address_replay/selected/benchmark/core_attachment_fixtures.hpp), both `leaf_hierarchy4` and `leaf_shuffled4` have `q=n/4` centers, three private leaves per center, and `m=32n` edges. There are `3n/4` local star edges and `125n/4=31.25n` core edges. Every core endpoint is a center. All local weights are below every core weight, and the core graph is connected.

Every leaf has just its one local edge. Thus one degree-pass traversal loads leaf map entries exactly `3n/4` times and center map entries `2(125n/4)+3n/4=253n/4` times. The total is `2m=64n`: center fraction `253/256=98.828125%`, leaf fraction `3/256=1.171875%`. A center receives 253 endpoint loads on average; each leaf receives one. These are exact incidence counts, not a claim of equally frequent centers or a particular temporal reuse distance.

The first minimum-edge selection contracts each cheap star. Each leaf selects its sole edge; the center's minimum duplicates one of those choices. Consequently the first partition has exactly `n/4` components, `3n/4` selected edges and `125n/4` crossing edges. All core components are active. The degree-update branch is taken on `125/128=97.65625%` of edges. The 1M case has a 1 MiB degree array, a 4 MiB dense map address span or approximately 64 MiB padded span, and a 512 MiB sequential Edge vector. The center-only map payload is also 1 MiB; those quantities describe different objects and must not be substituted for one another.

## Exact finite expectation for occupied lines and pages

The [shuffle implementation](../../benchmark/contraction_address_replay/selected/benchmark/continuation_fixtures.hpp) uses explicit Fisher–Yates and rejection-based bounded draws, with separate streams for labels, weights and edge order. For the calculation below, **assume a uniformly chosen label permutation**, so the center labels form a uniformly chosen subset of exactly `q=n/4` among `n`. This is a mathematical model, not a claim that the two fixed mt19937 seeds are independent uniform samples over all permutations. Actual seeded line occupancy was not regenerated or measured here.

For a block containing `k` label slots, the exact probability that none is a center is

```
p0(n,k) = choose(n-q,k) / choose(n,k)
        = product(j=0..k-1, (n-q-j)/(n-j)).
```

With `B=n/k` aligned equal blocks, the expected number containing at least one center is `B(1-p0)`, and the corresponding expected byte footprint is `block_bytes × B(1-p0)`. Linearity of expectation requires no independence between blocks. The frequently used entries have finite-population dependence; replacing `p0` by `(3/4)^k` is only an approximation.

The closed metadata records a 128-byte cache line and 16,384-byte pages. Every one of the 18 map bases is page-aligned. The same backing allocation is used for dense 4-byte-spaced entries and padded 64-byte-spaced entries, so the block counts below have no partial boundary block. Dense lines contain 32 label slots and padded lines two; dense pages contain 4,096 slots and padded pages 256.

| Vertices n | Expected dense center-line MiB | Expected padded center-line MiB | Dense page span MiB | Padded page span MiB |
| ---: | ---: | ---: | ---: | ---: |
| 16,384 | 0.062493785 | 0.437511445 | 0.0625 | 1 |
| 262,144 | 0.999899611 | 7.000011444 | 1 | 16 |
| 1,048,576 | 3.999598254 | 28.000011444 | 4 | 64 |

The last two columns give the full address spans; their expected center-containing page footprints are indistinguishable from those values at the shown precision. At 1M:

| Block/layout | Blocks in span | Exact empty-block probability, rounded | Expected empty blocks |
| --- | ---: | ---: | ---: |
| Dense 128-byte line | 32,768 | 0.000100436587848 | 3.291106111 |
| Padded 128-byte line | 524,288 | 0.562499821186 | 294,911.906250 |
| Dense 16 KiB page | 256 | 1.229049939 × 10⁻⁵¹³ | 3.146367843 × 10⁻⁵¹¹ |
| Padded 16 KiB page | 4,096 | 1.026068475 × 10⁻³² | 4.202776476 × 10⁻²⁹ |

For padded lines the exact occupied fraction simplifies to `(7n-4)/(16(n-1))`, slightly above `7/16`. Their expected footprint is `28n + 12n/(n-1)` bytes: approximately 28 MiB plus 12 bytes at 1M. Dense center-line coverage is almost the full 4 MiB, **not 1 MiB**. For pages, the expected empty-page counts are also union bounds on the probability that any page lacks a center. This supports near-complete center page coverage under the uniform-label model without assuming independent pages.

“Center-containing footprint” means the union of blocks containing those entries, not a simultaneously resident cache working set or the number of memory transfers. Every vertex is incident to an edge; the whole traversal touches every actual map slot, including the leaves, so the complete traversal covers all lines/pages in each map address span. Setup has already encoded the map and zeroed degrees, and edge order interleaves the accesses. Capacity, replacement, streaming interference, translation caching and overlap remain separate questions.

## What hierarchy versus shuffled actually preserves

The two attachment modes change core weight ranks. Independent topology, local-weight, label and physical-order streams keep their endpoint/ID sequence and local edges identical for a fixed `n` and seed. Since every selected first-round edge is local, core weight rearrangement does not change this first partition. The replay's [source oracle](../../benchmark/contraction_address_replay/trace.hpp) reconstructs components from actual production-selected IDs and verifies the exact quotient order and full degree vector. Its timed [kernel](../../benchmark/contraction_address_replay/kernel.cpp) reads endpoints, component values and degrees; it does not read costs or IDs.

For **all six** matched hierarchy/shuffled pairs, the closed metadata has identical topology/physical-order, ordered selected-ID, component-vector and degree-vector fingerprints, as well as identical component/crossing counts. Weighted input and weighted quotient fingerprints differ in all six pairs, as they should.

| n | Seeds checked | Raw/active components | Selected edges | Crossing edges | Four structural fingerprints equal |
| ---: | --- | ---: | ---: | ---: | --- |
| 16,384 | 19000013, 19000043 | 4,096 | 12,288 | 512,000 | Both pairs |
| 262,144 | 19000013, 19000043 | 65,536 | 196,608 | 8,192,000 | Both pairs |
| 1,048,576 | 19000013, 19000043 | 262,144 | 786,432 | 32,768,000 | Both pairs |

These hashes corroborate the source argument; they are not collision-free substitutes for the native full-vector oracle. Separate family processes need not have identical absolute allocation addresses, residency or execution history. Therefore a difference between hierarchy and shuffled replay timings cannot be attributed to the hierarchical core weights affecting the timed first-round degree logic. Later contractions and full-solver behavior are outside this statement.

## Comparison with the random family, and limits

The frozen [random generator](../../benchmark/contraction_address_replay/selected/benchmark/crossover_fixtures.hpp) samples a connected simple `G(n,m)` with `m=16n` and independently shuffled distinct weights, labels and edge order. It does not engineer a three-quarter population of degree-one leaves. Its mean endpoint incidence is 32 per vertex, versus 253 per center and one per leaf in the attachments. The six observed random first-round component counts are near, but not exactly, `n/4`; they do not establish the same original-vertex access-frequency concentration. No degree histogram or actual cache/TLB miss count was collected here.

The largest observed padded/dense coherent ratios are retained below; each uses four measured calls per mode, with every warmup and round still in the [complete tables](../../benchmark/results/causal-scaling-2026-10-24/contraction-analysis01/pairs.csv).

| Family | Seed | Counted cycles/edge | CPU ns/edge | Wall ns/edge |
| --- | ---: | ---: | ---: | ---: |
| leaf_hierarchy4 | 19000013 | 1.822865 | 1.822263 | 1.822224 |
| leaf_hierarchy4 | 19000043 | 1.884001 | 1.881636 | 1.881329 |
| leaf_shuffled4 | 19000013 | 1.935804 | 1.937413 | 1.938106 |
| leaf_shuffled4 | 19000043 | 1.983092 | 1.977412 | 1.977660 |
| gnm_random | 19000013 | 2.466466 | 2.491600 | 2.491222 |
| gnm_random | 19000043 | 2.628449 | 2.611610 | 2.612322 |

A frequently reused center set covering about 28 MiB of padded lines, rather than comparable repeated access throughout the 64 MiB span, is a plausible contributor to the smaller attachment penalties. The recorded geometry includes a 16 MiB L2 shared by six performance cores; this is only a capacity scale, not evidence of where an access hit. All measured P instruction/cycle/task-time shares were one, but that neither pins a core nor establishes cache residency. Families also differ in edge density, stream size, crossing rate, graph degree structure and process history. The experiment therefore supports sensitivity to address spacing in this specific degree pass, while the family explanation remains a bounded hypothesis rather than proof of a cache level, pure TLB effect or full-solver complexity mechanism.
