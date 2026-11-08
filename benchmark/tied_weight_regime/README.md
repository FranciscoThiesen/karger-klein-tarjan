# Equal weights expose a different proof assumption

This is an **untimed diagnostic**, not a benchmark victory. Raw tied weights are
outside this repository's supported full-KKT contract. The README already
requires distinct weights. The experiment deliberately violates that condition
to identify what breaks, and separately tests an opt-in way to restore it.

The fixture is a simple graph: no self-loops or parallel input edges. For
`n = 4^h >= 256`, order a path's edges by the trailing-zero count of each cut index,
then append `8n` distinct cross-half chords. There are `m = 9n - 1` edges.
The raw-tie arm gives every edge weight one. The unique-weight control assigns
increasing costs in the same input order. IDs, endpoints and edge order match.

## Why retained contraction keeps paying

The retained-edge configuration preserves the order of surviving edges. With
all weights equal, the first incident edge is chosen. The hierarchy-ordered
path therefore contracts contiguous pairs each round. Every added chord joins
the left half to the right half, so all `8n` chords survive until the final
contraction. Two-round contraction changes `n_j` to `n_j/4`.

The verifier marks an edge only when its cost is **strictly greater** than the
maximum cost on the sampled-forest path. Every existing path here has maximum
one. Edges whose endpoints lie in different forest components are also kept.
Consequently every edge is light, regardless of the sample. Deterministically
choosing the first minimum in Boruvka is not enough: the filter still ignores
that tie order. Every stage needs the same strict total order. The usual
expected-light-edge bound cannot hold for this strict comparison on arbitrary
ties. This is a violation of the sampling theorem's ordering premise, rather
than evidence about cache capacity or the quality of `mt19937`.

This fails a specific premise in the checked Lean model, not its algebra. After
root contraction, `q=n/4` and `r=8n+n/4-1`. With `p=1/8`, the expected-light
premise asks for at most `q/p=2n` edges, while raw ties deterministically retain
all `r`. At `n=65,536`, the recorded root has **16,384 vertices and 540,671
edges**, versus the premise's **131,072-edge** bound. Every selected raw-tie row
has `verifier_edges == filtered_edges`, confirming zero filtering across all
verifier calls. No cache or PRNG explanation is needed for this failure.

The continuation spine alone, excluding all sample-recursion work, visits

\[
\sum_{j=0}^{h-1}(8n+n/4^j-1)
= 8nh + (4n-4)/3-h
= \Omega(m\log n).
\]

The witness checks each quotient's vertex count and exact surviving-edge count
with the actual retained contraction helper. Full-solver counters must exceed
this spine count. This is a lower bound; it does not characterize every other
piece of the recursive execution.

This argument is specific to the retained-edge variant and this edge order.
The default deduplicating contraction changes quotient order and removes
parallel quotient edges. Its raw-tie control terminates in two contractions on
these fixtures. A result for one configuration must not be generalized to the
other.

## An explicit linear adapter, with its costs counted

[`experimental_weight_ranks.hpp`](../../kkt/experimental_weight_ranks.hpp)
constructs a copy with globally distinct ranks ordered by `(cost, input
position)`. It uses four stable least-significant-digit passes over 8-bit chunks
of signed 32-bit costs, flipping the sign bit for ascending signed order.
Stability supplies the input-position tie break without a comparison sort.
IDs, endpoints, record order and legacy metadata remain unchanged. Ranks live in
the cost field, so recursive samples retain the same global tie order even when
they replace edge IDs with parent positions. Comparing `(cost, current ID)`
locally would not establish that invariant.

The adapter is deterministic `O(m + 256)` in the fixed 32-bit word model, and
uses `O(m + 256)` additional storage. Its counter receipt explicitly includes:

- `m` copied edge records and `m` rank writes;
- `4m` histogram visits and `4m` scatter visits;
- `3m` index initialization/write slots;
- 1,024 zeroed histogram slots and 1,024 prefix-scan slots for nonempty inputs.

These are logical counts, not CPU instructions or complete allocator costs.
The untimed solver counters exclude preprocessing, so preprocessing has its
own fields on every result row. A wall-clock comparison must include the copy,
ranking, allocations and destruction; this experiment makes no timing claim.

The adapter is opt-in and experimental. It is not called by either public KKT
entry point. Ranks refine the original weight ordering, so the ranked MSF is
also an MSF under the original weights. The original graph must be retained
when reporting its original total cost. The implementation rejects edge counts
that do not fit an `int`; the 32-bit and index domains are explicit.

## Retained results

