# Narrow finalized contraction maps, without changing the graph

Prepared before timing, 7 November 2026. This is an opt-in experiment on the
selected fused two-round contraction. The default public policy is unchanged.
Production sources are frozen at `f5e75137949051c0ba6a0485d8d4a6e4a810503b`.

The first minimum scan and signed successor walk still use their original
representations. Once every first-component label is finalized, the candidate
uses a single dispatch: at most 65,536 components permits a `uint16_t` map;
larger counts retain `int`. A range constructor converts the `n` labels once
without a separate zero-fill loop. The old `int` map is freed before the second
round's repeated edge scans. The remainder is templated on the map element
type, so the edge loops contain no runtime type selection.

Label 65,535 is valid during first-component lookup. During final composition,
it becomes the inactive sentinel: every active second component contains at
least two first components, so at most 32,768 final components remain, with
active IDs at most 32,767. Signed markers are never stored in the narrow map.
Both inactive first components and inactive final components map to the same
sentinel. The wide specialization retains the original `-1` representation.

Allocation, conversion, old-map release, internal temporaries and subsequent
solver work are inside every timed observation. Only the returned vector's
destruction is excluded, equally for both arms, as in the degree-packing study.
No input-edge copy or vertex renumbering is required. Logical counters charge
`n` additional initialized slots and vertex visits on each narrow dispatch;
separate fields report narrow/wide calls and the total converted labels.

## Controls and correctness

One executable contains three solver entries, compiled with the same selected
flags and sharing the same verifier implementation:

- `baseline` uses the original fused helper.
- `wide_refactor` uses the new helper/template organization but forces `int`
  storage and performs no conversion.
- `narrow` enables the conditional `uint16_t` policy in that same new helper.

The latter two translation units are temporary source overlays containing one
additional include and one changed fused-helper call, with a compile-time
policy of false or true. Their external entry symbols are renamed at compile
time so all implementations coexist. The committed production file is never
edited. Build receipts retain the exact overlays and complete source hashes.
The practical comparison remains `narrow/baseline`; `narrow/wide_refactor`
diagnoses the width policy, while `wide_refactor/baseline` exposes changes due
to function organization and compiler output.

All three entries return vectors. Complete selected vectors must match in order,
not merely cost or unordered membership. A separate Kruskal/DSU oracle checks
the unique MST. Direct helper tests compare selected IDs from both rounds,
the second-started flag, metadata and every ordered quotient record against an
independent DSU oracle that materializes two successive quotients. Fixtures
exercise 65,535/65,536/65,537 first components, valid first label 65,535, inactive
high labels, 32,768 final active components, isolates, empty/disconnected
graphs, parallel edges and signed costs/IDs. Prefix-only ties/loops do not
extend the public solver's distinct-weight, loop-free contract.

Native, instrumented and native LLVM ASan/UBSan binaries run the full self-test.
For every measured fixture, a separate instrumented observation compares every
existing solver work field. The wide-refactor control must match exactly;
the narrow policy differs only by the explicitly charged conversion visits
and slots. This check addresses graph volume, sampling,
recursion and verifier work; these are logical counts, not hardware events.

## Matrix and timing

Dense families `leaf_hierarchy4`, `leaf_shuffled4` and `random_32` use seven
dyadic sizes from 16,384 through 1,048,576 vertices, with `m=32n`. Sparse controls
`grid2d_random`, `star` and `hierarchical_path` use 16,384, 65,536, 262,144 and
1,048,576 vertices. Graph seeds are 19000013 and 19000043; solver seed is 42.
The 66 cases are shuffled with fixed seed 20261107, then repeated in reverse
child order. The selected flags are retained parallel edges, packed minima,
composed maps, eighth sampling, compressed/depth/prefix queries and fused
two-round contraction. No edge-view flag is added.

A baseline oracle invocation precedes the retained one-call warmup of each
arm. Each child then runs all six arm permutations: ABC, BCA, CAB, CBA, ACB,
BAC. Each arm appears twice in every position. Reversing a campaign also
reverses each permutation. There are six measured calls per arm and 21 recorded
calls including three warmups. Each result must match the previously certified
baseline vector exactly, and the original input fingerprint must remain equal.

Report both process CPU and steady wall clocks, every call, per-case medians,
candidate/baseline ratios and time per `n+m`. Compare absolute costs and adjacent
size growth; making small graphs slower is not a useful flattening. The
predeclared practical screen is ratio at most 0.90 on both clocks, both graph
seeds and both campaign orders at a size. Every loss or reversal remains.
Two-seed ranges are descriptive, not confidence intervals.

A continuous-clock check rejects discrepancies over 10 ms plus 1% of wall
elapsed time. Each child has a 900-second timeout. Host activity is recorded;
idle cores, fixed frequency, affinity and cache residency are not certified.
There are no PMU miss counts and no attribution to a specific cache/TLB level.
This experiment changes an element width and adds conversion work; it does not
establish a universal optimization or a new asymptotic time bound.

## Commands

```sh
python3 benchmark/map_width/build.py --products .build/map-width-new \
  --receipt benchmark/results/map-width-new/build
python3 benchmark/map_width/run.py --build benchmark/results/map-width-new/build/BUILD.json \
  --output benchmark/results/map-width-new/forward --order forward
python3 benchmark/map_width/run.py --build benchmark/results/map-width-new/build/BUILD.json \
  --output benchmark/results/map-width-new/reverse --order reverse
python3 benchmark/map_width/run.py --build benchmark/results/map-width-new/build/BUILD.json \
  --output benchmark/results/map-width-new/work --order forward --work
```

Output paths must be new. Native binaries and snapshot build products stay
under `.build`; publish only source, protocols, exact receipts and raw records.
