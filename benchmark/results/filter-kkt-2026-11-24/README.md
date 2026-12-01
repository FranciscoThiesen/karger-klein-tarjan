# Filter-KKT: benchmark campaign, 24 November 2026

Filter-KKT ([`filter_kkt/filter_kkt.hpp`](../../../filter_kkt/filter_kkt.hpp),
design notes in [`docs/filter-kkt.md`](../../../docs/filter-kkt.md)) is a minimum
spanning forest algorithm in the outline of Karger–Klein–Tarjan. This directory
holds one complete timing campaign for it: 58 benchmark cases, 16
implementations across six suites, every repetition recorded, every result
validated.

## Results in brief

All times are single-threaded medians on one Apple M3 Max.

- **Against the fastest other tuned implementation**, Filter-KKT led on 21 of 22
  graphs with a million vertices, by 1.16× to 3.70×. It trailed on one, by 10%.
  The fastest other implementation was a radix-sort Kruskal on 20 of the 22.
- **On larger graphs** (4 to 17 million vertices, up to 134 million edges) it
  led radix Kruskal by 1.98× to 2.85×.
- **Against third-party code** it was 5.3× to 12.8× faster than the PBBS serial
  minimum-spanning-forest program and 8× to 17× faster than ParlayLib's
  filter-Kruskal run on one thread.
- **Against this repository's original solvers** on its own fixtures it was 4.5×
  to 122× faster than the original KKT, and at least 4.5× faster than the best
  original solver on each of 13 fixtures. On a star, measured separately, the
  margin over the original KKT is 1.6×.
- **Uniform sampling, the step that defines KKT, did not pay.** Forced on, it
  made every ablation graph 1.07× to 2.8× slower than the default.

A large share of the gap to textbook implementations comes from sorting integer
weights by radix rather than by comparison. The comparison that isolates the
algorithm is the one against radix Kruskal, which shares Filter-KKT's sort and
union-find.

![Speedup over the fastest other implementation](figures/speedup_over_best_baseline.png)

## Method

**Machine and build.** Apple M3 Max, 128 GB, macOS 26.6.2. Apple clang 15.0.0,
`-std=c++17 -O3 -march=native`, the repository's Makefile flags. The measured
code is the working tree on top of revision `4fe3b5aa`; `SHA256SUMS` pins the
sources and binaries. Third-party code is PBBS at `39325780` with its pinned
ParlayLib `f8e38c71`, built with `-DPARLAY_SEQUENTIAL`.

**Harness.** [`benchmark/fkkt_bench.cpp`](../../fkkt_bench.cpp) generates one
graph, then runs every listed implementation on it, rotating their order each
repetition. Suites use 5, 7 or 15 repetitions (`metadata.json`). The process
requests the user-interactive QoS class so that it stays on performance cores.

**What is timed.** For Filter-KKT and the tuned baselines: the call on a const
array of `{from, to, cost, id}` edges, returning edge ids, including all
allocation. For the repository's original solvers: what
`benchmark/diverse_benchmark.cpp` times, the public call on the tuple edge list
(for KKT including construction of its `problem`). For third-party code: the
library call on its own input type, converted beforehand. `prim` includes
building adjacency arrays from the edge list.

**Validation.** Every timed result is checked outside the timed region: its
ids must name input edges that form a forest with the edge count and total
weight of the reference forest. No run failed. Separately, `make fkkt-test`
compares exact edge sets with certified references on this repository's
fixtures.

**Implementations.**

| Name in the data | What it is |
|---|---|
| `fkkt` | Filter-KKT, default parameters |
| `fkkt_core` | Filter-KKT's bucketed Kruskal alone, filter path disabled |
| `fkkt_noreserve`, `fkkt_sampling` | Filter-KKT without the reserve band; with uniform sampling forced after every light phase |
| `kruskal_radix` | Kruskal with an LSD radix sort and the same union-find |
| `filter_kruskal`, `filter_kruskal_radix` | Filter-Kruskal (Osipov, Sanders, Singler) as published, and with a radix sort in the base case |
| `kruskal_std` | Kruskal with `std::sort` |
| `prim` | Jarník–Prim with an indexed 4-ary heap |
| `boruvka` | Borůvka with contraction and compaction every round |
| `pbbs_serial`, `parlay_filter` | PBBS `serialMST.C`, unmodified; ParlayLib `examples/filter_kruskal.h` on one thread |
| `repo_kkt`, `repo_kruskal`, `repo_prim`, `repo_boruvka` | This repository's solvers, unmodified |

