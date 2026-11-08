# Degree packing did not improve the complete solver

The predeclared root-level degree-packing policy failed its practical screen.
All four campaigns completed: **120 inputs and 2,520 calls**, including 360
retained warmups. Every complete selected-ID oracle and clock-consistency check
passed. No input was removed for losing, and no family/seed/configuration was
pooled into another. No result met the requirement of at least a 10% reduction
on both clocks, both seeds and both campaign orders at a size.

This does not refute the earlier isolated-map locality experiment. That probe
excluded encoding; this policy includes counting degrees, constructing a map,
encoding/copying every edge, solving, and destroying the temporary graph.
The result rejects this particular preprocessor as an automatic default.

## Selected implementation: the loss repeats

The following ranges span the two graph seeds at the stated size. They are
ratios of six-call CPU medians, not confidence intervals. Every arm uses the
same vector output contract. The selected configuration is the eight-macro
configuration stated in [the protocol](PROTOCOL.md).

| Family and size | Forward packed/original | Reverse packed/original |
|---|---:|---:|
| `leaf_hierarchy4`, 64K | 1.070–1.077× | 1.074–1.080× |
| `leaf_hierarchy4`, 1M | 1.089–1.101× | 1.116–1.125× |
| `leaf_shuffled4`, 64K | 1.082–1.084× | 1.078–1.085× |
| `leaf_shuffled4`, 1M | 1.112–1.113× | 1.115–1.142× |
| `random_32`, 64K | 1.128–1.139× | 1.116–1.142× |
| `random_32`, 1M | 1.109–1.109× | 1.111–1.136× |
| `grid2d_random`, 64K | 1.060–1.069× | 1.042–1.065× |
| `hierarchical_path`, 64K | 1.054–1.074× | 1.053–1.058× |
| `star`, 64K | 1.986–1.992× | 1.982–2.216× |

All four sizes, both clocks and identity-copy controls remain in the full
[forward](../results/output-locality-2026-11-07/selected-forward01-analysis/SUMMARY.md)
and [reverse](../results/output-locality-2026-11-07/selected-reverse01-analysis/SUMMARY.md)
tables. Identity-copy CPU ratios on dense selected inputs usually stay close
to one; for example, at 64K `leaf_hierarchy4` they are 1.011–1.025× forward and
1.007–1.009× reversed. Counting, relabeling and their state effects add more
than the identity copy under this protocol. The arms do not permit an exact
additive decomposition into independent costs.

The selected forward `leaf_hierarchy4` baseline rises from 24.2–24.4
ns/(m+n) at 16K to 38.9–39.2 at 1M. Packing raises those ranges to 26.9–27.1
and 42.7–42.9. It has not made this curve usefully linear by lowering cost.
Adjacent-size changes are retained in the separate
[forward](../results/output-locality-2026-11-07/selected-forward01-growth/growth.json)
and [reverse](../results/output-locality-2026-11-07/selected-reverse01-growth/growth.json)
exports; those finite-range slopes do not prove asymptotic complexity.

The separate default-policy check at 64K also fails the screen. Dense-family
CPU ratios span 1.004–1.107× across the individual observations; star ratios
span 1.890–1.975×. See the complete
[default forward](../results/output-locality-2026-11-07/default-forward01-analysis/SUMMARY.md)
and [default reverse](../results/output-locality-2026-11-07/default-reverse01-analysis/SUMMARY.md)
tables. These are different contraction policies and are not pooled with the
selected configuration.

## Logical work rules out one explanation of the selected loss

Separate instrumented runs check all 60 inputs, three arms per input. The
identity-copy arm reproduces all 65 solver counters exactly in every case.
For selected KKT, 40 of 48 packed inputs also match every counter. The other
eight change only LCA microtable counts, microtable cells and initialized
slots. The largest initialized-slot difference is 80, against roughly
80.8 million slots. Contraction, sampling, filtering and recursion-volume
counters are identical across all 48 original/packed pairs.

Thus the selected policy's measured loss is not accompanied by an expanded
recursive graph workload. These are explicit solver counters, not a complete
instruction or allocation model. They exclude the preprocessing passes.
The [selected work export](../results/output-locality-2026-11-07/selected-work01-analysis/work.json)
retains every field and difference.

For default KKT, nine of twelve renamed inputs change solver counters, often
including sampling volumes. Its bucketed quotient order depends on component
numbering. A vertex permutation can therefore change the subsequent sampling
trajectory even with the same seed. All outputs still equal the independent
MST. See the [default work export](../results/output-locality-2026-11-07/default-work01-analysis/work.json).

## Why the isolated map result does not promise this optimization

There are at least two source-level reasons to expect a weaker effect, besides
the measured preprocessing cost. These are inferences, not measured miss rates.

First, finding the hot vertices requires an initial randomly indexed degree
scan. The candidate pays that access cost before knowing the permutation. This
particular implementation uses 64-bit degree counters; a carefully bounded
32-bit variant could reduce its constants and has not been measured here.
Rejecting this candidate is not a claim that every layout policy must lose.

Second, the fused second-minimum scan performs a dependent lookup in
`minimum2` after reading the first component map. At 64K vertices in the leaf
family, the packed frequently accessed portion of the component map is 64 KiB,
but `minimum2` has 16K eight-byte entries, another 128 KiB. Their combined
payload is about 192 KiB before accounting for the edge stream or other state.
The previous map-only replay omitted the second array and its update. A 64-KiB
isolated map fitting within the reported 128-KiB P-core L1D capacity does not
mean the complete loop's working set fits. No cache/TLB events or residency
were measured in these whole-solver campaigns.

A lower-overhead next experiment is narrowing an already finalized component
map when its observed ID range fits, with an exact wide fallback. That can cost
one vertex pass rather than two additional edge passes and a full edge copy.
It is a proposed experiment here, not an unmeasured speedup claim.

The host had background activity and was not certified idle or pinned to a
particular core. The paired orders, retained load readings and exact input
checks bound these observations to the captured binary and protocol. They do
not establish a universal performance result or an inherent laptop barrier to
expected linear work.
