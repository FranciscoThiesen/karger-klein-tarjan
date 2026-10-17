# A controlled prefix-label working-set diagnostic

Source design only; no implementation, build, test, timing or rendering is
claimed here. This is a query-locality diagnostic, not a new MST or Google
Benchmark campaign. Root owns any later release into the serial native queue.

## The useful intervention

Build one perfect binary tree of height H=22 once per fresh process and keep
its actual `verifier_detail::prefix_label_depth_lca` alive. Keep the original
16-byte `{code,boundaries}` records and the entire legacy depth-LCA member.
Vary only the leaf indices supplied to the actual `query_depth` method. This
holds tree shape, n, maximum label length, total helper allocations and the
constructor's work fixed across all measured widths. A growing-tree experiment
would also change those quantities and is a weaker first isolation.

Number vertices in breadth-first heap order, with root0 and children2v+1/2v+2,
stored as the same directed child adjacency accepted by the production helper.
Let L=2^H, n=2L-1 and b=L-1 be the first leaf index. For width W, choose

```
u = b       + (random_left  & (W-1))
v = b + L/4 + (random_right & (W-1))
```

Use W=2^6,2^7,...,2^20. Every pair crosses the first and second leaf quarters,
so its LCA is the root's left child, at depth1. All indices remain valid.

The current encoder gives each non-bottom binary edge two bits (`00` or`10`)
and the bottom edge one bit. Thus every leaf uses exactly2H-1=43 bits. Both
endpoints start with the root-left code`00`; their next edge codes diverge at
the third bit. Consequently the XOR is nonzero, its highest set bit is61,
`clz(xor)=2`, and the intersected boundary mask has exactly one completed edge.
The eligible branch, nonzero-XOR branch and prefix-length result are invariant
across every pair and width. Require actual `word_eligible()==true` and
`maximum_label_bits()==43` before any timing. The independent scalar oracle
is the tree geometry, not another timing implementation.

## Inputs and measurement boundary

Fix Q=2^20 pairs and use the same two runtime-generated random words per pair
for all widths in a process. Generate words outside timing from a specified,
source-pinned integer PRNG; mask and form indices outside timing. Refill one
fixed 8Q=8MiB pair buffer at the same address for each condition. No PRNG,
masking, allocation, tree construction, coverage counting or validation is
inside the measured loop.

Use a separate translation unit for a noinline benchmark wrapper taking an
opaque helper reference, runtime pair pointer and runtime Q. Inside its loop,
call the real inline `query_depth` method and accumulate a uint64 checksum.
Disable LTO; do not copy the scalar word-query expression or mark the method
itself noinline. Runtime arguments and opaque construction prevent setup-known
constant answers from becoming a loop returning Q. Timer start/stop surround
only the wrapper call, including its checksum accumulation. Check checksum==Q
after every warmup and timed call using a throwing/explicit-error oracle, never
an assertion that might disappear. Use both elapsed and process CPU clocks.
Keep assertions explicitly enabled and work/phase instrumentation disabled.

Before timing each generated buffer, check its endpoint domains and the exact
label/XOR/boundary invariants outside the timer. The already gated helper's
correctness plus these checks supports the per-query answer1; the timed sum
alone could otherwise hide offsetting wrong answers. Retain a digest of the
ordered endpoint stream, its seed and generation recipe.

## Footprint means addresses actually requested

Two W-leaf windows have addressable label payload32W bytes:2KiB at W=64 through
32MiB at W=2^20. The full label vector stays128MiB minus16 bytes at every width.
These are different quantities. With replacement, Q fixed and W largest,
expected coverage is approximately1-exp(-1)=63% of each window, so do not label
32MiB as uniquely touched data. Count exact distinct endpoints outside timing
with a small reusable bitset and report16 times that count. Also report distinct
cache-line/page addresses if their actual native granules are recorded; these
are requested-address counts, not measured cache or TLB misses. Do not assume
a cache-line size or reuse a translated-process page-size observation.

