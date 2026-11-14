# Removing assumptions without hiding their costs

Updated 13 November 2026. A follow-up to “Maybe KKT is not galactic after all.”

The [evidence archive](output-refinement-data.zip) contains the complete report,
raw records, rejected attempts, controls, protocols, source bindings, independent
arithmetic checkers and desktop/mobile plot sources. Start with
`docs/output-refinement/RESULTS.md` after extraction. It includes a manifest of
every archived file. Native replay additionally requires the pinned research
revisions and toolchains; the archive is not a complete native build environment.

## Remove the unnecessary output hash table

KKT already accumulates selected edge IDs in a vector. The new
`kkt_edge_ids(const problem&, seed)` exposes that vector directly; the legacy
`kkt(problem&, seed)` wrapper still constructs its set. This removes output
hashing for consumers that need enumeration. It preserves original IDs and does
not mutate input. The documented distinct-weight contract still applies.

[Focused implementation and tests, commit 039a8d8e](https://github.com/FranciscoThiesen/karger-klein-tarjan/commit/039a8d8e098b71df7aa3c0b48d874dbb19055b72).

On stars with deliberately colliding IDs, actual Google Benchmark 1.5.2 selects
N² for the set-returning call and N for the vector-returning call in both forward
and reverse size orders. Dense-ID versions select N with either API. At 8,192
edges, colliding-set calls take 46.45–46.77 ms, versus 24.29–24.32 µs for vector
calls. These stars end in one contraction, without sampling or verification;
they make output unusually dominant. This is not a general KKT speedup factor.

The two APIs are explicitly different output contracts. Input construction is
excluded, but complete solver calls and result destruction are timed. There are
seven sizes and five repetitions per size. N is vertices plus edges. The supplied
independent analyzer reproduces all eight CPU-selected models, coefficients and
RMS values. Google's wall coefficients use its CPU-selected model. The historical
recursive-family fits and cross-algorithm results were not overwritten.

## A strict-order premise really can fail

The original KKT algorithm supports equal weights. Its
[published Section 1.1, page 322](https://www.cs.cmu.edu/~guyb/paralg/papers/KargerKleinTarjan95.pdf#page=2)
prescribes numbering edges and breaking ties by those numbers. Distinctness is
then a simplification of the analysis. Persistent `(weight, ordinal)` comparisons
need no initial sorting; the ordered scan in the sampling lemma is a proof
device. Our scalar verifier omitted that global tie order, so the witness below
exposes an implementation limitation, not a limitation of KKT.

Globally distinct weights are a precondition of the existing solver. A deliberate
violation—hierarchy-ordered path plus 8n distinct cross-half chords, all weight
one—makes the selected retained-edge variant retain all crossing edges. The
strictly-heavier predicate cannot remove an equal-weight edge.

After two contractions, q=n/4 vertices and about 8.25n edges remain. At sampling
probability 1/8, the expected-light premise would give q/p=2n. It is false for
this unsupported input, regardless of the sample. The continuation branch alone
processes Ω(m log n) edge records. The archive includes the exact finite formula,
ordered-quotient checks and full-solver counters. The default deduplicating policy
is a negative control: it finishes quickly on this same tied input.

An opt-in adapter resolves ties by assigning unique ranks in (original weight,
original input position) order with four stable byte-radix passes over signed
32-bit weights. Those passes are a workaround for this implementation, not a
theoretical requirement of KKT. The global order survives temporary sample-ID remapping. It
preserves IDs, endpoints and edge-record order. Its chosen forest is also minimum
under the original weights; use the original graph when reporting that cost.

[Rank adapter and standalone native/sanitizer validation, commit 0473d5b4](https://github.com/FranciscoThiesen/karger-klein-tarjan/commit/0473d5b46ea0d88694314a1a7ebb3360fe1864ea).

On the constructed family, ranked ties reproduce the distinct-weight controls
on all nine recorded solver counters. Recursive input volume per edge stays near
1.42–1.45, versus 4.09→8.10 for raw ties. Ranking itself adds explicitly counted
linear work and storage. It is not automatically applied by either public API,
and this study makes no wall-time speedup claim for ranking.

## Full-cost locality controls

Degree packing counts degrees, finds a stable hot/cold vertex permutation, copies
and relabels the edges, then solves. All those costs are timed. Every arm uses
the same vector return contract; returned-vector destruction is excluded equally.
An identity-copy control separates copying from the full policy.

Across six families, selected-policy sizes 16K→1M, two graph seeds, reversed
campaigns and a default-policy 64K confirmation, all 2,520 recorded calls pass the
exact MST and clock checks. No case meets the predeclared repeated 10% improvement
screen. Selected dense families generally become 7–14% slower; stars lose more.
An independent checker replays 3,600 numerical cells. The rejection applies to
this policy, not every possible vertex layout.

The isolated map-only probe omitted both preprocessing and a second indexed
minimum array used by the complete contraction loop. Their combined footprints
explain why extrapolating the isolated gain was unsafe. This is a source-derived
working-set observation, not a measured cache/TLB miss attribution.

The separate map-width study narrows finalized labels to 16 bits only when at
most 65,536 first components exist. Signed successor markers remain wide. It
compares the original helper, a forced-wide refactor and the adaptive policy,
charging allocation, conversion and old-map release. Exact ordered results and
independent prefix oracles cover the representation boundary. The additional
conversion visits are bounded by 2n across supported recursion; this is a
source-level argument and empirical counter check, not a new C++/Lean theorem.

Both 66-case timing campaigns close with all 2,772 recorded calls passing,
including 396 warmups. At 32K vertices, the three dense families show 2.8–5.5%
lower CPU time across both graph seeds and orders; comparison with the forced-wide
refactor also retains a modest gain. At 1M vertices, dense-family ratios return
to 0.991–1.010. No case meets the declared repeated 10% improvement screen.
Stars return before map conversion but still show timing variation, including
a retained large-input loss. This negative control prevents attributing every
ratio to narrowing. The independent native checker replays 10,476 numerical
exports, schedules and clock/oracle records. The policy remains experimental.

## Current-vector whole-solver refresh

The November 9 study freezes revision 5e0f0091, the selected vector solver and
solver seed 42. Three synthetic families—hierarchy, shuffled twin and random—use
m=32n, four sizes from 16K to 1M vertices and two graph seeds. Two opposite-order
native campaigns retain 672 recorded solves and 96 no-op observations, all passing
exact-result and measurement gates. A separate 24-input work run exactly matches
all 65 baseline counters per input. No production code changed for this refresh.

From 16K to 1M, instructions/item rise 0.8–2.2%, cycles/instruction rise 49.9–59.0%,
and CPU time/item rises 52.2–60.2%. The factors use the same six observed calls,
with exact rational exports. Plain calls reproduce the large timing rise;
observed/plain CPU ratios span 0.9886–1.0116. No family/seed pair crosses the
predeclared repeated 5% instruction-growth threshold. No extra optimization
campaign was triggered to obtain a preferred curve.

This distinguishes modest instruction-volume growth from a much larger
execution-cost increase. It does not allocate that cost among cache/TLB levels,
instruction mix, dependencies, branch prediction or host interference. The
task counters include counted kernel work; their performance-core subsets and
counted cycle rates do not establish affinity, exclusive cache use or physical
frequency. No-op costs are retained without subtraction. Background load is
recorded; the machine is not certified idle.

After extracting the archive, read `docs/hardware-refresh/RESULTS.md`. Replay
the independent arithmetic without a native binary:

```sh
python3 benchmark/hardware_refresh/check.py --output /tmp/kkt-hardware-checks.json
```

The checker reconstructs raw snapshots and all schedules, 15,708 JSON numeric
values, 3,996 exact fractions and 4,896 CSV values. It also verifies the matching
historical work records included in the archive. The main plot and supplemental
factor/observer-control plots are under `docs/hardware-refresh/figures`.

## A locality-preserving control

The November 13 experiment keeps the solver unchanged and tests row-major grids
and forests of contiguous 256-vertex dense hierarchy tiles. Each has a globally
relabeled twin with the same weights, IDs and edge order. There are four sizes
from 16K to 1M vertices, two graph seeds, opposite campaign orders and a separate
work run. All 896 recorded solves and 128 no-op observations pass their gates.

Only local tiles pass the predeclared full-range screen: at most 5% variation
in instructions/item, 10% in CPI and 15% in CPU/item on every seed/order curve,
with substantial sampling and filtering. Their endpoint CPI rise is 4.1–7.2%
and CPU/item rise is 3.0–6.2%. They reach depth four and remove an aggregate
0.885–0.888m heavy-edge occurrences across recursion. One full solver call
processes the whole forest; no external component batching is used.

Local-grid CPI still rises 14.6–16.3%; the permuted grid rises 38.3–40.2%.
Permuted tiles narrowly miss the CPI screen at 10.2–10.9%. Every control and
every size is retained. All 1,040 logical-field comparisons between layout twins
match exactly, although that does not imply identical machine instructions.

Read `docs/unit-cost-regimes/RESULTS.md` after extraction. Reconstruct all raw
counter arithmetic, full-range screens, paired facts and CSV exports with:

```sh
python3 benchmark/unit_cost_regimes/check.py --output /tmp/kkt-unit-cost-checks.json
```

The independent checker covers 21,075 JSON numeric values, 5,459 exact fractions
and 6,528 CSV numeric values. It requires no native executable. Desktop/mobile
figures and their source are under `docs/unit-cost-regimes/figures`.

This is approximately linear observed execution on a restricted, recursively
filtered family. Fixed component size bounds depth independently of total n;
even expensive per-component algorithms can scale linearly under that restriction.
It does not prove general KKT linearity, discharge the Lean premises, measure
cache/TLB miss rates or introduce a new competitiveness claim.

## What this establishes

These studies separate removable library work, a violated graph precondition,
and representation costs under valid inputs. They do not establish that the
complete implementation is linear, that hardware inherently inserts an
asymptotic logarithm, or that a preferred finite-range fit is an optimization.
The host was not certified idle, and no fixed frequency, affinity or cache
residency was established. All observations and controls are retained.

The focused code commits are separate branches; this note does not claim they
have been merged into master. The full research history remains separate from
those publication branches. No generated HTML is included in this archive.
