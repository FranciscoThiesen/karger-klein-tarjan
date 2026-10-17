# Root-only omission of the two initial Borůvka contractions

**The weighted-MSF algorithm still has expected O(n+m) work if only the root skips its two contractions, p remains 1/8, and both children use the ordinary two-contraction solver.** This follows directly from the weighted sampling lemma; it does not require transferring the connected-components result. It does not promise faster execution. The root verifier can be substantially larger, and recursive work, output order and random-number consumption will change.

This is a source/theory note, not an implementation or release. The baseline is the **selected experimental** prefix policy at source revision `031062b944b6d060b7549f2d1a0925c8343e5d20`, currently in prefix worktree HEAD `883be8c0b7723fc9e0d5aefb51fb84c28c6fe5bf`; it is not the public default. `PROVENANCE.json` binds the inspected source bytes. The domain is loop-free undirected inputs, distinct weights and unique edge IDs, represented within the existing signed-index/shift domain. Retained parallel records are allowed. Isolates and disconnected graphs are handled as an MSF problem, and N means n+m.

The motivating [SEA 2021 paper, §4, p. 23:8](https://cs.au.dk/~gerth/papers/sea21.pdf) studies external-memory connected components. It preserves expected O(Sort(E)) I/Os when omitting root contractions and discusses avoiding disk intermediates. Its sample-forest contraction is simpler than weighted F-heavy verification. Neither its measured performance nor its I/O coefficient is evidence for this in-memory weighted implementation.

The weighted ingredient is [Karger–Klein–Tarjan, §2 Lemma 1 and §3](https://people.csail.mit.edu/karger/Papers/mst.pdf): independently sample each edge with probability p, find that sample's MSF F, and the expected number of F-light original edges is at most n/p. Deleting F-heavy edges preserves the original MSF by the cycle property. Edges whose endpoints lie in different F components remain light. This permits an uncontracted root to sample, solve the sample normally, recover F in original coordinates, filter the original graph, and solve the retained graph normally. Return the latter solution; **do not append the sample forest as though all its edges were safe original cut edges**.

Here is an explicit extension of the existing [source-level baseline accounting](/Users/random_person/Desktop/kkt-prefix-label-depth/docs/prefix-label-depth/ALGORITHM_AUDIT.md:3). Let S(n,m) be expected *total input-edge volume over all recursive calls*, counting the current call, not elapsed time or the 65 counters. Ordinary two-contraction calls leave v≤n/4 vertices and e≤m edges before sampling. Their sample and filtered children have at most v vertices, expected edge counts pe and v/p, respectively. Assume fresh independent sampling coins and linear local work in n+m, including verification.

Set A=1/(1−p), B=1/[2p(1−p)]. Strong induction on the smaller child vertex counts gives

```
S(n,m) ≤ m + A·pm + A·n/(4p) + B·n/2
       = A·m + B·n.
```

Empty and early-terminal cases only decrease the bound. Isolates removed by contraction do not weaken the quarter bound for the active output. Total input-vertex volume obeys V(n)≤n+2·V(n/4)≤2n. Thus ordinary p=1/8 has

```
S(n,m) ≤ (8m + 32n)/7,    V(n) ≤ 2n.
```

For one uncontracted root, both children have at most n vertices; their expected edge counts are at most pm and n/p. Applying the already-proved ordinary bound separately to those children gives

```
S_skip(n,m) ≤ m + A·pm + A·n/p + 2B·n
            = m/(1−p) + 2n/[p(1−p)]
            = (8m + 128n)/7          at p=1/8,
V_skip(n)   ≤ n + 2·(2n) = 5n.
```

Linearity of expectation suffices; no independence between the two child sizes is asserted. These are loose bounds on *different recursion trees*, not a fourfold runtime prediction or a comparison of actual edge counts. Together with linear per-call work they establish expected O(n+m). The argument is for one exceptional root. Omitting contractions recursively would remove the vertex-shrink premise and is not justified by this proof.

The cost model is exactly the baseline's existing one: linear F-heavy verification on the actual equal-leaf-depth Borůvka helper trees, constant-time word operations, and amortized dynamic-array operations. The unchanged source audit explains median-table size and path-search amortization; arbitrary skewed helper fixtures are not its complexity domain. Original prefix construction always builds the depth-RMQ fallback and adds linear label passes; overflow still uses constant-query RMQ. Public unordered-set conversion retains its existing hash-model/domain caveat. No claim is made about unlimited-size fixed-width execution, allocator internals, cache misses, stack limits or actual scheduling. The source's one-word low-bit predicate implements probability 1/8 under ideal uniform words; a seeded `mt19937` stream is not a proof of independent sampling over all inputs.

The practical size tradeoff is visible before any experiment. Write (n₂,m₂) for the ordinary root's graph after two contractions, when it reaches sampling. Then n₂≤n/4 and m₂≤m. The proposed root would instead use (n,m):

| Root quantity | Ordinary selected path | Root contractions omitted |
|---|---:|---:|
| Sampling edge visits / RNG draws | m₂ | m |
| Expected sampled records | m₂/8 | m/8 |
| Existing sample reserve request, Edge records | floor(m₂/2) | floor(m/2) |
| Verifier input vertices / edge records | n₂ / m₂ | n / m |
| Expected F-light records | ≤min(m₂,8n₂), hence ≤2n | ≤min(m,8n) |
| Remaining-edge reserve request, Edge records | m₂ | m |

These are size bounds and reserve requests, not measured capacities or RSS. The current sampler reserves half the input even at p=1/8, and the filter reserves all input edges; root omission must not silently combine a reservation change. With 16-byte Edge records, those requests alone are 16·floor(m/2) and 16m bytes at the uncontracted root. Their ownership can overlap with the input and recursive objects. Removing the two quotient buffers saves different storage; net peak memory must be measured rather than inferred from one removed allocation.

For the measured densities m=32n and m=16n, root sample expectations become 4n and 2n records. The 8n light-edge bound is respectively one quarter and one half of the input count; it is not a predicted survivor count. The corresponding ordinary-root bound is at most 2n, and may be much smaller. If ordinary contraction already finishes the graph, it never samples or verifies at all; omission adds those stages. Forests and low-crossing inputs are therefore important retained loss cases.

The verifier does not blindly construct one giant helper. It partitions by F components, and only within-component original edges enter individual path-query helpers; cross-component edges stay light. For a nontrivial component with t original vertices and q queries, its actual Borůvka helper has fewer than 2t vertices and equal-depth leaves. Prefix labels use 16 bytes per helper vertex while retaining the depth RMQ; the gather/scatter path retains an int ancestor per query and a byte mark per query, plus requested-answer and tree storage. Root omission raises the largest *possible* component from n₂ to n and aggregate partition work from n₂+m₂ to n+m. It can also change the component distribution and helper eligibility; neither a fourfold actual helper peak nor a monotone peak-memory increase follows. Record actual per-helper vertices, q, label bits, eligibility/fallback and maximum live storage if this is implemented. Do not substitute cumulative helper volume for a single-helper peak.

A minimal future correctness/measurement design would make a single root-only dispatch decision, then call the unchanged selected solver for both descendants. Sample positions must still index the exact immutable root edge sequence during forest recovery; original IDs remain unchanged. Prefer an explicitly borrowed immutable root graph through sampling/filtering rather than silently adding a full input copy or consuming the public input. Keep empty-root handling, disconnected forests, isolates, zero-sample draws and early-completing forests explicit. If the expected old public API accepts loops or ties beyond this selected domain, that is a separate contract question, not silently covered by this theorem.

Fresh native and sanitizer full-solver tests should require independent MST/MSF certificates, the unique-weight MSF ID set and cost, input immutability, valid ID recovery and reproducibility within each variant. Existing focused helper tests stay useful, but exact selected-ID *sequence*, full `mt19937` terminal state, unchanged future sampled graphs, all-65 equality or the fusion's four-field delta are inappropriate cross-variant requirements: the root samples a different ordered edge population and consumes m rather than m₂ draws. A distinct tiny dispatch check should prove exactly one skipped level and ordinary descendants. Root-after-two counters must not be presented as measurements of contractions that never happened.

The first comparison should retain the fixed complete input matrix and both AB/BA orders, expose all losses and both clocks, and report ordinary and omitted-root work/phase counts separately. Use the existing certificates and bounded owner, not a new benchmark framework. Inspect root sample/filtered sizes and component/helper maxima alongside contraction, partition, gather and path-solve costs. A full-solver V6 diagnostic may compare instructions/N, cycles/N and clocks, but it will conflate changed logical work, recursion and access patterns; it is not an isolated cache or CPI experiment. More seeds are useful for checking the changed random trajectory, and any added seed set should be declared before results. Host quietness and counter/core-placement limitations remain explicit. No native measurement, code change, new fit or adoption has occurred for this idea.
