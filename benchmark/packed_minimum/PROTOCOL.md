# Packed minimum experiment

This is a fresh intervention on parent `b97eece086351554d3824dbc6d679f32d692b2dc`, in a separate worktree. Existing captures, runners and published results remain unchanged. Root owns every native launch; writing this protocol or a runner is not a measurement.

## Question and intervention

Does removing the dependent `minimum[v] -> edges[index].cost` load from the retained-parallel contraction minimum scan reduce its increasing cost per edge and improve end-to-end scaling? The packed policy stores a signed-order-biased cost and input position in one unsigned 64-bit word. It retains the first-position tie rule and doubles this minimum-state array from 4n to 8n bytes. This is one implementation intervention, not a changed graph distribution or a new algorithmic bound. No expectation of a particular fit is an acceptance criterion.

All variants retain the measured depth-query, parallel-edge, Edge-view, compressed-query, and one-eighth-sampling configuration. Reference and packed have identical translation-unit definitions and all object hashes other than `kkt.o` must match. The packed dispatch macro is passed only to `kkt.cpp`. Both reference and packed use the current template header, so a third `old_depth` control compiles `kkt.cpp` and its native headers from the exact parent revision. Its remaining objects are the fresh reference objects. This control separates a possible template/refactor regression from a packed-policy gain. The frozen snapshot records every source hash and rejects any production difference beyond the two declared KKT files.

## Build and correctness

Eight native variants are built: reference/packed × uninstrumented, work, phase, plus old_depth × uninstrumented, work. Clang is explicitly invoked through `/usr/bin/arch -arm64`; flags are C++17, O3, march=native, assertions retained, no LTO, and the Xcode SDK. Each compile/link has a bounded owned process group; normal commands have a maximum 300 s, 12 GiB sampled group RSS ceiling, with stricter 180 s/4 GiB compilation and 60 s link deadlines. Actual exit zero and an empty owned group are mandatory. The linked executables must be native arm64 with a 512 MiB main stack. Environment overrides follow the unchanged scaling controller's policy.

Before timing, independently archived focused native and ASan/UBSan tests, existing edge-view/retention suites, and smoke/work captures must pass. The gate binds the exact build inventory, gate sources and raw artifacts. The focused suite checks signed extrema, equal-cost ties, position versus public ID, loops, parallel edges, empty/disconnected graphs and multiple contraction rounds. Work captures require exact equality of all 65 counter fields across all policies and repetitions; these counters describe logical work, not the packed array's byte count. Both minimum-state policies deliberately count n initialized logical slots.

Every diagnostic process constructs the exact existing deterministic fixture, computes an independent Kruskal reference, certifies that reference, compares the solver's complete selected edge-ID set on every warmup and timed repetition, and checks input immutability. These checks occur outside the measured boundary. Input m, weighted fingerprint and topology fingerprint must match the immutable historical fixture manifest. Historical **times** are never pooled with fresh observations.

## Declared schedule

The screen uses all three families `leaf_hierarchy4`, `leaf_shuffled4`, `gnm_random`; n = 1,024, 16,384, 262,144, 1,048,576; graph seeds 19000013 and 19000043; sampling seed 3001. This is 24 inputs. Edge counts remain 32n for the two leaf families and 16n for random. G1 sizes ascend; G2 sizes descend. Within each input, two-policy process launch order alternates. Three-policy process launch order rotates by case. These are positions across cases, not within repetitions; graph seed and size order remain confounded.

- Smoke: three small G1 inputs × old_depth/reference/packed work builds; one warmup plus one retained call.
- Work: all 24 screen inputs × old_depth/reference/packed work builds; one warmup plus one retained call. All 65 counters must agree exactly.
- Primary timing: all 24 inputs × reference/packed uninstrumented builds; one warmup plus three timed calls per child.
- Phase: the same 24 inputs × reference/packed phase builds; one warmup plus three diagnostic calls.
- Refactor control: six G1 endpoint inputs × old_depth/reference/packed uninstrumented builds; one warmup plus three timed calls. A separate campaign, never pooled into primary timing.

Each campaign has a 7,200 s overall ceiling; each child retains the 300 s/12 GiB ceiling. All stdout/stderr, certificates implicit in successful diagnostic completion, fingerprints, actual clocks, counter values, receipts and failed attempts are preserved. A failed, unknown-exit or poisoned child halts the campaign. There are no retry-to-win or discarded-loss rules.

Before seeing timing, the expansion is fixed: the same three families, both graph seeds, one sampling seed, at every power of two from 1,024 through 1,048,576 (66 unique inputs), each run in both ascending and descending size order for the same graph seed: 132 input positions. This breaks the screen's graph-seed/order confounding. Full-work uses reference/packed, one warmup plus one call and exact counter equality. Full-timing uses reference/packed, one warmup plus three calls, and additionally requires that full-work gate. A worthwhile signal is a lower ratio of absolute median time at the largest size for at least one family on both graph seeds and both clocks, together with lower minimum-scan ns/edge and no unexplained old_depth/reference regression. Mixed or null results remain publishable and can stop this candidate; the expansion's purpose is to estimate the curve, not to secure an N label. Actual eleven-size Google Benchmark runs are a separately declared subsequent stage, with native/library times kept distinct.

## Analysis and interpretation

Keep every warmup in raw exports and exclude it explicitly from measured summaries. Report wall and process CPU separately. Report the ratio of separate medians and the median of matched-repetition ratios as **different statistics**, including individual ranges and every loss. Matching process/repetition labels does not reproduce the same machine state. Show all inputs and both graph seeds, without an aggregate concealing a family regression.

Use N=n+m consistently. Fit N and N log2(N) to each family/graph-seed curve without replacing Google Benchmark's actual output. The four-size screen is weak model evidence. Separate phase measurements locate phase changes but cannot be added to uninstrumented CPU times. Minimum-scan time per edge is a useful diagnostic; work counters overlap and cannot be summed as a literal CPU model. Do not infer measured cache misses, hardware latency, or causality solely from a speedup. A linear work bound can coexist with a rising finite-range time per input; a faster curve that still prefers N log N is an honest result.

## Commands

Run from this worktree with unique output directories; root executes these serially:

```sh
python3 benchmark/packed_minimum/run.py build .build/packed-minimum/build01
python3 benchmark/packed_minimum/run.py capture benchmark/results/packed-minimum-2026-10-16/smoke01 --build .build/packed-minimum/build01/build.json --mode smoke
python3 benchmark/packed_minimum/run.py capture benchmark/results/packed-minimum-2026-10-16/work01 --build .build/packed-minimum/build01/build.json --mode work
```

Timing/phase/control additionally require `--gate` for smoke capture, work capture and the native/sanitizer correctness gate. Every capture is reloaded with `run.py check CAPTURE_JSON`; analysis consumes `load(path)`, returning `(checked_capture, all_raw_rows, bound_sha256)`. Rows include policy, variant and case_index, plus size_order in full campaigns while preserving every diagnostic field. Never edit sources, runner, protocol, test, or frozen input artifacts after build/capture; any correction is a new explicit attempt.