All baselines except the third-party and original ones are in
[`benchmark/strong_baselines.hpp`](../../strong_baselines.hpp) and were written
for this study. They share Filter-KKT's record layout, union-find and radix
sort, so they also inherit its low-level tuning.

## Results

Complete tables: [`summary.md`](summary.md). Per-repetition data: the CSV files.

### One million vertices

Median milliseconds; in parentheses, the time relative to Filter-KKT.

| graph | m | Filter-KKT | radix Kruskal | Filter-Kruskal | std::sort Kruskal | Prim | Borůvka |
|---|---:|---:|---:|---:|---:|---:|---:|
| random | 2M | **20.4** | 29.1 (1.43×) | 100 (4.9×) | 119 (5.8×) | 205 (10×) | 73.1 (3.6×) |
| random | 8M | **38.1** | 69.4 (1.82×) | 158 (4.2×) | 468 (12×) | 401 (11×) | 208 (5.5×) |
| random | 32M | **63.7** | 184 (2.90×) | 333 (5.2×) | 1917 (30×) | 918 (14×) | 748 (12×) |
| random | 64M | **94.7** | 350 (3.70×) | 545 (5.8×) | 3970 (42×) | 1528 (16×) | 1374 (15×) |
| power-law (R-MAT) | 8.4M | **41.4** | 63.1 (1.53×) | 113 (2.7×) | 476 (12×) | 205 (5.0×) | 144 (3.5×) |
| power-law (R-MAT) | 34M | **113** | 250 (2.20×) | 317 (2.8×) | 2041 (18×) | 631 (5.6×) | 420 (3.7×) |
| grid, 4 neighbours | 2M | **20.5** | 31.5 (1.54×) | 103 (5.1×) | 119 (5.8×) | 195 (9.5×) | 73.0 (3.6×) |
| 10 nearest neighbours | 5.7M | **40.5** | 67.2 (1.66×) | 153 (3.8×) | 344 (8.5×) | 315 (7.8×) | 143 (3.5×) |
| 16 nearest neighbours, clustered | 9M | **64.2** | 91.6 (1.42×) | 244 (3.8×) | 537 (8.4×) | 415 (6.5×) | 206 (3.2×) |
| random, weights 1..255 | 16M | **49.6** | 57.8 (1.16×) | 171 (3.4×) | 345 (7.0×) | 571 (12×) | 367 (7.4×) |
| random, adversarial weights | 16M | **124** | 113 (0.91×) | 1456 (12×) | 943 (7.6×) | 570 (4.6×) | 268 (2.2×) |
| random, input sorted by weight | 16M | **28.0** | 107 (3.82×) | 74.9 (2.7×) | 43.7 (1.56×) | 554 (20×) | 348 (12×) |

Time per edge falls as graphs get denser, because the heavy edges are only
streamed past a filter:

![Time per edge by density](figures/time_per_edge_by_density.png)

### Larger and smaller graphs