The 8MiB sequential endpoint buffer is present at every width. Its traffic and
cache occupancy can interact with the label gathers, even though its size and
address are fixed. A larger W changes locality/reuse and potentially page
translation and memory-level overlap together. That is the controlled effect;
it does not isolate a particular cache level or the latency of one load.

Pair each target width with a W=64 hot-window anchor, using the same buffer,
helper and wrapper. Alternate which condition runs first. At W=64 both buffers
are identical, providing an internal noise/order control. Regenerate outside
timing, run one complete warmup and retain three timed calls per condition.
A hot-window control includes the same endpoint stream traffic and real query
instructions; do not subtract a synthetic index-only loop and call the
remainder label-load latency. A warmup controls immediate setup effects but
does not prove a stationary cache, clock or thermal state.

## Small fixed schedule and resource bounds

Use two declared index seeds, each in both ascending and descending W order,
in four fresh process curves: seed1 ascending/descending, then seed2
descending/ascending. The seed/order crossing prevents confounding one seed
with one order. Alternate target/anchor order by width index and process index,
so each width has two processes per ordering. Keep all calls and failures;
there is no favorable-size selection, bootstrap of nested calls or stopping
rule based on a win. Four processes ×15 widths ×2 conditions ×4 calls gives
480 raw records (120 warmups,360 timed), each checksumQ. The repeated hot
anchors expose drift within each process; paired labels are sequential, not
simultaneous. Four processes support a controlled diagnostic, not a general
population confidence interval.

All sizes fit signed32 indices safely: n=8,388,607, Euler length16,777,213,
block size11 and word length43. The current constructor still allocates Euler,
log, row-vector sparse tables, graph adjacency and an8n-byte scratch weight
array, although none is queried on the word path. Their logical storage plus
labels and input buffer is roughly below1GiB under the current 64-bit vector
layout; allocator overhead, sanitizer inflation and RSS must be observed, not
assumed. Preserve construction duration/RSS separately and keep these objects
alive throughout a curve. No allocation elision or prefix-only constructor is
part of this intervention.

Reuse the existing owned process controller: explicit arm64, clean environment,
300s and12GiB per timing child, one serial1,800s campaign ceiling with remaining
time caps, captured commands/stdout/stderr/receipts and cleanup proof. A bound
resource failure stays a failure. If a smaller maximum becomes necessary,
redeclare a separate attempt before collecting timing; do not silently remove
the largest point. Smoke/correctness/sanitizer checks use the same source with
small declared heights and runtime inputs before performance release. Root
runs no other native or rendering jobs during these children.

## The actual-code gate and interpretation

Bind exact header, wrapper, main, compiler/SDK, flags and binary hashes. Inspect
the emitted wrapper and call sites: genuine endpoint-buffer reads, both label
records' code/boundary operands, the real eligibility/assertion guards (or
valid loop-hoisted guards), XOR/prefix-mask/popcount computation and checksum
update must remain. Reject constant-return folding, missing data loads,
unintended instrumentation, LTO specialization or a substitute scalar kernel.
The same compiled wrapper serves every size/condition; it must not switch to
size-specialized bodies. Inlining, unrolling and hoisting are allowed when the
actual shared query semantics and memory dependencies remain. Record static
instructions; do not infer hardware operation counts merely from C++ syntax.

A reproducible target/anchor slowdown as the observed label working set grows,
with invariant query code/branches/count and stable hot anchors, would provide
controlled evidence that query access locality alone can increase measured
cost. Flat target times would bound that effect in this setup. Either outcome
is useful. Neither identifies cache versus TLB/DRAM, proves the cause of the
whole KKT curve, predicts the exact impact in `query_gather`, nor establishes
O(N) or O(NlogN). The full solver has different endpoint distributions,
interleaved work, construction and memory pressure; connect this diagnostic to
those observations as a mechanism check, not as a replacement benchmark.

Source inspected:

- `/Users/random_person/Desktop/kkt-prefix-label-depth/verifier/experimental_prefix_label_depth.hpp`
- SHA-256: `e7a8d6db14a513b7760263d972fa89e98c3dd3cc53217f6d1c8846860b5955ed`
