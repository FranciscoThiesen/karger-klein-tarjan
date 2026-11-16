# A confirmed KKT winning region

15 November 2026. **Current KKT beats every one of the seven declared controls
on a connected, distinct-weight family at practical sizes.** The new comparison
uses the current vector API and gives retained Borůvka the packed, composed and
fused contraction kernels available to KKT. These results do not reuse October
baseline timings or claim superiority over every possible MST implementation.

![Measured crossover, including shuffled losses and fresh confirmation](frontier-crossover.svg)

## The region and the independent confirmation

The initial discovery grid contains `leaf_distance4` and its shuffled-weight
twin at `n={65536,131072,262144}` and `m/n={16,24,32}`. All **nine hierarchically
weighted ("ordered") cases** beat all seven controls by at least 10% in paired
medians on both wall and process CPU clocks. **None of the nine shuffled** cases
beats every control.
The graph/sampler pair here is `(35000011,350003)`; this is discovery, not nine
independent confirmations of one selected hypothesis.

A separately declared 13-case smaller-size extension locates the boundary.
At density 16, discovery loses at 4,096, narrowly leads at 8,192, and leads by
at least 10% at 16,384 and every larger measured size through 262,144. At density
32, the all-control lead begins at 16,384 in discovery; the ≥10% condition begins
at 32,768. The density 24 sweep starts at 65,536, so it supplies no earlier losing
point.

We then selected three density 16 locations by the written rule and used two
fresh graph/sampler pairs `(35000047,351113)` and `(35000063,351119)`, with reversed
base order and eight balanced repetitions each. Discovery and confirmation are
analyzed separately. Here **ratio means median of matched KKT/control ratios**,
not ratio of independently pooled times:

| Vertices | Edges | Worst paired median across seven controls, both clocks and both fresh pairs | Conclusion |
|---:|---:|---:|---|
| 4,096 | 65,536 | 1.081529 | KKT still loses; original Borůvka limits it |
| 16,384 | 262,144 | 0.872161 | At least **12.78% less time** in paired medians than every control in each stratum |
| 262,144 | 4,194,304 | 0.768368 | At least **23.16% less time** in paired medians than every control in each stratum |

The independently checked losing-to-winning bracket is therefore
**(4,096, 16,384] vertices at m=16n**, not a fitted crossing at an invented exact
size. We did not independently confirm every intermediate point or prove the
lead persists beyond the measured range. The 8,192-vertex case remains a
near-parity discovery point. The stronger 10% condition concerns each stratum's
median: individual rounds meet it in **12/16 trials at 16,384** and **15/16 at
262,144**. All 16 individual trial blocks at each winning confirmation size
nevertheless favor KKT against all seven controls on both clocks. These are
descriptive comparisons, not a statistical significance claim.

## The complete endpoint comparison

At 262,144 vertices and 4,194,304 edges, these are **absolute medians of 16 calls**
per algorithm across the two fresh pairs. The paired ratios in the last column
are a different statistic; dividing the displayed absolute medians will not
necessarily reproduce them.

| Algorithm | CPU median (ms) | Wall median (ms) | Median paired KKT/control CPU ratio |
|---|---:|---:|---:|
| KKT | 198.194 | 198.443 | — |
| Kruskal | 264.752 | 264.986 | 0.733325 |
| Prim | 422.585 | 422.912 | 0.465881 |
| Original Borůvka | 397.311 | 398.059 | 0.497513 |
| Deduplicating Borůvka | 1047.182 | 1048.738 | 0.189476 |
| Retained Borůvka, packed | 320.394 | 321.016 | 0.611163 |
| Retained Borůvka, composed | 304.991 | 305.215 | 0.651955 |
| Retained Borůvka, fused | 257.341 | 257.712 | 0.766006 |

![All eight algorithms, including the strongest contraction control](frontier-all-solvers.svg)

## Why this organization helps