| graph | n | m | Filter-KKT | radix Kruskal | Filter-Kruskal, radix base | Borůvka |
|---|---:|---:|---:|---:|---:|---:|
| random | 16M | 32M | **432** | 860 (1.99×) | 1942 (4.5×) | 2196 (5.1×) |
| random | 16M | 128M | **862** | 2165 (2.51×) | 3309 (3.8×) | 7195 (8.3×) |
| random | 4M | 128M | **271** | 771 (2.85×) | 1279 (4.7×) | 4433 (16×) |
| power-law (R-MAT) | 16.8M | 134M | **862** | 1988 (2.31×) | 2252 (2.6×) | 4285 (5.0×) |
| grid, 4 neighbours | 16M | 32M | **463** | 917 (1.98×) | 2014 (4.4×) | 2132 (4.6×) |
| random | 250K | 8M | **15.0** | 44.4 (2.96×) | 63.5 (4.3×) | 139 (9.3×) |
| random | 100K | 800K | **3.38** | 6.09 (1.81×) | 9.72 (2.9×) | 15.4 (4.6×) |
| random | 100K | 200K | **1.91** | 2.63 (1.38×) | 5.29 (2.8×) | 5.96 (3.1×) |
| random | 10K | 80K | **0.37** | 0.53 (1.43×) | 0.86 (2.3×) | 1.17 (3.2×) |

### Third-party code

Both libraries store weights as 32-bit floats, so these graphs use integer
weights below 2^24 and every implementation solves the same instance.

| graph (n = 1M) | m | Filter-KKT | radix Kruskal | PBBS serial MST | ParlayLib filter-Kruskal |
|---|---:|---:|---:|---:|---:|
| random | 2M | **19.2** | 26.1 (1.36×) | 127 (6.6×) | 323 (17×) |
| random | 8M | **37.6** | 58.8 (1.56×) | 261 (6.9×) | 432 (11×) |
| random | 32M | **61.2** | 142 (2.31×) | 784 (13×) | 797 (13×) |
| power-law (R-MAT) | 17M | **64.3** | 95.0 (1.48×) | 338 (5.3×) | 514 (8.0×) |
| grid, 4 neighbours | 2M | **19.1** | 28.5 (1.49×) | 128 (6.7×) | 293 (15×) |
| 16 nearest neighbours | 8.9M | **38.9** | 60.7 (1.56×) | 277 (7.1×) | 417 (11×) |

These are general-purpose codes: they sort by comparison, carry wider records,
and ParlayLib's is a parallel algorithm run on one thread. The numbers show
where a specialized sequential code stands, not a flaw in those libraries.

### This repository's original solvers

![Speedup over the original KKT](figures/speedup_over_original_kkt.png)

| fixture | n | m | Filter-KKT | original KKT | original Kruskal | original Prim | original Borůvka |
|---|---:|---:|---:|---:|---:|---:|---:|
| random_4 | 262K | 1M | **9.64** | 96.8 (10×) | 63.2 (6.6×) | 270 (28×) | 126 (13×) |
| random_32 | 262K | 8.4M | **17.1** | 1514 (88×) | 536 (31×) | 773 (45×) | 333 (19×) |
| random_128 | 66K | 8.4M | **9.47** | 1158 (122×) | 532 (56×) | 308 (33×) | 173 (18×) |
| hub | 262K | 1M | **10.7** | 48.1 (4.5×) | 63.0 (5.9×) | 274 (26×) | 85.7 (8.0×) |
| grid | 262K | 523K | **6.07** | 41.1 (6.8×) | 32.1 (5.3×) | 108 (18×) | 121 (20×) |
| complete | 4096 | 8.4M | **15.8** | 624 (40×) | 538 (34×) | 95.9 (6.1×) | 74.3 (4.7×) |
| hierarchical_path | 262K | 262K | **2.57** | 49.2 (19×) | 13.7 (5.4×) | 27.5 (11×) | not run |
| star (separate run) | 262K | 262K | **2.90** | 4.67 (1.6×) | 13.1 (4.5×) | 54.5 (19×) | 21.9 (7.6×) |

Seven more fixtures are in `summary.md`. The original Borůvka was not run on
`random_tree` and `hierarchical_path` at this size: its recursion overflows the
stack there, as earlier reports in this repository record. The star row comes
from `star.log`, run after the campaign with nine repetitions.

### What each part contributes

