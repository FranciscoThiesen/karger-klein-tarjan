# Removing assumptions without hiding their costs

7 November 2026. This continues the [checked complexity investigation](../complexity-proof/RESULTS.md).
The first production repair exposes the existing selected-ID vector. Separate
experiments test degree-based relabeling, integer-weight tie ranking and narrower
component maps.
Existing cross-algorithm benchmark registrations and results remain unchanged.

## The output repair is implemented and checked

Use `kkt_edge_ids(const problem&, seed)` when the consumer needs the selected
edge IDs. KKT already accumulated those IDs in a vector; converting them into a
hash table was unnecessary for enumeration. The result has no duplicate IDs
under the documented input contract. Input is unchanged, and result order is
unspecified. The old `kkt(problem&, seed)` API still returns its original set.

```cpp
const std::vector<int> forest = kkt_edge_ids(graph, seed);
```

This removes an output-stage assumption; it does not certify every internal
expected-work premise. Callers that rebuild a hash set still pay its costs.
A flat hash table might reduce constants but retains a collision assumption.
A comparison-sorted vector or balanced search tree adds sorting/insertion work.
A bitmap indexed by the original ID reintroduces dependence on the ID range.
None is needed to enumerate already-selected edges.

The remaining set-returning verifier functions are compatibility wrappers. The
current KKT recursion calls `verifier_detail::heavy_edge_marks`, which returns
bytes indexed by current edge position, and recovers sampled edges directly by
position. Replacing every visible `unordered_set` in the repository would not
therefore remove another hash table from this recursive path. The legacy cost
and edge-recovery helpers still accept sets; they are outside these vector-API
measurements.

