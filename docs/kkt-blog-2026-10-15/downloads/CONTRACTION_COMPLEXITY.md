# What contracting Borůvka guarantees

Source audit, 15 November 2026. The contraction bounds below are deterministic
**word-RAM work bounds**; the separately labeled sampling bound assumes ideal
independent randomness. Neither is a fitted timing curve or a new benchmark
result. Assume the documented loop-free input, distinct edge weights, valid
endpoints and representable integer indices. Vector append/storage operations
use their ordinary amortized cost model; this is not a C++/allocator refinement
proof or a promise of constant measured nanoseconds per operation.

## Which implementation?

| Control | Actual operation | Output boundary |
| --- | --- | --- |
| [Modern packed/composed/fused controls](frontier-evidence.tar.gz) | Repeated retained-edge contraction using the same helpers available to selected KKT | Returns the accumulated ID vector directly; no hashing, sorting, sampling or filtering |
| Deduplicating compactor | Repeated [`boruvka_step`](frontier-evidence.tar.gz); stamped destination buckets keep one cheapest edge per unordered quotient pair | The helper returns IDs in a vector; the historical [benchmark wrapper](frontier-evidence.tar.gz) additionally constructs a hash set |
| Historical [retained control](frontier-evidence.tar.gz) | Calls the unpacked, one-round retained helper | Additionally constructs a hash set |
| Original [`boruvka`](frontier-evidence.tar.gz) | Repeatedly scans the original graph and original vertex arrays; does not materialize shrinking quotients | Returns edge tuples, but uses an ID hash set within each round |

The modern controls are separate fixed policies, not a graph-dependent choice of
whichever kernel happened to win. Historical rows must not be relabeled as these
newer controls. The generic bounds below concern the contraction core and vector
output. A legacy hash conversion adds its own assumption: arbitrary IDs can force
quadratic insertion-chain work, as the existing [collision witness](frontier-evidence.tar.gz)
demonstrates. Borůvka itself does not require randomness or expected hash costs.

The original implementation also has a narrower operational domain: its loop
tests `graph_cc > 1` without a no-progress exit. A disconnected graph can therefore
fail to terminate. The contracting controls stop when no edges remain and support
disconnected graphs and isolates. Keep an all-algorithm comparison connected
unless the original implementation receives a separately validated repair.

## Charge the surviving edges, not just the rounds

Let `(n_i,m_i)` be the input size of round `i`. A one-round helper costs
`O(n_i+m_i)`: minimum-edge scans; successor walks that mark and finalize each
vertex at most once; isolate removal; and quotient emission. The deduplicating
helper's [stamped buckets](frontier-evidence.tar.gz) traverse every crossing edge
once, without comparison sorting, hashing, or clearing an entire vertex array
for each bucket.

Let `n` include initial isolates, `q` count initial nonisolated vertices, and `s`
be the size of the largest original connected component. Every surviving
component contains at least two active vertices from the previous round.
Completed components and isolates are discarded. Thus

\[
n_1\le q/2,\qquad n_{i+1}\le n_i/2\ (i\ge1),\qquad
\sum_i n_i\le n+q\le2n.
\]

An isolated input vertex is charged initially, not on every later round. There
are at most `O(log(s+1))` nonempty rounds. At most `n-c` result IDs are appended,
where `c` is the original component count including isolates. Consequently

\[
W=O\!\left(n+\sum_i m_i\right)
 =O\!\left(n+m\log(s+1)\right).
\]

The sum of actual round edge counts is the more informative graph-specific
quantity. Every nonempty round scans its input edges, so this volume is also a
lower bound on the work. For a forest, every quotient is still a forest and
`m_i<n_i`; **both contraction policies take `O(n+m)` work**, even if contraction
requires logarithmically many rounds.

More generally, the cycle rank `μ=m-n+c` cannot increase under contraction,
self-loop deletion, parallel-edge deletion, or isolate removal. Since
`m_i=n_i-c_i+μ_i≤n_i+μ`, another bound is
`O(n+μ log(s+1))`. This explains why few-cycle inputs need not realize the general
worst case.

### Deduplication gives a stronger density bound

After the first deduplicating round, the quotient is simple. Therefore, for
`i≥1`,

\[
m_i\le \min\!\left(m,\binom{n_i}{2}\right)
\le \min(m,q^2/4^i).
\]

For `m>0`, summing the initial `m` scan, the rounds before `q²/4^i` drops below
`m`, and the subsequent geometric tail gives

\[
W_{\rm dedup}
=O\!\left(n+m\left[1+\log_+(q^2/m)\right]\right),
\qquad \log_+x=\max(0,\log_2x).
\]