These are synthetic leaf-attached cores, not Euclidean or application graphs.
Every core vertex has three cheap leaves. Core weights are ranked first by
`floor(log2(u XOR v))`, then uniquely within each level. The guaranteed backbone
connects every dyadic block to its sibling. Cheap leaves disappear first;
thereafter the ordered weights force sibling-pair merges, even while many
long-range edges remain. Random labels and record order conceal this hierarchy
in the arrays. The shuffled twin preserves topology, labels, order and the
weight multiset, while disrupting the merge schedule.

An **untimed, separately instrumented trace** uses exactly the discovery graph
and sampler at n=262,144, m/n=16. Its input/MST fingerprints match the timing
captures. The trace covers KKT, deduplicating Borůvka, retained composed Borůvka,
and retained fused Borůvka on both graphs: all eight outputs match the
independently certified reference MSTs. Fused blocks are also checked against
the composed single-round quotient chain.

| Operation count | Ordered weights | Shuffled twin |
|---|---:|---:|
| Retained Borůvka logical rounds | 17 | 8 |
| Retained single-round input edges, summed | 63,313,860 | 28,846,195 |
| Fused Borůvka calls (two-round blocks, except final early exit) | 9 | 4 |
| Fused call-input edges, summed | 33,076,635 | 15,204,236 |
| KKT recursive call-input edges, summed | 5,163,998 | 4,912,368 |

These rows have different scopes. Call-input volumes are **not total operation
counts**; KKT additionally pays for sampling and verification. The within-row
comparison is informative: ordering multiplies fused Borůvka's input volume by
2.18, while KKT's recursive input volume changes by a factor of only 1.05. This
directly supports the repeated-contraction explanation, without assigning a fraction of runtime
to a particular phase or cache event.

A four-size untimed check exposes the growth directly. Each entry below is the
specified input-edge volume divided by the original m; compare each column
across sizes, not as equal units of total work between algorithms.

| Vertices | Fused Borůvka call inputs / m | Deduplicating round inputs / m | KKT recursive inputs / m |
|---:|---:|---:|---:|
|4,096|5.082|3.336|1.230|
|16,384|6.015|4.207|1.232|
|65,536|6.949|5.121|1.229|
|262,144|7.886|6.051|1.231|

Thus a 64-fold input increase raises the fused continuation's normalized volume
from 5.08 to 7.89, while KKT's remains between 1.229 and 1.232 on these inputs.
This is algorithmic edge-reprocessing growth, independently of cache latency.
It is not a complete instruction ledger or a proof that the whole C++ KKT
implementation has linear RAM work. All four traces use the discovery seed and
both weight-order twins; every traced output is correct.

After KKT's first two ordered contractions, the trace confirms q=32,768=n/8
vertices and r=3,964,928=m−7n/8 edges. Under ideal independent p=1/8 sampling,
with a correct sample MSF and exact heavy-edge classification, the sampling
lemma gives **E[F-light]≤q/p=n**: at density 16, an expected survivor bound of
about 6.61% of r.
That is a theoretical budget, **not an observed root retention fraction** or a
proof about all fixed PRNG seeds. KKT's `filtered_edges` counter covers all
recursive filters and must not be mislabeled as a root measurement. Prim and
Kruskal remain empirical comparisons; forced Borůvka rounds do not prove a
superlinear lower bound for either of them on this family.

## Contracting Borůvka's complexity

For successive quotient sizes (nᵢ,mᵢ), the deterministic contraction core with
vector output has

\[
W=O\!\left(\sum_i(n_i+m_i)\right)
 =O\!\left(n+\sum_i m_i\right)
 \subseteq O(n+m\log n).
\]

Vertices halve, but crossing edge records need not. This is a worst-case bound,
not an expected-linear theorem: the algorithm itself is deterministic. A random
input expectation requires a graph/weight distribution. If remaining edges
shrink geometrically, both controls take O(n+m); forests are one example.
Deduplicating simple quotients additionally give
`O(n+min(n²,m log n))`, and the sharper density-sensitive bound
`O(n+m[1+log₊(q²/m)])`, where q counts initially nonisolated vertices. Simple
graphs at quadratic density and graphs with planar simple quotients can
therefore already take linear work under this compactor. Retaining parallel
edges removes that simple-quotient cap. Fusing two rounds changes constants,
not this distinction.