| graph | n | m | default | Kruskal core only | no reserve band | uniform sampling forced | radix Kruskal |
|---|---:|---:|---:|---:|---:|---:|---:|
| random | 1M | 8M | **37.8** | 41.8 | 37.7 | 55.7 | 68.5 |
| random | 1M | 32M | **63.3** | 85.6 | 85.8 | 101 | 182 |
| random | 250K | 32M | **34.6** | 67.5 | 62.6 | 86.9 | 161 |
| power-law (R-MAT) | 1M | 34M | **109** | 154 | 101 | 196 | 250 |
| 16 nearest neighbours, clustered | 1M | 9M | **63.8** | 59.5 | 63.8 | 179 | 91.3 |
| 64 nearest neighbours, clustered | 500K | 18M | **92.7** | 72.5 | 88.5 | 254 | 120 |
| random, adversarial weights | 1M | 16M | **122** | 109 | 122 | 207 | 113 |
| random, adversarial weights | 250K | 64M | **430** | 387 | 413 | 460 | 396 |

- **The bucketed Kruskal core is most of the result on sparse graphs.** Up to
  about eight edges per vertex it is within 11% of the full algorithm, and it
  beats radix Kruskal by 1.4× to 1.7× without any filtering (first table in
  `summary.md`).
- **The filter path adds 1.35× to 1.95×** on the three dense random and
  power-law graphs here.
- **The reserve band is worth 1.36× to 1.81×** where the graph is connected by
  its lightest `(ln n / 2 + 2) n` edges, and costs up to 8% where it is not.
- **Uniform sampling is slower in every row.** On the adversarial graphs, where
  the light prefix contracts almost nothing and which were chosen to favour
  sampling, it comes closest (1.07×) without winning.

## Where Filter-KKT does not lead

- **Adversarial weights**, each edge as heavy as its later endpoint: 8 to 10%
  slower than radix Kruskal, at 16 edges per vertex and at 256. The light
  prefix contracts almost nothing, so the first pass is wasted before the
  fallback runs.
- **A star**: 14% slower than radix Kruskal (`star.log`).
- **k-nearest-neighbour graphs**: ahead of every baseline, but the full
  algorithm is 2 to 8% slower than its Kruskal core alone, and 28% slower on
  the clustered 64-neighbour graph. Light edges concentrate in dense clusters
  and do not form one large component.
- **Input already sorted by weight** was a loss during development: in a
  campaign run that was discarded, `std::sort` Kruskal took 43.5 ms against
  Filter-KKT's 58.8 ms, because sorting sorted data is nearly free. Filter-KKT
  now checks for that order and scans the input directly; the tables here were
  measured after that change.

## Caveats

- One machine. The lookup loops rely on a wide out-of-order window and large
  caches; other processors may rank the implementations differently.
- Timings drifted by about 10% between sessions during development.
  Implementations are compared only within a run, where their order rotates.
- On this machine an LSD radix sort is roughly 2.5× slower on keys that are an
  exact permutation of `1..m` than on random keys of equal width. This
  repository's fixtures use such weights, which makes radix Kruskal look weaker
  on them (4× to 7× behind on the dense fixtures) than on random weights.
- Weights are 32-bit integers throughout. Nothing here measures floating-point
  or 64-bit weights, or more than one thread.
- The tuned baselines were written by the author of Filter-KKT. They were given
  the same union-find and sort, and the radix digit rule was chosen to favour
  radix Kruskal, but an independent implementation could be faster.

## Files

| File | Contents |
|---|---|
| `families.csv`, `scale.csv`, `small.csv`, `external.csv`, `repo.csv`, `ablation.csv` | one row per timed repetition |
| `*.log` | the harness's own summary for each graph, with Filter-KKT's phase timings |
| `summary.md`, `summary.csv` | medians per graph and implementation |
| `figures/` | the three charts, PNG and SVG |
| `metadata.json` | machine, compiler, revision, every command line |
| `SHA256SUMS` | hashes of the measured sources and binaries |
| `star.csv`, `star.log` | the separate star measurement |

To reproduce:

```bash
make -j8 fkkt-bench fkkt-bench-external
python3 benchmark/run_fkkt_campaign.py --out benchmark/results/my-run
python3 benchmark/analyze_fkkt_campaign.py benchmark/results/my-run
```