The native libc++ witness confirms zero insertion-chain visits for the vector
API, versus 33,550,336 for the legacy API at 8,192 colliding IDs. Both return
the exact forest and visit 8,192 edges during contraction. Release and native
LLVM 22 ASan/UBSan suites pass 8 simple tests, 16 regression groups, 214
contraction cases, and the certificate suite, including signed weight/ID
extremes. The [focused repair and receipts](../output-api/README.md) are
[published at `039a8d8e`](https://github.com/FranciscoThiesen/karger-klein-tarjan/commit/039a8d8e098b71df7aa3c0b48d874dbb19055b72).

## The real Google Benchmark fit changes on the collision family

These are new, explicitly labeled API-contract measurements, not replacements
for the historical MST comparisons. The default solver processes stars with
512–32,768 edges and unique weights. Every edge is required, providing an exact
oracle. Both APIs see the same graph; input construction is excluded and output
destruction is included. A second campaign reverses sizes and API order.

| Output / ID layout | Forward CPU fit (RMS) | Reverse CPU fit (RMS) |
| --- | ---: | ---: |
| Legacy set / dense | N (2.04%) | N (1.99%) |
| Legacy set / colliding | N² (4.26%) | N² (2.87%) |
| Vector / dense | N (3.32%) | N (3.01%) |
| Vector / colliding | N (2.88%) | N (3.67%) |

`N = vertices + edges`. These are the actual pinned Google Benchmark 1.5.2
`Complexity(oAuto)` selections, using five repetitions per size and process CPU
time. An independent analyzer reproduces all eight selections, coefficients
and RMS values directly from the raw library JSON. Google fits wall time with
the CPU-selected model; this is not an independent wall-model selection.

![Full-call timing for the two explicit output contracts](figures/output-contract.png)

At 8,192 edges, colliding-set calls take 46.45–46.77 ms and vector calls
24.29–24.32 µs across the two campaign medians. Even dense-set output costs
179.06–182.79 µs versus 24.35–24.49 µs for the vector. This unusually cheap
one-contraction family makes output allocation dominant. These factors must
not be generalized to graphs whose cost lies in sampling and verification.

No cache-level explanation is needed for the quadratic collision count. The
fit agrees with the previously measured exact loop count. Conversely, the new
linear star fits do not establish linear timing on recursive dense families.
Removing a linear output cost can even make an existing memory-cost bend more
prominent in the remaining total. Adding an extra linear scan can dilute that
bend while making every call slower. A preferable fitted label is therefore
not an optimization acceptance criterion; absolute cost and charged work matter.
Host load was substantial; all observations are retained, and no certified idle
or fixed-frequency claim is made. Google Benchmark's old Apple hardware
auto-detection reports unreliable frequency/cache metadata on this host; that
metadata is not used for the timing arithmetic or hardware conclusions.

[Protocol and runner](../../benchmark/output_contract/PROTOCOL.md),
[raw captures and source bindings](../../benchmark/results/output-contract-2026-11-07/capture02/receipt.json),
[independent fit replay](../../benchmark/results/output-contract-2026-11-07/capture02/analysis.json).
The earlier build-only attempt succeeded; the first capture was rejected before
timing because unrelated new headers changed its broad source inventory. The
final runner binds the actual default-build headers. Rejected artifacts remain.

The capture's original runner is retained byte-for-byte. A later dependency
audit verifies the external Google Benchmark header against its pinned upstream
commit; the original capture did not bind that header separately. The future
runner now does. This audit changes no measured value or compiled solver.

## Tied weights identify a failed recurrence premise

**9 November clarification:** original KKT supports equal weights. Section 1.1
of the [published paper, page 322](https://www.cs.cmu.edu/~guyb/paralg/papers/KargerKleinTarjan95.pdf#page=2)
prescribes edge numbering and consistent tie-breaking, then assumes distinctness
for exposition. A persistent ordinal and lexicographic `(weight, ordinal)`
comparisons implement that idea without sorting. The ordered scan in the
sampling lemma is a proof device, not required preprocessing. The failure below
comes from omitting that ordering in this implementation's numeric verifier.

The existing full-KKT contract requires globally distinct weights. Deliberately
violating that precondition provides a second concrete superlinear regime,
separate from output hashing and hardware access cost.

For powers of four `n >= 256`, order a path by the trailing-zero level of its
cut positions and append `8n` distinct cross-half chords. The input is simple,
with `m=9n-1`. Give every edge weight one. Stable retained-edge contraction
pairs contiguous blocks, leaving every cross-half chord until the final level.
The verifier's strictly-heavier predicate removes nothing: an existing forest
path also has maximum weight one; disconnected endpoints remain light as well.

After two contractions, `q=n/4` and `r=8n+n/4-1`. At `p=1/8`, the usual
expected-light-edge premise gives `q/p=2n`, but every sample retains all
`r≈8.25n` edges. At 65,536 vertices this is **540,671 retained edges versus
a 131,072-edge expectation bound**. Thus the required mean-size hypothesis is
false before considering cache costs. This is the sort of premise made explicit
by the [checked Lean recurrence](../../lean/kkt_recurrence/ExpectedWork.lean).
The new graph-to-code argument itself has not been formalized in Lean.

Writing `n=4^h`, the continuation branch alone processes

\[
\sum_{j=0}^{h-1}(8n+n/4^j-1)
=8nh+(4n-4)/3-h=\Omega(m\log n).
\]

This excludes additional sample-child work. The witness checks the exact
quotient sizes using the actual retained contraction helper, then checks the
full solver's counters exceed that lower bound. All tied outputs must pass an
independent spanning/minimum-cost oracle; they need not select one particular
equal-cost tree. This is a growing-word family argument with a finite,
explicitly representable tested range.

The default deduplicating implementation is a necessary negative control: on
this same input it changes quotient order and finishes in two contractions.
The lower bound is for the selected retained-edge variant, not a claim about
every configuration or every graph with ties. It does not explain the earlier
distinct-weight benchmark curves.

## Restore one global weight order with linear integer passes

Radix ranking is a convenience for this code's scalar integer comparisons, not
a requirement of the paper or a limitation of KKT to integer weights. A direct
pair implementation would need to propagate an immutable tie ordinal through
all minima, contractions, verifier transformations and path maxima. Existing
`Edge.id` and tuple-ID fields cannot simply be used as that ordinal: sampling
replaces IDs with parent positions, and disconnected verification gives query
edges local positions while retaining forest IDs. Those namespaces do not
provide a common ordering invariant.

The experimental `with_stable_weight_ranks` adapter creates unique ranks ordered
by `(original cost, original position)`. Four stable byte-radix passes handle
signed 32-bit costs after flipping the sign bit. Because the rank replaces the
working cost, temporary sample-ID remapping cannot change that global order.
Original endpoints, IDs, edge-record order, and legacy metadata are preserved.
Use the original input to calculate the original forest cost.

Refining equal weights preserves MST optimality for the original graph. It
also restores the strict-order premise for the existing verifier. On the
constructed family, ranked ties reproduce the distinct-weight controls on all
nine reported solver counters for each size and seed. Recursive input volume
per original edge stays around **1.42–1.45**, versus **4.09→8.10** for raw ties
as `n` grows from 256 to 65,536.

The adapter performs `4m` histogram visits, `4m` scatter visits, `m` edge copies,
`m` rank writes, `3m` index initialization/writes, and constant-sized histogram
work. These are separately recorded logical operations, not equivalent CPU
instructions or complete allocator accounting. Its work is `O(m+256)` in this
code's fixed 32-bit model; its copied graph and index arrays require `O(m)`
additional space. No wall-clock speedup is claimed, and neither public API
automatically applies the adapter. The opt-in code and all validation outcomes
are in the [tie-regime study](../../benchmark/tied_weight_regime/README.md).

## Full-cost degree packing loses

The earlier hot-set experiment made indexed reads faster after excluding the
work needed to discover and encode the layout. A new opt-in preprocessor counts
degrees, stably places vertices with degree at least `ceil(2m/n)` first, and
copies/relabels the edges. It uses no knowledge of the fixture generator and
preserves weights, IDs and edge order. All preparation, allocation and temporary
input destruction are included in the measured solver call. Every arm uses the
same vector output; returned-vector destruction is excluded equally.

Three controls run in balanced permutations: direct solve, identity copy plus
solve, and full degree packing plus solve. The selected retained-edge policy
uses six families, four sizes from 16K to 1M vertices, and two graph seeds;
the default implementation repeats all families at 64K. Both campaigns reverse
case and arm order. All **2,520 calls**, including 360 warmups, pass their exact
independent MST oracles and continuous/steady-clock checks. An independent
reader recomputes **3,600 numerical cells** from raw records and verifies the
mirrored inputs and schedules. These are descriptive measurements on a busy
host, not confidence intervals or certified idle-core results.

Packed/original CPU ranges across the eight size/seed medians of each selected
campaign (campaigns are kept separate):

| Family | Forward order | Reverse order |
| --- | ---: | ---: |
| Hierarchical leaf/core | 1.070–1.113× | 1.074–1.125× |
| Shuffled-weight leaf/core | 1.082–1.121× | 1.079–1.142× |
| Random, m=32n | 1.109–1.139× | 1.111–1.142× |
| 2D grid | 0.999–1.081× | 1.042–1.079× |
| Hierarchical path | 1.012–1.074× | 1.010–1.085× |
| Star | 1.444–2.164× | 1.527–2.216× |

No size/family clears the predeclared 10% improvement screen on both clocks,
both graph seeds and both campaign orders. The default-policy 64K confirmation
also fails that screen. The identity-copy control is generally much closer to
parity than full degree packing. Packing is retained as a rejected opt-in
experiment, not integrated into the default solver.

![Full-cost packing, including negative controls](figures/degree-packing.png)

This is also not a useful flattening. In the forward hierarchical leaf/core
campaign, direct solver cost rises from 24.2–24.4 to 38.9–39.2 ns per `(m+n)`
item over 16K→1M vertices. Packing raises those endpoints to 26.9–27.1 and
42.7–42.9. It adds cost through the measured range.

The source helps explain why the isolated gain need not transfer. The fused
loop reads the component map and then the component's packed minimum. At 64K
leaf/core vertices, the packed hot map occupies 64 KiB, but the second-minimum
array adds 128 KiB. Their combined hot footprint already exceeds the reported
128-KiB performance-core L1D capacity, before the edge stream and other state.
The earlier map-only kernel omitted the second indexed load/update. This is a
working-set inference, not a measured cache-hit boundary or miss attribution.
The preprocessor additionally performs two full edge passes and vertex passes.
The measured conclusion is the policy's loss; the exact division among these
costs remains unmeasured.

[Frozen protocol](../../benchmark/output_locality/PROTOCOL.md),
[independent numerical checks](LOCALITY_CHECKS.json), and
[complete per-campaign results](../../benchmark/output_locality/README.md)
retain the copy controls, all losses, and separate work-count diagnostics.

The separate selected-policy work runs match every contraction, sampling,
filtering and recursion-volume counter on all 48 original/packed pairs.
Forty pairs match all 65 fields; eight change only small LCA microtable counts
and initialized-slot totals (at most 80 slots against roughly 80.8 million).
The default policy changes solver counters on nine of twelve renamed inputs,
because its bucket order can change subsequent samples. Those configurations
must therefore remain separate in causal interpretation.

## A smaller map with a bounded conversion cost

The next candidate narrows an already-computed component map. Signed successor
walks retain `int` markers. After the first labels are finalized, at most
65,536 components permit a `uint16_t` representation; larger counts keep the
wide map. One range conversion replaces the map, and the old storage is freed
before the repeated edge scans. The original edge list is neither copied nor
reordered. The dispatch is outside those scans.

The boundary requires care. First-component label 65,535 is a valid ID and
must not be treated as missing. Only after the second contraction can that
value become the inactive sentinel: active second components each contain at
least two first components, so at most 32,768 active labels remain. Exact
ordered-quotient tests exercise both sides of the 65,536 boundary, valid and
inactive high labels, isolates and the maximum final active count.

The extra logical work is bounded even across recursion. Let a call have
`n_v` vertices, including isolates. The first helper's component array may
retain isolates, so its raw component count need not halve. Its **active**
components do halve; the second contraction halves those again. Both recursive
children therefore have at most `n_v/4` vertices after isolate removal. Total
vertex mass at depth `d` is at most `n/2^d`, giving

\[
\sum_{\text{recursive calls }v} n_v \le 2n.
\]

Conversions occur on only a subset of those calls. Thus their additional
logical visits and initialized slots are at most `2n` each. This argument is
for the supported full-solver recursion, not arbitrary independent helper
calls, allocator latency or a new C++/Lean refinement theorem.

The experiment uses three solver entries: the original helper, the refactored
helper forced to retain `int`, and adaptive narrowing. The middle control
separates refactoring/code-generation effects from the width decision. Every
returned vector must match the original exactly, including order. Each of the
native, work-instrumented and LLVM ASan/UBSan builds passes 143 independent
prefix cases and 226 complete solver triples.

Both declared 66-case native campaigns close with all **2,772 recorded calls**
passing, including 396 warmups. A separate reader reproduces **10,476 numerical
exports**, including CSV values and adjacent-size growth, from raw observations.
It also checks the complete schedules, mirrored inputs, raw hashes, exact-result
records and clock gates. No observations are excluded or pooled across orders.

At 32,768 vertices, narrow/original CPU ratios span the following two graph
seeds in each campaign:

| Dense family | Forward | Reverse |
| --- | ---: | ---: |
| Hierarchical leaf/core | 0.954–0.958× | 0.949–0.957× |
| Shuffled-weight leaf/core | 0.958–0.959× | 0.959–0.965× |
| Random, m=32n | 0.946–0.954× | 0.945–0.972× |

That is **2.8–5.5% less CPU time** across these cases, with the wall medians
also improving. Narrow/forced-wide CPU ratios are 0.945–0.968 at this size,
so the modest gain survives the refactor control. These are descriptive ranges,
not confidence intervals. At 1M vertices the dense narrow/original ratios are
0.991–1.010. No case reaches 0.90 on both clocks, and therefore none passes the
full two-seed, two-order 10% improvement screen. The candidate remains opt-in.

![Full-cost narrowing and its forced-wide control](figures/map-width.png)

The large-input curve has not become flat. In the reverse hierarchical campaign,
baseline CPU rises from 24.1–24.5 to 38.9–39.1 ns per `(m+n)` item between 16K
and 1M vertices. Narrowing changes those endpoints to 23.8–24.0 and 38.5–38.9.
It saves a little time in part of the range; it does not eliminate the rising
per-item cost. These are new measurements of the explicitly labeled vector API,
not a replacement for the historical Google Benchmark fits.

The star control is especially useful: it returns before width dispatch, yet
the forward 1M candidate/original CPU ratio reaches 1.083 for one seed, while
the forced-wide/original ratio is 0.845. Those retained observations cannot be
attributed to narrowing. Code layout, allocation state, scheduling and host
activity remain possible influences; this study does not separate them. The
maximum recorded one-minute load averages are 26.23 and 16.97 in the two orders.
There is no idle-core, fixed-frequency or cache-miss certification.

The separate 66-input work run explains where the representation policy changes.
Both leaf/core families narrow the root through 256K vertices, then keep the
root wide at 512K and 1M. At 256K on the random family, one graph seed fits and
the other exceeds the component limit. Thus input vertex count alone is not the
dispatch condition. Stars record no width dispatch at any measured size.
These classifications are inferred from the recorded dispatch counts: if the
root fits, all descendants fit; a later call cannot be the first wide map.
An exact root component count is not claimed when the root remains wide.

All 65 baseline work fields match the forced-wide control on every input.
The candidate changes only the two explicitly charged conversion fields;
contraction, sampling, filtering, recursion and verifier work remain identical.
Every measured conversion total obeys `converted_vertices <= kkt_vertices <= 2n`.
This vertex-budget argument is deterministic under quarter-size child bounds;
it does not require the separate sampling lemma that bounds recursive edge
volume. Neither the counter equality nor the source argument is a full C++
refinement proof.

[Protocol](../../benchmark/map_width/PROTOCOL.md),
[complete timing tables and decision](../../benchmark/map_width/RESULTS.md),
[independent checks](MAP_WIDTH_CHECKS.json), and
[published production branches](PUBLICATION.json) keep the experiment separate
from the focused API/ranking repairs.

## The current-vector hardware refresh is complete

The bounded November 9 [whole-solver study](../hardware-refresh/RESULTS.md)
uses this baseline's production sources and vector return contract. Its 24 inputs
cover the same three dense families at 16K, 64K, 256K and 1M vertices, with both
graph seeds. Two opposite native campaign orders produce 672 recorded solves,
all correct, plus 96 same-envelope no-op observations. A separate work run
exactly matches all 1,560 baseline counter values on the corresponding inputs.

From 16K to 1M, instructions/item rise **0.8–2.2%**, cycles/instruction rise
**49.9–59.0%**, and CPU time/item rises **52.2–60.2%**. Coherent sums from the
same calls give an exact accounting identity; no independently selected medians
are multiplied. Plain calls reproduce the timing growth. Across all cases,
observed/plain CPU ratios are 0.9886–1.0116. The repeated 5% instruction-growth
screen triggers on no family/seed pair.

This closes the empirical bridge in the [completion criteria](COMPLETION_CRITERIA.md).
It localizes the finite-range bend mainly to execution cost while keeping exact
cache/TLB attribution, broader input/hardware coverage and the full C++ proof
explicitly open. No new optimization or Google Benchmark fit was substituted.

## A restricted family with nearly constant execution cost

The November 13 [locality-preserving control](../unit-cost-regimes/RESULTS.md)
uses the same solver on local/permuted grids and fixed-size dense tiled forests.
All 896 recorded solves pass. Only contiguous 256-vertex tiles meet the declared
full-range instruction/CPI/CPU flatness screen in both seeds and orders: endpoint
CPI rises 4.1–7.2% and CPU/item rises 3.0–6.2% over 64-fold growth. Sampling and
heavy filtering remain substantial in one whole-forest call.

The connected grids and permuted tiles remain in the report as failing controls.
All 65 work fields match every layout pair. This is empirical evidence for a
favorable restricted regime, not a general complexity proof: fixed component size
bounds recursion depth independently of total input size.