The [source-derived proof and distinct-weight lower-bound construction](CONTRACTION_COMPLEXITY.md)
show that even a maximum-degree-three family can force Ω(m log n) work in both
controls. The [original KKT paper, Theorem 4.1](https://www.cs.cmu.edu/~guyb/paralg/papers/KargerKleinTarjan95.pdf#page=5)
also states the coarse simple-graph Borůvka bound. None of these bounds predicts
a universal hardware crossover.

## Correctness, timing and scope

37 inputs, **2,368 timed solves + 296 retained warmups**; every output, exact input
equality and clock guard passes. Every fixture has distinct positive weights,
a separate comparison-sort/DSU reference, and an independent cycle certificate.
Native and ASan/UBSan self-tests each passed 404 checks, including empty graphs,
disconnection, parallel edges and sparse signed IDs for the supporting controls.
The all-algorithm timing cases stay connected because original Borůvka lacks a
no-progress exit for disconnected input. The analyzer has 28 integrity/statistics
checks and a separate raw-data audit reproduced the conclusions.

All eight arms receive the same tuple input. KKT/contracting arms pay for their
input conversion, allocations and owned temporary destruction inside the timer.
Classic solvers return native tuple vectors; KKT/contracting controls return ID
vectors. Native output payloads differ. Output validation and returned-output
destruction are excluded for all arms. No timed hash conversion was imposed on
classical controls; no graph-family-specific solver policy was introduced.
Kruskal uses the repository's comparison sort; Prim uses its set frontier.
The historical unpacked retained wrapper is not an additional ninth arm.

Machine: Apple M3 Max, 16 cores, 128 GiB. Timed build: Apple Clang 15, arm64, O3,
assertions enabled, all eight selected KKT switches. Shared-machine one-minute
load snapshots range 4.90–7.74; the machine is **not certified idle**, there is no affinity lock, and
existing system-wide swap use was about 7.8 GiB. Swap occupancy alone does not
establish paging during these solves. Both clocks are retained; no cache-miss,
energy, or frequency attribution is claimed. Results describe this build and
these conditions, not every laptop, compiler, family or optimized MST library.

Measured native SHA256:
`a161a8cc85dc481021dbc9241372c4a063975b7be4246db34f914b50a99dd078`.
The final builder removes an unused unsupported work-target option. A clean
rebuild reproduces **the exact measured native binary**, and the native and
sanitizer object hashes all match their first builds. The rebuilt sanitizer
binary has a different hash; its own ASan/UBSan self-test passes all 404 checks.
The instrumented trace is separate and supplies no timings. Production solver
sources were not changed by this campaign: this is a new comparison and
mechanism investigation, not a new algorithm implementation.

## Reproduce and inspect

The [protocol](FRONTIER_PROTOCOL.md) records discovery and the
smaller-size extension before their runs, plus the confirmation selection rule.
The [harness](frontier-evidence.tar.gz),
[build tool](frontier-evidence.tar.gz),
[runner](frontier-evidence.tar.gz),
[paired analyzer](frontier-evidence.tar.gz),
[plotter](frontier-evidence.tar.gz) and
[trace](frontier-evidence.tar.gz) are provided.

[All discovery cells](frontier-region.svg) retain losses and
unmeasured gaps. Full raw captures, exact-fraction analyses, manifests and build
receipts are in the [evidence archive](frontier-evidence.tar.gz); extract it in this
directory. Native binaries, PNG previews and generated HTML are not part of the
evidence archive.

The archive also contains `source-snapshot/`: the exact production dependencies and study scripts. Copy that tree into a repository checkout before rebuilding; build receipts and per-file hashes identify the measured sources. Expanded captures and analyses can be regenerated without running native solvers. No native binaries or generated HTML are bundled.
