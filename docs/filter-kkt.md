# Filter-KKT

A minimum spanning forest algorithm that keeps the outline of Karger–Klein–Tarjan
and is fast in practice. Implementation: [`filter_kkt/filter_kkt.hpp`](../filter_kkt/filter_kkt.hpp)
(header-only, single-threaded, C++17). Measurements:
[`benchmark/results/filter-kkt-2026-11-24`](../benchmark/results/filter-kkt-2026-11-24/README.md).

```cpp
#include "filter_kkt/filter_kkt.hpp"

std::vector<Edge> edges = ...;                 // {from, to, cost, id}, vertices 0..n-1
std::vector<int> ids = fkkt::minimum_spanning_forest(n, edges.data(), edges.size());
// or, with this repository's tuples (from, to, cost, id):
std::vector<int> ids = fkkt::minimum_spanning_forest(n, tuple_edges);
```

Weights are 32-bit integers. Equal weights, parallel edges, self-loops and
disconnected graphs are handled; the result is a minimum spanning forest.

## What was asked, and what came out

The goal was an algorithm built on KKT's ideas, without KKT's constant factors,
that is as fast as anything available in practice. The outcome has three parts.

1. **The outline of KKT survives.** Contract, sample, discard edges by the cycle
   property, recurse on what is left: that is the structure of the fast path.
2. **KKT's uniform sample does not.** The step that makes KKT linear in the
   comparison model, a uniform random sample whose forest filters the rest, was
   implemented with a new constant-time filter test and measured. It lost to the
   alternatives on every input tried, including inputs built to favour it
   (1.07 to 2.8 times slower than the default on the eight ablation graphs).
   The sample that pays is the *lightest* edges.
3. **Much of the speed is engineering below the algorithm.** A bucketed Kruskal
   whose union-find lookups do not wait on each other accounts for most of the
   gain on sparse graphs; the filter pass accounts for it on dense ones.

Measured on one machine, single-threaded:

- against a tuned radix-sort Kruskal, 1.2 to 3.9 times faster on 26 of the 27
  graphs with a million or more vertices, and 10% slower on the other one;
- against the PBBS serial minimum-spanning-forest code, 5 to 13 times faster on
  six graphs;
- against this repository's original KKT, 4.5 to 122 times faster on 13 of its
  fixtures, and 1.6 times faster on a star.

