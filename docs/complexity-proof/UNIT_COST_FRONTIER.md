# How much does one map lookup cost?

On an Apple M3 Max, one contraction loop took approximately **1.01–1.08 ns per edge** with one placement of its component map and **0.358–0.378 ns per edge** with another. Both made the same sequence of four million map lookups. Every lookup visited the same virtual **page** and returned the same **value** in both runs. Inside each page, we had moved whole 128-byte lines to different offsets. The ranges span four separate medians.

![Hot lines in each map page, before and after rotation, and CPU ratios for the mapped and predecoded loops](figures/page-offset-frontier.svg)

The grids show exact line positions for graph seed 19000013. Each row is a 16 KiB map page. A colored cell contains at least one frequently read vertex. Each dot below is a median of eight matched timings for one graph seed and campaign order. The two lower rows use the same input. In the second row, the two component values have already been written into the edge record before timing.

## Where the whole solver first bends on the measured grid

Karger, Klein and Tarjan count work on a sequential unit-cost random-access machine with comparisons on edge weights. The accounting assigns a constant charge to a word access. Translating that into one constant number of nanoseconds per input item, over a range of working sets, introduces an additional empirical assumption. A bounded change of cost can bend a timing curve and still permit a linear upper bound. [Original paper, abstract and §1](https://www.cs.cmu.edu/~guyb/paralg/papers/KargerKleinTarjan95.pdf)

For the selected vector solver, replay six raw observed calls per size from the November 9 study. Sum instructions, cycles and process CPU nanoseconds over exactly those six, then divide. For each curve with N=m+n, the factors satisfy the exact identity CPU time/item = (instructions/item) × (cycles/instruction) ÷ (counted cycles/CPU ns). The last factor includes measurement-envelope effects and core scheduling. It cannot be read as an instantaneous clock speed. The table reports growth relative to each curve's own 16,384-vertex baseline. Ranges span all 12 curves from three connected families, two graph seeds and two campaign orders. All have m=32n. [Raw capture and original checks](../hardware-refresh/RESULTS.md)

| Vertices | Instructions/item | Cycles/instruction | CPU time/item | Counted cycles/CPU ns | Plain CPU time/item |
|---:|---:|---:|---:|---:|---:|
| 16,384 | 1 | 1 | 1 | 1 | 1 |
| 65,536 | 1.001–1.012 | 1.153–1.320 | 1.163–1.337 | 0.984–1.003 | 1.159–1.320 |
| 262,144 | 1.005–1.020 | 1.403–1.456 | 1.409–1.463 | 0.984–1.008 | 1.402–1.484 |
| 1,048,576 | 1.008–1.022 | 1.499–1.590 | 1.522–1.602 | 0.990–1.003 | 1.519–1.605 |

At the **first larger size measured, 65,536 vertices**, the increase already shows up in the cost of executing an instruction. For a reproducible retrospective definition of “first,” require CPI, observed CPU/item and plain CPU/item to exceed baseline by 10% on every curve at that and all subsequent measured sizes, with instructions/item within 5%. A 5% or 15% screen also first fires at 65,536. A 20% or 40% screen first fires at 262,144. The four tested sizes bracket changes coarsely. The physical transition might be gradual, might begin below our baseline, and need not occur at the same size across families. The [replay](../../benchmark/page_locality/analyze.py) handles each seed and order separately.

A separate representation experiment held the component size of a tiled forest fixed as the total input grew by 64×. The same vector API performed real recursive sampling and filtering. With contiguous 256-vertex tiles, instructions/item fell by 0.6–1.2% and CPU time/item increased by 3.0–6.2% over the endpoints. This supplies a regime in which time/item stays relatively flat. These hardware studies used different inputs and timing boundaries from the eight-solver crossover. [Tile and grid controls](../unit-cost-regimes/RESULTS.md)

## Change the address and preserve the computation

The first contraction of a hierarchy-weighted graph supplies a simple lookup. Take an edge (u,v) from a contiguous stream. Read component[u] and component[v] and accumulate the two values in registers. This isolates an access pattern occurring in the solver. The diagnostic uses the archived first-contraction trace and a dedicated two-read kernel. Production timings also include minima, other passes, allocation, sampling and verification.

At n=65,536, the 32-bit map occupies 256 KiB on 16 virtual pages. A quarter of its entries receive 253/256 of the endpoint lookups. An earlier intervention packed those entries across the whole allocation and reduced mapped CPU time by roughly two thirds. It also changed their occupied page count from 16 to four. The new experiment tests what happens inside the existing pages. [Original packing study](HOTSET_RESULTS.md) · [Experiment protocol](../../benchmark/page_locality/PROTOCOL.md)

1. **Pack within each page.** Put its hot entries first, followed by the other entries, preserving order within each group. The hot entries now occupy 520 or 521 lines, down from 2,048. Every map reference still visits its original page. The predicted speedup failed. Mapped CPU time was 1.022–1.053 times the original over the two graph seeds and two orders. Global packing in the same campaign still reached 0.365–0.402 times the original.
2. **Rotate each page.** Keep every complete hot or cold line intact. Rotate the lines of successive pages by 0, 32, 64 and 96 lines, repeating. This changes how the hot addresses line up *across* pages. The number of hot page offsets used rises from 34 to 128. Before rotation, up to 16 pages have a hot line at one offset. After rotation, the maximum is seven. Hot line counts and the virtual page sequence remain identical.
3. **Measure the same function.** Use the same edge and map allocations and compiled loop in both conditions. On each edge, check each encoded endpoint, original cost and ID, and the component value it yields. Repeat with a second loop that reads predecoded components from the edge stream. Both loops have identical inputs in logical space. The mapped loop sees different numeric endpoint indices, whereas the predecoded loop receives byte-identical edge records for both placements.

The follow-up tested all four layouts in a fresh capture. These entries are medians of within-round ratios of rotated time or counts to within-page packed time or counts. Each graph/order stratum has eight repetitions. The raw files retain all observations, including 32 warmups in this capture.

| Graph seed and order | Mapped CPU | Mapped cycles | Predecoded CPU |
|---|---:|---:|---:|
| 19000013 forward | 0.364 | 0.359 | 1.001 |
| 19000043 forward | 0.358 | 0.362 | 1.005 |
| 19000043 reverse | 0.352 | 0.353 | 1.003 |
| 19000013 reverse | 0.353 | 0.356 | 0.996 |

All 32 mapped trial ratios favor rotation. The four mapped median instruction ratios lie between 0.999996 and 1.000002. A model using only the number of hot pages or occupied lines predicts the same cost for these layouts. The execution-time difference shows that within-page address placement matters in this loop.

## What the experiment holds fixed

Both placements share each child's page-aligned map address. All map locations and the entire edge buffer remain allocated throughout. A separate structural replay checks 65,536 inverse permutation entries and all 4,194,304 endpoint occurrences per graph. It verifies every virtual page number, every position within a line, every returned component value, and a one-to-one renaming of all 2,048 map lines. It matches the fingerprints and occupancy counts from each timed child. The numbers of reencoded endpoint occurrences are 3,149,211 and 3,127,150 for the two seeds. Both paid for exactly two map reads per edge during observation. Layout construction and endpoint encoding happened beforehand.

That line bijection gives a further deduction. Consider a fully associative LRU cache holding only map lines. From empty caches, or initial states related by the same renaming, both sequences have exactly the same hits and misses **for any capacity**. After each access the two recency lists still agree under the bijection, by induction. The experiment changed where those line names map in a real machine. Cache-set conflicts are one possible explanation. Translating an address, indexing a bank, prefetch, the interleaved edge stream and preparation effects can all interact with placement. The measurements identify neither a miss level nor an exact L1 associativity.

The kernel symbols are linked from separate translation units without LTO. Disassembly of the measured follow-up binary shows the same eight indexed word loads in each four-edge unroll for all mapped layouts. Validation follows both timers. The no-map control tests the residual influence of preparing each layout. V6 counters include task execution inside the larger observation envelope. Each measured counter delta was in the performance-core subset, without core pinning. The host was shared, with one-minute load snapshots of 4.49–4.95 at the start of the follow-up children. Ranges above are descriptive replication ranges. [Disassembly and captured observations](../../benchmark/results/page-locality-2026-11-19/) · [Sanitized structural audit](../../benchmark/results/page-locality-2026-11-19/REPLAY-CHECK.json)

The full solver's changing CPI and this kernel's offset sensitivity answer different questions. The whole-solver counters establish when the arithmetic cost per item first rises on that size grid. The controlled replay exhibits one address-sensitive operation in an early contraction. It supplies no percentage attribution of the end-to-end slowdown, and paying for permutations in a complete solver could change the outcome.

## Reproduce

From the research checkout, use the standard-library Python replay for the raw ratios. The address audit compiles on macOS with the same arm64 SDK used for the timings. The plot script uses Matplotlib, and the result directory stores both captures, their source/build receipts, and the audit of their graph and footprint identities.

```sh
python3 benchmark/page_locality/analyze.py
python3 benchmark/page_locality/run.py /tmp/kkt-page-fresh-capture /tmp/kkt-page-fresh-build
```

The second command reproduces the four-layout follow-up. The first three-layout campaign retains its original main, run script and protocol alongside its measurements. Its source-receipt paths refer to those versions at their original locations.