The [authoritative run04 receipt](results/run04/manifest.json) passes 90
full-solver matrix cases and 516 self-test solver invocations. All four
executables are confirmed arm64 by `file` and `lipo`; compiler invocation,
target and execution are forced to arm64. The [result reader](analyze.py)
validates every record, hash, root quotient and continuation-spine formula
before producing [the summary](analysis04/summary.csv) and
[check receipt](analysis04/CHECKS.json).

The earlier run03 regular compiler had an unforced x86_64 target, although its
sanitizer builds explicitly used arm64. That receipt remains as an untimed
cross-architecture control. The [complete comparison](analysis04/CROSS_ARCHITECTURE_CHECK.json)
confirms exact equality of every field of all 90 matrix rows: **2,340 fields**.
All pinned production source files are identical across the two captures.

These are medians over the three retained sampling seeds. The quantity is total
recursive input-edge volume divided by original `m`, not elapsed time or total
machine work:

| Vertices | Selected raw ties | Selected unique control | Selected ranked ties |
| ---: | ---: | ---: | ---: |
| 256 | 4.086 | 1.417 | 1.417 |
| 1,024 | 5.087 | 1.451 | 1.451 |
| 4,096 | 6.092 | 1.453 | 1.453 |
| 16,384 | 7.098 | 1.453 | 1.453 |
| 65,536 | 8.098 | 1.451 | 1.451 |

The ranked and unique arms match exactly on all nine reported solver counters
for each individual configuration/size/seed pair. Ranking has its own additional
linear preprocessing counts; those costs are not included in this solver-only
table. The default raw-tie arm has recursive input-edge volume exactly `m` and
no verifier invocation on this family. These controls are retained alongside
the selected variant's losses.

`run01` was interrupted to avoid overlapping another timing campaign. `run02`
passed default native checks but its Apple Clang 15 sanitizer executable exited
with SIGILL and empty stderr; it is not accepted as complete validation. In
`run03`, regular builds use Apple Clang 15 with an unforced target, and explicit
arm64 Homebrew LLVM 22.1.8 ASan/UBSan builds pass both configurations. `run04`
corrects regular builds to verified arm64 and repeats all native and sanitized
checks successfully. The failed attempt is retained;
we do not attribute the startup failure to an algorithm defect.

## Reproduce and scope

```sh
python3 benchmark/tied_weight_regime/run.py \
  --output /tmp/kkt-tie-regime-new-run
```

The output directory must be new. The runner reads production sources from
revision `bb34aed0`, before the vector API change, into a temporary directory.
It overlays only the experimental adapter and this witness. It records all
production/header hashes, compiler commands, SDK, binary hashes and exit codes.
No production source or installed library is modified.

The matrix has five sizes, three seeds, and three arms (`distinct`, unsupported
raw `ties`, and `ranked_ties`), for each of the default and selected builds.
Selected flags are explicitly recorded: retained parallel edges, packed minima,
composed maps, eighth sampling, compressed queries, depth queries, prefix labels
and fused two-round contraction. The edge-view flag is absent.

A separate, comparison-sorted Kruskal oracle uses `(original cost, position)`.
Ranked and unique arms must match its exact edge-ID set; raw ties must have its
minimum total cost and form a spanning forest, without requiring one particular
equal-cost forest. Every output edge is checked against the input, cycles are
rejected, and every input component must be spanned. Self-tests cover empty
inputs, isolates, disconnected components, parallel edges, signed extreme
costs/IDs, arbitrary repeated weights, and input nonmutation. Both native and
ASan/UBSan binaries run those correctness tests.

The fixture's own sorting and the independent oracle are outside solver work
scopes. They are test infrastructure, not part of the proposed algorithm.
The unbounded `Omega(m log n)` statement refers to the growing-word abstract
family; an actual fixed-width implementation only realizes a finite range.

The runner explicitly forces arm64 compiler invocation, target and execution.
It expects the system Apple compiler/SDK and an arm64 Homebrew LLVM
compiler at `/opt/homebrew/opt/llvm/bin/clang++` for the sanitizer checks. The
exact compiler versions and command lines belong to the receipt. Recompute the
reported ratios with:

```sh
python3 benchmark/tied_weight_regime/analyze.py \
  benchmark/tied_weight_regime/results/run04 --output /tmp/kkt-tie-analysis-new
```

Compare every recorded matrix field across the earlier mixed-architecture
capture and the corrected capture with:

```sh
python3 benchmark/tied_weight_regime/compare_runs.py \
  benchmark/tied_weight_regime/results/run03 \
  benchmark/tied_weight_regime/results/run04 \
  --output /tmp/kkt-tie-cross-architecture.json
```