The inputs where it does not lead are listed under [Limits](#limits).

## The algorithm

```
msf(n, E):
    if E is already in weight order:  return kruskal_scan(E)     (64 probes, then one checking pass)
    if |E| <= 4.5 n:  return bucketed_kruskal(E)

    t      <- weight below which about 2.25 n edges lie      (pilot sample of 16K weights)
    light  <- { e : w(e) <= t }                              (pass 1, streaming)
    F      <- bucketed_kruskal(light); C <- components of F  (the contraction)
    if F is spanning: return F

    probe a few thousand heavy edges: what fraction joins two components of C?
    if most do:   return F + bucketed_kruskal(heavy edges), on the same union-find

    R      <- { e heavy : endpoints in different components of C }   (pass 2, streaming)
    return F + msf(|C|, R relabeled by component)
```

Two refinements matter in practice.

*Pass 2 rarely looks at component ids.* When one component holds most edge
endpoints, which is what a light prefix of average degree 4.5 produced on the
random, power-law and uniform nearest-neighbour graphs measured here, a heavy
edge is dead as soon as both endpoints are in that component.
That is two lookups in a table of one bit per vertex (125 KB for a million
vertices), not two lookups in a 4 MB array.

*The reserve band.* While copying out the light edges, pass 1 also copies the
next-lightest ones, up to about `(ln n / 2 + 2) n` edges in total, the scale at
which a random graph becomes connected. If the forest is spanning after those,
pass 2 never runs and the heavy edges are read exactly once.

## Cost

For 32-bit integer weights the running time is O((m + n) α(n)) in the worst
case, the same class as Kruskal with a radix sort. It is not KKT's expected
O(m) in the comparison model, and the measured advantage over radix Kruskal is
a constant factor.

| Step | Cost |
|---|---|
| Pilot sample, probes | O(1): at most 16K weights and a few thousand edges |
| Two streaming passes | O(m), a constant number of loads per edge |
| Bucketed Kruskal on the light prefix | O(n α(n)) when the prefix has O(n) edges: a constant number of radix passes plus union-find |
| Component labels | O(n α(n)) |
| Recursion | Geometric while rounds are good (under 30% of heavy edges survive); otherwise one bucketed Kruskal over the rest, O(m α(n)). Depth is capped at 6 |

Two qualifications. The linear bound leans on radix sorting fixed-width keys;
on badly skewed weights a bucket can be split again up to about 11 times, a
constant tied to the key width. And this is an argument from the code:
operation counts have not been instrumented the way this repository's KKT
counts its work. (The 24 November 2026 campaign measured commit `bed7b4c1`,
where the per-bucket probe walked to roots without path compression;
`dead_fraction` now uses `find_flat` so probes stay amortized α(n).)

On random-like inputs with a million vertices the time is roughly 2 ns per edge
for the two passes plus 20 to 25 ns per vertex for the light prefix. Wall time
per edge still rises with `n`, because the union-find array leaves the cache;
that rise is about as large as a `log n` factor would be, so timings alone
cannot tell the two apart.

The design favours the case where the light prefix works. A unified variant,
scatter every edge by weight once and filter the heavy buckets with the bit
table, would cost nothing extra when the prefix fails, at the price of about
half a nanosecond per edge and an `m`-sized copy when it succeeds. That trade
was not taken.

## How each KKT step maps

| KKT | Filter-KKT | Why |
|---|---|---|
| Two Borůvka steps shrink the vertex set fourfold | Kruskal on the lightest ~2.25 n edges; the union-find is the contraction | A Borůvka step on an edge list costs about four cache-missing accesses per edge per round. The light prefix typically leaves a fraction of a percent of vertices outside one component |
| Sample each edge with probability 1/2 | Sample every light edge and no heavy edge | See the lemma below: an edge is worth sampling in proportion to its chance of being a forest edge |
| MSF of the sample, recursively | The same Kruskal call that did the contraction | Contraction and sampling become one step |
| Find F-heavy edges with a linear-time verification algorithm | Endpoints in the same light component, tested with a bit table | Every forest edge is lighter than every tested edge, so path maxima are never needed |
| Recurse on the F-light edges | Recurse on the survivors, relabeled by component | Unchanged |

The literal KKT step is still in the code (`Params::sample_mode`), with spine
labels as its F-heavy test. It is off by default.

## Which edges to sample

KKT's sampling lemma says: sample each edge independently with probability `p`,
let `F` be the minimum spanning forest of the sample; then the expected number
of F-light edges is at most `n / p`. The proof extends to a different
probability per edge.

**Lemma.** Let the weights be distinct. Put each edge `e` into `S` independently
with probability `p_e > 0` and let `F` be the minimum spanning forest of `S`.
Then the expected number of edges outside `S` that are F-light is

    sum over e of  Pr[e in F] * (1 - p_e) / p_e.

*Proof.* Let `F_<e` be the minimum spanning forest of the sampled edges lighter
than `e`; it is the part of `F` built before Kruskal reaches `e`. Edge `e` is
F-light exactly when its endpoints lie in different trees of `F_<e`. Call that
event `L_e`. It depends only on the coins of lighter edges, so it is independent
of `e`'s own coin. Since `e` joins `F` exactly when `L_e` holds and `e` is
sampled, `Pr[e in F] = p_e Pr[L_e]`, and
`Pr[e not in S and F-light] = (1 - p_e) Pr[L_e] = Pr[e in F] (1 - p_e) / p_e`.
Sum over the edges. ∎

With every `p_e = p` this is KKT's bound, because the forest has at most `n - 1`
edges. The general form says more: **an edge costs survivors in proportion to
its chance of being a forest edge**, so the edges to sample with certainty are
the ones likely to be in the forest, which are the light ones.

**Corollary.** Sample every edge of weight at most `t`, and every heavier edge
with probability `p`. If the light subgraph has `c` components, the expected
number of unsampled F-light edges is at most `(c - 1)(1/p - 1)`.

That is KKT's bound with the vertex count replaced by the component count of
the light prefix: the prefix is doing the job of the Borůvka steps. It is also
where the default configuration stops following the theory. Filter-KKT samples
heavy edges with probability zero, for which the corollary promises nothing. It
replaces the guarantee with a measurement, the probe after the light phase, and
falls back to plain bucketed Kruskal when the probe says filtering would not
pay.

I did not find this per-edge form of the lemma stated in the literature I
checked; it follows so directly from the original proof that it may well be
folklore.

## Why uniform sampling loses here

Forcing the sampling step after every light phase made every graph in the
ablation suite slower than the default (median milliseconds):

| graph | default | uniform sampling forced | radix Kruskal |
|---|---:|---:|---:|
| random, n = 1M, m = 8M | 37.8 | 55.7 | 68.5 |
| random, n = 1M, m = 32M | 63.3 | 101 | 182 |
| random, n = 250K, m = 32M | 34.6 | 86.9 | 161 |
| power-law, n = 1M, m = 34M | 109 | 196 | 250 |
| 16 nearest neighbours, clustered, n = 1M | 63.8 | 179 | 91.3 |
| 64 nearest neighbours, clustered, n = 500K | 92.7 | 254 | 120 |
| adversarial weights, n = 1M, m = 16M | 122 | 207 | 113 |
| adversarial weights, n = 250K, m = 64M | 430 | 460 | 396 |

The last two rows are the inputs built for sampling: each edge is as heavy as
its later endpoint, so the light prefix contracts almost nothing and a
component filter removes almost nothing. Even at 256 edges per vertex the
sampling step only narrows its deficit; it does not win.

Three costs explain it.

- The sample has to be solved like any other edge set, at roughly 10 ns per
  edge on sparse inputs of this size, and so do the survivors.
- The pass that tests every remaining edge against the sample's forest is not
  cheap relative to what it replaces. The component filter measures about
  1.3 ns per edge with the bit table and more with label lookups, while radix
  Kruskal's entire cost on these graphs is 5 to 10 ns per edge.
- On clustered inputs the one-word label test lets many edges through (see
  [Spine labels](#spine-labels)).

The underlying reason is not specific to this machine. KKT exists to avoid the
logarithmic factor of comparison sorting. With fixed-width integer keys, radix
sorting already avoids it: Kruskal with a radix sort is a linear number of
passes over the edges plus the union-find. What is left for a sampling step to
save is a handful of nanoseconds per edge, and a filter pass over every edge
costs about that much by itself.

## The bucketed Kruskal core

All sparse inputs, the light prefix of dense ones, and every fallback run
through one routine.

1. **Scatter once by weight** into at most 1024 buckets of equal key width.
2. **Visit buckets in increasing order**, lazily. If the forest becomes
   spanning, the remaining buckets are never sorted.
3. **Probe each bucket** (24 edges) for the fraction already inside a component,
   and take one of two routes:
   - *Filter route*, when most edges are dead. Look up both endpoints of every
     edge, keep the survivors rewritten to their roots, sort only those, unite.
   - *Direct route*, when few are dead. Sort the whole bucket and run the
     ordinary Kruskal loop; a separate filter pass would only repeat its lookups.

The filter route is where the time goes on anything but the sparsest graphs, and
its loop is built so that lookups for different edges overlap:

- The forest does not change during the pass, so the lookups are independent.
  `find_flat` follows at most two parent links with conditional moves and no
  data-dependent branch; deeper paths (under 2% of lookups on random graphs)
  take a slow path. Survivors are appended with an unconditional store and a
  conditional increment.
- Parent entries are prefetched 16 edges ahead; when the parent array outgrows
  the second-level cache, a second stage prefetches the entry the first lookup
  will lead to.

Four details each made a measurable difference during development and are easy
to get wrong:

- **Do not write back an unchanged parent pointer.** A branch-free find that
  always stores makes the next lookup of the same vertex wait for that store.
  On an input where consecutive edges share a vertex this cost about 15% of
  the run time. The store is steered to a dummy when nothing changes.
- **Union by size without a branch.** Which root is larger is unpredictable
  early on.
- **Balance radix digits.** Sorting 23-bit keys as 11 + 11 + 1 bits is slower
  than 12 + 11: the one-bit pass funnels every record through two counters.
- **Prefetch again in the union loop.** A bucket's lookups touch more parent
  entries than the first-level cache holds, so the roots found by the filter
  have been evicted by the time they are united.

One observation concerns the baseline rather than the algorithm. On this
machine an LSD radix sort is about 2.5 times slower on keys that are an exact
permutation of `1..m` than on random keys of the same width, in the passes after
the first. This repository's fixtures use permutation weights, so the radix
Kruskal baseline looks weaker on them than it is in general; the benchmarks
report both weight models.

## Spine labels

The optional uniform-sampling step needs to decide whether an edge `(u, v)` is
heavier than every edge on the path between `u` and `v` in a forest `F`. KKT
uses a verification algorithm; Katriel, Sanders and Träff's I-Max-Filter uses a
table of `n log n` words. Filter-KKT uses one word per vertex.

Pick a root `r` in a tree of `F` and let `label(x)` be the largest weight on the
path from `x` to `r`. For `u`, `v` in that tree:

    pathmax(u, v) <= max(label(u), label(v)),   with equality when the labels differ.

*Proof.* The path from `u` to `v` is contained in the two root paths, which
gives the inequality. If `label(u) > label(v)`, the heaviest edge on `u`'s root
path is too heavy to be on `v`'s, so it lies on exactly one of the two root
paths and therefore on the path from `u` to `v`. ∎

So `w(u, v) >= max(label(u), label(v))` certifies the edge F-heavy with two
loads, and the test is exact unless the labels are equal. The implementation
puts `r` at the end of the heavy path of the Kruskal tree of `F`, which makes
equal labels mean "both vertices hang off the main spine at the same point".
On forests dominated by one early giant component that is rare. On forests with
a deep hierarchy of clusters it is common, the test lets many edges through,
and that is one of the reasons the sampling step loses on clustered inputs.

## Correctness

*Light phase.* Kruskal processes edges in weight order, so the forest of the
light prefix is part of a minimum spanning forest, and a heavy edge whose
endpoints it already connects closes a cycle of lighter edges.

*Ties.* A discarded edge has weight greater than or equal to every edge on the
forest path it closes. Order equal weights so that forest edges come first; the
discarded edges are then exactly the edges Kruskal would reject in that order,
and every minimum spanning forest of what remains has the minimum weight. The
same argument covers the sampling step, where the comparison against labels is
also non-strict.

*Tests.* `make fkkt-test` runs two programs. `filter_kkt_test` checks the exact
edge set against a certified reference on every fixture family in this
repository, under four parameter settings that force each internal path.
`fkkt_stress` runs randomized graphs with ties, negative and extreme weights,
self-loops, parallel edges and disconnected pieces, comparing forest weight and
size with a plain Kruskal. The stress test was also run under UBSan and under
Guard Malloc; AddressSanitizer does not start with this machine's toolchain.
Both programs also pass when built as x86-64 with clang 21 through Bazel.
Every timed run in the benchmark harness is validated as well.

## Prior art

Filter-KKT is assembled mostly from known parts, and the fast path belongs to
the filter-Kruskal family rather than to KKT proper.

- **Filter-Kruskal** (Osipov, Sanders, Singler, ALENEX 2009) filters heavy edges
  by component after solving the light side of a quicksort-style partition. A
  2023 paper by Sanders and Schimek still calls it arguably the fastest
  practical sequential algorithm.
- **PBBS, ParlayLib, GBBS, ECL-MST** all run "minimum spanning forest of the
  lightest c·n edges, then filter the rest by component" with c between 4/3 and 4.
  The contract-and-filter skeleton here is theirs.
- **I-Max-Filter** (Katriel, Sanders, Träff, ESA 2003) is the practical form of
  KKT's uniform sample: sample √(mn) edges, build their tree with Jarník–Prim,
  filter with a path-maximum table. The optional sampling step here is that idea
  with a smaller filter structure.
- **Afforest** (Sutton et al., 2018) and **MASTIFF** (Koohi Esfahani et al.,
  2022) exploit the largest component to skip work, for connectivity and for
  parallel Borůvka respectively.

What I did not find elsewhere, in a literature check that was careful but not
exhaustive: the per-edge sampling lemma above; the single-root label with the
"equal unless the labels tie" rule; a bit table of the largest component as the
heavy-edge test; and the per-bucket choice between filtering and sorting with
branch-free, prefetched lookups. The first two are small observations. The last
two are engineering.

Sources. I read the PBBS and ParlayLib code directly
([`serialMST.C`](https://github.com/cmuparlay/pbbsbench/blob/master/benchmarks/minSpanningForest/bench/serialMST.C),
[`filter_kruskal.h`](https://github.com/cmuparlay/parlaylib/blob/master/examples/filter_kruskal.h)).
The statements about the papers come from a literature search run on
24 November 2026:
[I-Max-Filter](https://ae.iti.kit.edu/documents/people/sanders/papers/filter.pdf),
[Filter-Kruskal](https://ae.iti.kit.edu/documents/teaching/algorithm-engineering/ss22/fkruskal.pdf),
[GBBS](https://arxiv.org/pdf/1805.05208v4),
[ECL-MST](https://userweb.cs.txstate.edu/~mb92/papers/sc23b.pdf),
[MASTIFF](https://blogs.qub.ac.uk/DIPSA/wp-content/uploads/sites/14/2023/02/MASTIFF-Authors-Copy.pdf),
[Sanders and Schimek](https://www.arxiv.org/pdf/2302.12199),
[Afforest](https://mosix.cs.huji.ac.il/pub/Parallel_Graph_Connectivity.pdf).

## Limits

- **Integer weights.** The core is a radix sort. Floats would need their bit
  patterns mapped to ordered integers; 64-bit keys would double the sort passes.
- **Single-threaded.** The two streaming passes are trivially parallel; the
  Kruskal core is not, and nothing here has been parallelized.
- **Not always fastest.** With adversarial weights (an edge as heavy as its
  later endpoint) it is 8 to 10% slower than radix Kruskal, at 16 and at 256
  edges per vertex. On a star it is 14% slower. On k-nearest-neighbour graphs
  the full algorithm is 2 to 8% slower than its bucketed Kruskal core alone,
  and 28% slower on a clustered 64-neighbour graph, though still ahead of radix
  Kruskal there. The reserve band costs about 8% on the densest power-law
  graph, where it cannot finish.
- **No worst-case guarantee beyond Kruskal's.** When the light prefix does not
  help, the algorithm is a bucketed Kruskal that has spent one extra pass
  finding that out.
- **One machine.** Every threshold was tuned on an Apple M3 Max, whose large
  caches and wide out-of-order window the lookup loops lean on.

## Reproducing

```bash
make -j8 fkkt-test                      # certified fixtures + randomized stress
make -j8 fkkt-bench fkkt-bench-external # the second target downloads PBBS and ParlayLib
python3 benchmark/run_fkkt_campaign.py --out benchmark/results/my-run
python3 benchmark/analyze_fkkt_campaign.py benchmark/results/my-run
./bin/fkkt_bench --family gnm --n 1000000 --ratio 8 --stats   # one graph, with phase timings
```
