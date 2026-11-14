# A near-flat regime, and what it proves

13 November 2026. **Yes: the selected vector implementation has a nontrivial
family whose measured instruction and execution costs per item remain nearly
constant.** A forest of contiguous 256-vertex dense hierarchy tiles passes the
predeclared flatness screen over 16K–1M vertices. KKT receives the entire forest
in one ordinary call; it performs sampling, recursion and heavy-edge filtering.

This is evidence for approximately linear execution in that regime. It is not a
proof of the general C++ implementation's expected-linear unit-cost bound.

## What we selected before measurement

The [protocol](../../benchmark/unit_cost_regimes/PROTOCOL.md) fixes four layouts:

- A connected square grid, with row-major vertex labels and edge records and
  randomly permuted distinct weight ranks.
- The same grid with a random vertex permutation. Only endpoints change;
  weights, original edge IDs and edge order stay fixed.
- Disjoint copies of a seeded 256-vertex, 2,048-edge `leaf_hierarchy4` tile,
  stored in contiguous vertex/edge blocks. We offset costs and IDs to make both
  globally unique. At 16K vertices there are 64 components; at 1M there are 4,096.
- The same tiled forest with a global random vertex permutation, again changing
  endpoints only.

The grid is a common connected family. The fixed-size tiles are a diagnostic
replication control. Neither replaces the earlier dense connected benchmarks.
No code splits the tiled graph into separate solver calls.

All four use sizes 16,384, 65,536, 262,144 and 1,048,576; graph seeds 19000013
and 19000043; and solver seed 42. Two complete opposite-order native campaigns
contain **64 cases, 896 recorded solves (128 warmups) and 128 no-op observations**.
A separate 32-input work run collects all 65 logical fields. All correctness,
counter/clock and source-identity checks pass; no captures fail or are retried,
and no observations are excluded.

The production revision, eight selected macros, vector return contract and
measurement boundaries are unchanged from the [November 9 refresh](../hardware-refresh/RESULTS.md):
revision `5e0f009166cddae3f6bbecfc43c71ac0c6850725`, native Apple Clang arm64, assertions
enabled, on this M3 Max. New native, work and LLVM ASan/UBSan builds each pass
59 fixtures, 354 correctness solves and eight endpoint-permutation checks. The
native V6 capability check also passes. Generation and independent Kruskal oracles
are outside timing; internal work is included and returned-vector destruction is
excluded equally. No production solver code changed.

## The full-range test

Let N=m+n. For each seed and campaign separately, compute coherent six-call means
from the same observations, then take **maximum/minimum over all four sizes**.
For a family to pass, every such curve must stay within 1.05 for instructions/N,
1.10 for cycles/instruction, and 1.15 for CPU time/N. Separate activity gates
require substantial sampling, verification and heavy removal. These are declared
diagnostic tolerances, not statistical confidence intervals or asymptotic tests.

| Family / layout | Instructions/N max/min | CPI max/min | CPU/N max/min | Pass? |
| --- | ---: | ---: | ---: | --- |
| Grid / local | 1.043–1.051 | 1.146–1.163 | 1.040–1.113 | No |
| Grid / permuted | 1.030–1.049 | 1.383–1.402 | 1.350–1.366 | No |
| Tiles / local | **1.008–1.012** | **1.041–1.072** | **1.032–1.062** | **Yes** |
| Tiles / permuted | 1.002–1.007 | 1.102–1.109 | 1.097–1.115 | No |

Each range spans both seeds and campaign orders; none pools observations into a
new curve. The permuted tiles narrowly miss the CPI threshold. The threshold is
a reporting rule, not evidence of a sharp physical boundary at ten percent.

![Every family, seed and campaign, including failed flatness controls](figures/unit-cost-regimes.png)

All lines use their own 16K coherent baseline. Bands retain all six calls, not
confidence intervals. For CPI the per-call cycles and instructions stay paired;
we never divide unrelated extrema. Columns use different vertical scales.

For local tiles, the actual 16K→1M endpoint changes are:

- Instructions/N: **−1.15% to −0.58%**.
- Cycles/instruction: **+4.14% to +7.19%**.
- CPU time/N: **+3.00% to +6.17%**.

Thus CPI is approximately stable within the chosen tolerance, not literally
unchanged. Across a 64-fold increase in vertices and edges, the large bend seen
in the previous connected dense families is absent from this control.

## The filtering is real

The tiled calls reach recursion depth four at every size and make nine or eleven
KKT calls. Aggregated over recursion, their sampling/filter-input edge visits are
**1.038–1.045m**, and heavy-edge removals total **0.885–0.888m**. These quantities
count repeated appearances across calls; they are not a statement that this
fraction of unique original edges is removed in a particular round.

