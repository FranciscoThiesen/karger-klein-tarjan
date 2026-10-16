# Prefix-label depth queries: isolated fixed screen

Status: source prepared only. No imports, tests, native build, installation,
codegen or capture has run for this package. Root owns every release/launch.
The exact composed/depth parent is
`92ff6eb3e4cc33e1d082f0b05f1985465314aa23`; the future worktree is
`/Users/random_person/Desktop/kkt-prefix-label-depth`.

## Intervention and isolation

Reference uses unchanged depth_lca. Prefix always constructs that same helper,
then creates two-word prefix labels and scratch leaf weights. It uses a word
query only if every tree label fits64 bits; otherwise every query delegates to
the retained helper. This is independent of the boundary/first-visit/flat and
active-byte candidates. Parent and candidate KKT contraction flags are the same:
retained parallel edges, packed minima and composed quotient maps.

Only verifier/verifier_v2.cpp changes and one private prefix header is added.
PREFIX_LABEL_DEPTH is defined only on the candidate verifier TU and requires
DEPTH_QUERIES plus COMPRESSED_QUERIES. All other objects, including kkt.o, must
match pairwise in each instrumentation. Old_parent freshly compiles the exact
parent verifier against its snapshot and reuses reference's other objects.
The original depth/common headers and standard65 work fields are unchanged.

A helper of V vertices adds exactly3V initialized scalar slots and2V scan
visits. Its other63 fields, including lca_calls and lca_queries, are unchanged;
old_parent/reference remain exact on65. V is cumulative constructed-helper
vertices, not graph n or Euler entries. Warmups and every repetition must obey
the contract. A positive whole-matrix V witness is required. Either query
mode charges once. The retained legacy build and new label build enter two
sequential lca_build scopes, so candidate phase calls there are exactly twice
reference's; every other phase call count remains equal. Capture and reload
check this for every phase repetition, including warmup. Doubling a phase-entry
count does not double lca_calls or justify dividing the phase time by two.

Live label payload is16V bytes; temporary weight scratch is8V bytes during
label construction. Reference storage is always retained, including overflow
fallback. These are payload/lifetime statements, not peak RSS or cache metrics.
All extra construction and scratch destruction stay inside the existing timer.

## Fixed matrix and release gates

Use unchanged diagnostic fixtures: leaf_hierarchy4, leaf_shuffled4, gnm_random;
n=1,024,16,384,262,144,1,048,576; graph seeds19000013/19000043; sample seed3001.
G1 sizes ascend and G2 descend: seed and size order are confounded. Two-policy
order alternates (12 first/12 second per policy); three-policy order rotates.
No historical time is pooled, input/certificate/timer boundary is unchanged.

1. Build eight variants with the existing64-command schedule. Collect actual
   native and phase codegen, root and independent reviews; no pass boolean.
2. Run native and Clang22 ASan+UBSan correctness. The focused three-class oracle
   checks504 trees,6,276,084 pairs per policy,201 width,66 mask,84 append and
   4,289 scalar-rank cases. Require positive word and fallback trees/queries,
   exact summed coverage, equal native/sanitizer output and the source's64/65
   bit, root, unary, ancestor, late-overflow and deep-fallback checks. Existing
   positional/full-MST/edge-view/retention suites and exact result IDs remain.
   Two actual expected failures remove depth or compressed prerequisites while
   leaving prefix enabled; preserve failed receipts and exact guard diagnostics.
3. Smoke: G1 at1K, three families and three policies, warmup+one measured call.
   Work: all24 inputs, same three policies and calls. Strict work includes the
   exact63+3V/2V contract, old65 equality and positive construction witness.
4. Timing: all24 inputs, reference/prefix, warmup+three measured calls. Phase
   runs separately with the same matrix; its call counts obey the rule above.
   Control: G1 at1K/1M, all three families/policies, warmup+three calls. All three
   exact-build correctness/smoke/work gates are prerequisites to these campaigns.

Analyzer may derive ceil_log2(input_n)+2*path_max_height from its own matched
work rows. With lca_calls>0 and bound<=64, the separately reviewed FBT proof
makes this a sufficient guarantee that all helpers fit. A failing bound is
inconclusive, and no-helper rows are distinct. It is not measured maximum
label length, fallback frequency, new instrumentation, or an acceptance gate.

## Ownership and evidence limits

Retain existing owned arm64 controller, recorded AppleClang/O3/SDK environment,
assertions and512MiB stack. Sanitizers rebuild all production objects atO1 with
ASan+UBSan/no recovery/frame pointers. Capture child limits are300s/12GiB;
campaign7200s. Compile children180s/4GiB; links60s. Correctness ceiling3600s.
No competing native work or rendering during timings. Failed/partial/unknown
process states cannot pass; preserve original stdout, stderr, certificates,
fingerprints, hashes, receipts and cleanup evidence. Strict reload checks exact
build/parent/gates, serial contained child intervals and the complete matrix.

Keep every clock, warmup, loss and old-parent variation. Phase timing is separate
instrumentation, not a causal hardware explanation. Custom finite screen fits
are descriptive and are not actual Google Benchmark output or an asymptotic
claim. No Google/larger-size campaign or default adoption is authorized here.