This derivation also permits a multigraph input: the initial scan still costs
`m`, and later quotients are simple. For a **simple input**, the familiar weaker
bound is `O(n+min(q²,m log(q+1)))`. The original
[KKT paper, Theorem 4.1](https://www.cs.cmu.edu/~guyb/paralg/papers/KargerKleinTarjan95.pdf#page=5)
states the corresponding `O(min(n²,m log n))` bound for Borůvka on its
no-isolate, simple-quotient domain. The density-sensitive expression above is
our direct summation of the inspected implementation's round bounds.

Thus a dense deduplicating compactor can already have linear work. Sparse
input alone does not ensure linear work: contractions can turn a sparse graph
into dense quotients. Conversely, a simple planar graph remains planar after
contraction and deduplication, giving `m_i=O(n_i)` and a linear total. Retaining
parallel edges removes that particular argument.

### Packed keys and fusion change constants

The [packed key](frontier-evidence.tar.gz)
encodes signed-weight order and edge-position ties in one word. The
[composed helper](frontier-evidence.tar.gz)
precomposes endpoint maps. Neither changes the number of logical contraction
rounds or deletes additional crossing edges.

The [fused helper](frontier-evidence.tar.gz)
performs two logical rounds in `O(n_i+m_i)` work while avoiding the intermediate
edge-vector materialization. Its first component array may contain isolates;
the second walk skips inactive entries and the final quotient removes them.
The **active final vertex count** is at most `n_i/4`. Repeating fused blocks
therefore sums every other logical round's input volume, up to constant-many
scans per block. This improves constants but does not remove the possible
`m log n` term.

## Why the dyadic attachment family can favor KKT

The [`leaf_distance4` generator](frontier-evidence.tar.gz)
builds a simple connected core on `n/4` vertices, including a path backbone and
random additional edges. Each core vertex receives three cheaper pendant
leaves. Every core edge `(u,v)` receives the tier
`floor(log₂(u XOR v))`, then a unique shuffled rank within its tier. Thus
"distance" means a **dyadic cluster order in the hidden core numbering**,
not Euclidean distance; the final integer rank weights need not satisfy the
triangle inequality.

This weight organization forces a precise contraction schedule. In the first
round, each leaf chooses its sole edge, and its center chooses a local edge:
all four vertices of each star merge. The quotient has `n/4` vertices and
`m−3n/4` edges. In the second round, each core vertex's cheapest edge joins its
unique sibling `(0,1),(2,3),…`; the backbone guarantees that edge. All other
incident core edges belong to higher tiers. Both endpoints select the same
edge, so exactly sibling pairs merge. For the current
[retained-edge, fused KKT configuration](frontier-evidence.tar.gz), this leaves

\[
q=n/8,\qquad r=m-7n/8.
\]

More generally, after `j` core rounds, components are consecutive blocks of
`2^j` hidden core vertices. Each block has a backbone edge to its sibling of
tier `j`; any edge leaving their parent block has a higher tier. Distinct
weights make both siblings choose the same cheapest inter-block edge. This
proves exact pairwise contraction throughout the core hierarchy. Long-range
chords can remain crossing edges for many of those rounds. The number actually
retained, including losses to deduplication, requires a work trace; the generator
alone does not establish measured edge volumes or the adversarial lower bound
proved in the next section.

KKT has a different way to discard those chords. Condition on the fixed
post-contraction quotient. If every edge is sampled **independently** with
probability `p`, `F` is the sample's correct minimum spanning forest, and the
filter correctly retains exactly its F-light edges, the
[KKT sampling lemma](https://www.cs.cmu.edu/~guyb/paralg/papers/KargerKleinTarjan95.pdf)
gives `E[|F-light|]≤q/p`. The argument also applies to distinct-weight parallel
records: in increasing weight order, an edge's light status depends only on
earlier sample choices, and sampled light edges are precisely `F`. See the
[conditional derivation](frontier-evidence.tar.gz).
At the selected `p=1/8`,

\[
\mathbb E[|F\text{-light}|]\le n,\qquad
\frac{\mathbb E[|F\text{-light}|]}{m}\le\frac1d,\qquad
\frac{\mathbb E[|F\text{-light}|]}r\le\frac1{d-7/8}
\quad (m=dn).
\]

For `d=16`, the last bound is about **6.61% of the root quotient's edges**.
This is an upper bound on expected survivors under ideal sampling, not a
measured retention percentage, a guarantee for one PRNG seed, or a total-runtime
prediction. Sampling, recursively solving the sample, and verifying all `r`
edges still cost work. The potential advantage is replacing many later scans
of heavy edges with a filter whose survivor budget depends on the much smaller
vertex count.

The paired `leaf_shuffled4` control keeps the same topology, cheap stars, vertex
labels, and physical edge-record permutation for a given seed and size; the
generator uses [separate RNG streams](frontier-evidence.tar.gz).
It shuffles core weights across all core edges, removing the forced sibling
schedule and allowing larger components to merge in one round. Whether that
happens, and how much scan volume it saves, remains a measurement question.
This contrast tests weight organization without supplying contiguous labels or
sorted input to either solver.

This argument explains an opportunity against repeated contraction, **not an
inherent hardness result for Prim**. The [current Prim](frontier-evidence.tar.gz)
builds adjacency once, scans each adjacency entry once, and updates its ordered
set only on a successful improvement. Cheap leaves can help it too. The dyadic
order changes traversal and decrease-key behavior, but does not by itself prove
many successful updates per vertex. Attributing a measured Prim loss needs
separate update/queue counts and allocation or execution-cost evidence.

## An explicit lower bound for both contracting controls

This construction is a diagnostic adversarial family, not an application dataset
or a measured KKT victory. It uses no equal weights or parallel input edges.

Take `L=2^h`, `h≥1`. Create two paths with vertices
`a_0,...,a_(L-1)` and `b_0,...,b_(L-1)`. Add the matching

\[
(a_i,b_{\operatorname{rev}_h(i)}),\qquad 0\le i<L,
\]

where `rev_h` reverses exactly `h` binary digits, including leading zeroes.
The resulting connected simple graph has `n=2L`, `m=3L-2`, and maximum degree
three.

**Choose path weights precisely.** The path edge across cut `r`, between
positions `r-1` and `r`, has key `(ν₂(r), side, r)`, where `1≤r<L`,
`side∈{0,1}`, and `ν₂` counts factors of two. Assign the `2L-2` path edges
distinct integer ranks `0,...,2L-3` in lexicographic key order. Give matching
edge `i` weight `2L-2+i`. All weights are distinct, and every matching edge is
heavier than every path edge. IDs can independently be dense unique integers.

**Exactly pairs contract.** Inductively, after `j<h` rounds, each path consists
of contiguous blocks of `2^j` original vertices. Its remaining cuts are
`r=t·2^j`. Cuts with odd `t` have level `ν₂(r)=j`; cuts with even `t` have
strictly larger level. Each quotient vertex has exactly one incident odd cut:
the cut pairing blocks `(0,1),(2,3),...`. Any other incident path cut is heavier,
and all matching edges are heavier still. Both endpoints therefore choose that
same pair edge. No chosen edge joins different pairs or the two paths. One round
contracts exactly these pairs, establishing the induction. Distinct weights
make this independent of edge record order and quotient numbering.

**Deduplication cannot remove the matching early.** After `j` rounds, matching
edge `i` joins the block pair

\[
\left(\left\lfloor i/2^j\right\rfloor,
      \left\lfloor\operatorname{rev}_h(i)/2^j\right\rfloor\right).
\]

The first coordinate reveals the high `h-j` bits of `i`; reversing the second
reveals its low `h-j` bits. When `2j≤h`, these sets of bits cover all `h` bits,
so the pair determines `i` uniquely. The `L` matching edges remain distinct
quotient pairs. They also remain crossing edges, since the two paths have not
merged. Thus for `0≤j≤floor(h/2)`, both controls have

\[
m_j=L+2(L/2^j-1)\ge L.
\]

The mandatory minimum scans alone cost at least
`L(floor(h/2)+1)=Ω(Lh)=Ω(m log n)`. Packed minima and composed maps preserve
these distinct-weight choices. Fusion still scans at least `L` edges in each
of `Θ(h)` two-round blocks over this interval, so it has the same lower bound.
The construction is asymptotic in a growing-word model; any fixed-width build
realizes only the range allowed by its vertex, edge and cost domains.

Replacing bit reversal with the identity matching produces an ordinary ladder.
Its `L` rungs survive `Θ(h)` rounds **only when parallel quotient edges are
retained**. Deduplication merges those rungs geometrically. This contrast makes
the role of deduplication visible rather than conflating the two controls.

KKT's sampling/filtering may avoid repeatedly carrying those heavy edges, but
the theorem does not predict a practical crossover. Sparse samples can remain
disconnected, and verifier constants can outweigh the saved scans. A future
experiment must retain all competitors and charge the full solver call.

## Fair timing boundary for the new search

Use a common immutable tuple input. Construct KKT/contracting-B `problem` objects
inside their timed adapter calls, including conversion, allocation and owned
temporary cleanup. Let classic algorithms return their native edge-tuple vectors
and let KKT/modern B return native ID vectors. Normalize IDs and validate the
forest after timing; exclude returned-output destruction for every algorithm.
Do not add a timed hash-set or ID-vector conversion to a competitor that does
not naturally perform it.

This is a **common-input, native-output task comparison**, not identical output
representations: result payload sizes differ. It is a new explicitly labeled
contract, not a replacement for older set-returning benchmark rows. With the
unrepaired original Borůvka included, inputs must be connected.

All source links above point to the reproduction archive; original file references and line anchors remain in its `source-snapshot/benchmark/all_solver_frontier/CONTRACTION_COMPLEXITY.md`.
