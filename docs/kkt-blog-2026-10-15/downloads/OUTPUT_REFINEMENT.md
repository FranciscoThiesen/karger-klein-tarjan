# Removing assumptions without hiding their costs

7 November 2026. A follow-up to “Maybe KKT is not galactic after all.”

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
