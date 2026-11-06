# What makes a linear amount of work look superlinear?

November 1, 2026 follow-up to *Maybe KKT is not galactic after all*. **November 5 update:** the [checked Lean model](LEAN_CHECKED.md) and [new complexity findings](COMPLEXITY_FINDINGS.md) supersede the old proof-preparation status below. Variable operation latency alone does not disprove an asymptotic linear bound. These are new diagnostic experiments on an Apple M3 Max; the article's historical solver comparison and Google Benchmark figure remain unchanged.

The practical assumption that fails is **constant execution cost per logical operation across these sizes**. Earlier reordered whole-solver measurements found nearly flat instructions per input item, while cycles per instruction rose 43–57% from 16K to 1M vertices. The new interventions narrow the problem to concrete contraction access paths. They do not explain every cycle in the whole solver or identify a unique cache-miss mechanism.

## Keep the graph; change the addresses

The first contraction reads `component[edge.from]` and `component[edge.to]`, tests whether they differ, and updates the two component degrees. I extracted actual first-contraction traces and checked their entire ordered quotient independently by union-find, including costs and IDs.

Four variants share the same allocations and edge record order: the original degree scan; an eight-edge gather-first tile; a map-reading checksum with no crossing/degree work; and a predecoded degree scan with no map reads. Every arm runs with dense map entries or entries spaced sixteen integers apart. At 1M vertices the same 4 MiB of map values spans either 4 MiB or nearly 64 MiB.

The ordinary scan is 2.05–2.74× slower with padding in the forward campaign, and 2.06–2.71× in reverse. Remove its timed map reads, and the largest CPU ratios are 0.994–1.005 and 0.998–1.013. The map allocation and placement-dependent preparation remain. That negative control connects the large penalty to accessing the representation, rather than merely allocating its backing memory.

![Placement intervention, forward](dependency-placement-ratios-forward.png)

[Reverse-order plot](dependency-placement-ratios-reverse.png). The smaller negative-control differences are retained; all curves include both seeds and observed round ranges, not confidence intervals.

The eight-edge tile loses at the largest size on both clocks and cycles. The compiler adds a 96-byte frame, temporary spills and roughly 19–20% more instructions per edge. It was not adopted. Predecoding is diagnostic too: its construction is outside timing, so its apparent speedup is not free in a real solver.

## A transition, not an indefinitely growing logarithm

A second experiment compares the map-reading checksum against a sequential checksum of the same component IDs, predecoded into the same 16-byte edge records. It measures every doubling from 16K through 1M vertices.

| Dense CPU time per edge: endpoint ratio | Forward | Reverse |
| --- | ---: | ---: |
| Mapped checksum, 16K → 1M | 3.79–3.86× | 3.71–3.96× |
| Sequential checksum, 16K → 1M | 1.24–1.38× | 1.17–1.37× |
| Mapped checksum, 256K → 1M | 1.015–1.036× | 1.003–1.037× |

Ranges cover six separate family/seed curves. There is no seed or campaign pooling. Counted cycles reproduce the distinction; mapped instructions per edge fall slightly. The sequential checksum vectorizes and has a different instruction mix, so subtracting its time would not measure pure map latency.

![Seven-size controls, forward](stream-dense-cpu-forward.png)

[Reverse-order plot](stream-dense-cpu-reverse.png). The map's per-edge cost rises sharply, then changes little over the final fourfold increase in input size. The stream grows much less. This is a plateau in a diagnostic loop, not in the complete solver and not a prediction beyond the measured range.

The first four dense maps occupy 64, 128, 256 and 512 KiB. Their transition is consistent with pressure around the reported 128 KiB P-core L1 data cache. It does not establish residency or a miss rate: edge traffic, cache indexing, address translation, prefetching and contention still matter. Padding changes several of these together. A stock Instruments CPU Counters attempt exited with SIGKILL before producing a trace; its cause is unknown. No cache/TLB event count was obtained.

## Where filtering pays

The article's strongest family result remains weight-sensitive. At 2,097,152 vertices and 33,554,432 edges in an engineered weighted core-and-leaf graph, the historical eighth-sampling KKT build uses a median 0.7088 of shared-kernel retained-edge Borůvka's wall time. It also beats the deduplicating Borůvka, original Borůvka and `std::set` Prim implementations. Kruskal wins all twelve headline pairs. Shuffle only the core weights and the KKT/retained-Borůvka ratio becomes 1.1219: KKT loses.

KKT's cumulative contraction input is about 2.404 times the original edge count there, versus 17.907 for retained-edge Borůvka. Filtering removes edges that repeated contraction would keep scanning. These are logical work counts and synthetic fixtures, not a general superiority claim or a hardware attribution. The comparison belongs to the October 15 capture at revision `a19c9df2`, not the newly isolated loops.

## What Lean could establish

At the November 1 cutoff, the prepared recurrence source was **not elaborated or kernel-checked**: Lean/Lake was unavailable and a GitHub access attempt failed DNS resolution. The current [source download](KKTRecurrence.lean) is the subsequently repaired and checked version; [the November 5 record](LEAN_CHECKED.md) describes the completed checks and remaining premises.

If two contractions leave at most n/4 vertices, ideal sampling at probability p yields expected sampled edges at most pm and retained light edges at most n/(4p), and nonrecursive work is at most c(m+n), an affine induction budget closes with:

`a = c/(1-p)`, `b = 2c + c/(2p(1-p))`, giving `E[T] ≤ a m + b n` once the recursive proof and base cases are established.

For p=1/2 this is `2c m + 4c n`; for the selected p=1/8 it is `(8c/7)m + (46c/7)n`. These are proof coefficients, not predicted runtime constants. The supplied statements assume the difficult facts: sampling lemma, correct sample forest, linear verifier/local work and child-size bounds. Termination, ideal fresh randomness, empty-call accounting and correspondence to C++ also need proofs. A fixed PRNG seed is not an ideal independent coin stream. A complete unit-cost theorem would still not promise constant nanoseconds per operation. [Original KKT paper](https://people.csail.mit.edu/karger/Papers/mst.pdf), [Lean proof validation](https://lean-lang.org/doc/reference/latest/ValidatingProofs/).

## Evidence boundary

The selected source is the opt-in assertions-on prefix/composed/packed implementation derived from `031062b9`, not the public default. Three families (hierarchy, weight-shuffled twin, random), two graph seeds, four measured rounds per arm and retained warmups are used throughout. The four-arm experiment retains 720 calls per campaign; the seven-size follow-up retains 840. The second campaign of each experiment reverses child order; the two remain separate. Every call passed its output checks; native and ASan/UBSan self-tests passed. Independent readers reconstructed all exported CSV cells from the raw records.

Continuous-clock and process-lifecycle checks passed. They do not certify an idle host, fixed frequency or affinity. No production change or new full-solver complexity fit follows from these controls.

The research checkout contains complete source, raw output, failure receipts, analysis, assembly reviews and figures under `benchmark/contraction_dependency_replay/`, `benchmark/contraction_stream_replay/`, their `benchmark/results/contraction-*-2026-11-01/` directories, and `docs/causal-scaling/DEPENDENCY_RESULTS.md`. This publication kit contains the explanatory note, plots and current checked conditional Lean source; it is not the complete native reproduction package. Neither this kit nor the research branch is represented here as publicly published.
