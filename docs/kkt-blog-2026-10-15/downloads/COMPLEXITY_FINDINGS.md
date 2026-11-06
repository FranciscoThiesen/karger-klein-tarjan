# A real output-cost failure, and a separate locality transition

This follow-up separates two questions that the label `N log N` cannot answer.
The native source, raw observations and independent arithmetic checks live in
the research repository under `benchmark/complexity_witness/`,
`benchmark/contraction_hotset_replay/`,
`benchmark/results/contraction-hotset-2026-11-05/` and `docs/complexity-proof/`.

## The output-container witness

For a star with `k` edges, reserve a default `unordered_set<int>` for `k`
elements and observe its bucket count `b`. Give the graph distinct weights
and unique IDs `0,b,2b,...,(k-1)b`. On the inspected Apple libc++, those IDs
all map to the same bucket. The entire star is its unique MST.

The production KKT code is unchanged. A temporary copy of the installed SDK
header adds a counter to the two unique-insertion bucket-walk loops. The runner
checks the expected source fragments before instrumenting and retains the
compiler, commands, source/header/binary hashes and exit statuses.

| Edges | Dense-ID node visits | Colliding-ID node visits | Contraction edge visits |
| ---: | ---: | ---: | ---: |
| 1,024 | 0 | 523,776 | 1,024 |
| 2,048 | 0 | 2,096,128 | 2,048 |
| 4,096 | 0 | 8,386,560 | 4,096 |
| 8,192 | 0 | 33,550,336 | 8,192 |

The default and the explicitly listed opt-in configuration each pass all eight
cases, including exact MST-ID checks. Every solve makes one contraction and
no sampling or verifier calls. These are counts, not timings. The existing
`hash_insert_items` counter reports only `k` and excludes collision probes.

Lean checks the formula `k(k-1)/2` in the abstract chain model. Its applicability
to this libc++ loop is established by source inspection and native counting,
not a formal translation of C++. The examples fit signed 32-bit IDs; the
unbounded theorem assumes a growing representable ID domain.

The API already states a constant-time hashing qualification. This family
violates it. A vector-returning interface could expose the existing internal
selected-ID vector without that assumption. This is not a laptop limitation,
and it cannot explain the dense-ID benchmark curves.

## Moving the memory-cost transition

The `leaf_hierarchy4` replay uses seven powers of two from 16K to 1M vertices,
two graph seeds, and `m=32n`. One quarter of vertices receives 253/256 of all
map reads. An exact bijection packs that quarter together, preserving the
logical graph, edge order, component values, full map allocation and kernel.
The same two map loads per edge remain. A separate predecoded stream kernel
provides a no-map negative control; its edge records are identical between
placements.

At 64K vertices the frequently used entries occupy 2,048 original cache lines
versus 512 packed lines: 256 KiB versus 64 KiB. Full map storage stays 256 KiB.

| Campaign | Map CPU, packed/original | Map cycles, packed/original | No-map CPU control |
| --- | ---: | ---: | ---: |
| Forward, 64K | 0.353–0.369 | 0.359–0.363 | 1.016–1.025 |
| Reverse, 64K | 0.348–0.370 | 0.358–0.370 | 0.983–1.010 |

Ranges cover the two graph seeds, not confidence intervals. Across all mapped-loop placement
pairs, instruction-count differences are below 0.027%. The transition shifts
toward larger graphs, but the advantage disappears: reversed 1M packed cases
are 1.6–6.5% slower on CPU time. Every round, loss and warmup remains retained.

Each campaign has 280 calls, including 56 warmups. Both pass native output
oracles and continuous-clock/process-lifecycle checks. An independent reader
recomputes 2,512 exported numeric cells directly from raw records. The host had
background activity; quietness, affinity and cache residency were not certified.

Encoding, allocation, graph reconstruction and validation are outside timing.
This is not a deployable whole-solver speedup. Preparation and validation affect
cache state; packing changes cache-line utilization, translation locality and
prefetch interactions together. No cache or TLB event was measured. The result
supports a specific access-layout mechanism, not a unique physical cache level
or a percentage attribution of all solver curvature.

## What the formal result means

The [checked model](LEAN_CHECKED.md) proves that a uniform upper bound on each
operation's cost preserves a linear total-cost bound. Exact equality of every
load's latency is unnecessary. A finite transition followed by a plateau can
therefore make Google Benchmark prefer `N log N` over the measured interval
without establishing an asymptotically nonlinear algorithm.

The current evidence does not show that KKT's expected-linear work theorem is
impossible to realize on a laptop. It identifies an extra API hashing assumption
and a concrete locality-sensitive operation in the dense workloads. Proving
the graph/sampling/verifier premises and their connection to C++ remains work
beyond the checked recurrence.