The grids reach depth four to six, make 13–27 KKT calls, and remove an aggregate
**0.159–0.180m** heavy-edge occurrences. Every input passes the activity gates.
These controls exercise more of KKT than a star, which finishes in one contraction.

All **1,040 work comparisons (16 layout pairs × 65 fields)** match exactly. The
canonical weighted-graph and sorted-MST-ID fingerprints also match
between twins in both native campaigns and the work run. This is measured work
equivalence, not an assumption inferred from graph isomorphism. Machine instruction
counts need not match exactly: the logical counters do not describe every branch,
allocation or instruction.

Local grid labels reduce the CPI growth from **38.3–40.2%** to **14.6–16.3%**.
That is a useful representation effect, but it fails the declared flat-CPI test.
One local-grid CPU curve is almost flat because a roughly ten-percent increase
in the counted cycles/CPU-time ratio offsets much of the CPI rise. That ratio is
not a direct physical-frequency measurement. A flat timing curve by itself would
have hidden this distinction.

## The inference we can make

The [original paper's computational model](https://www.cs.cmu.edu/~guyb/paralg/papers/KargerKleinTarjan95.pdf)
charges constant cost for primitive RAM operations; it does not require an actual
processor's CPI to be constant. For the theoretical question, counted work per
item is more direct evidence than finding a favorable hardware regime. The
previous dense-family instruction counts were already nearly proportional to N,
even where time per item rose by about 50–60%.

The new control addresses the translation from work to time: when the instruction
volume and its execution cost are approximately stable per item, nearly linear
timing appears while the actual sampling/filtering implementation remains active.
The counters are empirical proxies, not a formal RAM-cost semantics.

The tiled family's restriction matters. Contractions cannot connect separate
tiles, and two rounds quarter active component sizes. With tile size B fixed,
the maximum number of nonempty recursive levels is bounded in terms of B,
independent of the number of tiles. Verifier components also stay bounded.
Once the global scans, allocations and library operations are charged appropriately,
this permits a family-specific O_B(N) work argument. It is not a new checked C++
or Lean refinement proof.

Even an algorithm with quadratic work *inside each fixed-size component* can
scale linearly as components are added. Consequently the tiled result cannot
prove the bound for one growing connected graph, the general verifier
amortization, or the sampling law. The [existing Lean theorem](../complexity-proof/LEAN_RESULTS.md)
still requires its expected child-size and fully charged local-work premises.
The fixed sampler seed here does not estimate an expectation over all samples.

It is therefore accurate to write: **“The implementation exhibits approximately
linear scaling on a locality-preserving, recursively filtered family, consistent
with its unit-cost work accounting.”** It would be inaccurate to write:
“These selected instances prove the implementation is linear in general.”

## Measurement limits and replay

Raw V6 task counters include counted kernel work and a slightly wider envelope
than the inner clocks. P-subsets equal all reported measured I/C/counter CPU;
this is not core pinning or exclusive-cache certification. Coherent case kernel-time
shares span 0.031–0.349%. Recorded load averages span 2.97–3.63; the host is not certified
idle, fixed-frequency or thermally controlled.

Observed/plain CPU ratios span 0.9930–1.0334 in forward order and 0.9901–1.0181
in reverse across all families; the largest excursion is a grid case. Local tiles
stay within 0.9930–1.0061 forward and 0.9930–1.0021 reverse. These controls do not
isolate every carryover or hardware-state effect. No-op values remain unsubtracted. No cache/TLB events were
collected; no exact miss-level attribution follows from these measurements.

The independent [checker](../../benchmark/unit_cost_regimes/check.py) imports no
primary-analysis code. Its [receipt](CHECKS.json) reconstructs raw schedules,
hashes, counter deltas, 21,075 JSON numeric values, 5,459 exact rationals, 6,528 CSV
numeric values, activity and flatness decisions, and all paired work facts.
Seven deliberate corruptions are rejected at their intended gates.

```sh
python3 benchmark/unit_cost_regimes/check.py --output /tmp/kkt-unit-cost-checks.json
```

This replays retained text with Python's standard library, without a native
binary. The [analysis](../../benchmark/results/unit-cost-regimes-2026-11-13/analysis01/analysis.json)
and CSVs retain every case. Matplotlib 3.10.7 renders the figures via
`docs/unit-cost-regimes/plot_results.py`. The entire predeclared matrix is complete;
no extra family or selected size window was added after seeing the results.
