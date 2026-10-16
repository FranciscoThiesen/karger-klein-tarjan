# Prospective assertion-configuration ablation

Source/metadata audit only, prepared while the packed Google campaign runs. No compiler, preprocessor, disassembler, tests or native timing was launched; no current source or flags changed. This is a proposal for a separate build-configuration experiment, **not an implementation improvement or a measured speedup**.

There is a concrete source-level candidate beyond the algorithm's counted work: the depth-based verifier reads vertex depths and the next offset solely to check assertions in its gather/scatter loops. Those expressions are not included in the 65 logical work counters. Removing them might change the finite-range time curve, but neither a gain nor an N fit follows from this audit. Assertion expressions themselves add no logarithmic loop.

## The inspected builds keep solver assertions enabled

Recorded compile argv use `-O3` and contain no `-DNDEBUG` in:

| Record | Recorded command count | Scope |
| --- | ---: | --- |
| Current `.build/packed-minimum/build01/build.json` | 64 | Paired production/diagnostic variants and old-depth control |
| Current `.build/packed-minimum/google-build01/build.json` | 3 | Shared Google main and two links; production objects come from build01 |
| `/Users/random_person/Desktop/kkt-linear-scaling/.build/scaling-investigation/depth-build01/build.json` | 100 | Earlier depth-candidate build |
| Same worktree, `depth-google-build01/build.json` | 3 | Earlier depth Google main and links |
| Same worktree, `build04/build.json` | 40 | Earlier scaling diagnostic build |
| `benchmark/results/current-complexity-2026-10-15/validation/build-attempt04/inner/build-record.json` | 2 in `build_commands` | Original Google main/link; solver objects are inherited, not recompiled here |

These are metadata observations, not a new verification of every historical binary. The current Makefile and `benchmark/scaling_investigation/run.py:25` also specify `-O3` without NDEBUG. Optimization does not itself disable C++ `assert`.

In contrast, all **18 Google Benchmark library compilation commands** in that last record contain `-O3 -DNDEBUG`. That setting belongs to the separately compiled library; it does not disable assertions in the solver objects. A later ablation should keep the exact same library archive.

## Assertion-only reads in the active path

Line references below refer to the source inventory frozen in current packed build01. “Assertion-only” describes source data dependencies, not an observed machine-load count: inlining, hoisting, common-subexpression elimination and proving an invariant can remove checks already. Assembly inspection is still needed before attributing instructions or loads.

| Location | Assertion-only data access | Work the algorithm still needs |
| --- | --- | --- |
| `verifier/experimental_compressed_queries.hpp:131–138`, `add_request_depth` | `depth_[lower]` for `upper_depth < depth_[lower]`; scalar `computed_` and bounds checks | `requested_[lower]` read/modify/write and supplied `upper_depth` bit; no depth-array lookup is needed to form this request |
| Same file, `lookup_depth:172–179` | `depth_[lower]` for the proper-ancestor check; **`offsets_[lower+1]`** for the result-range check; scalar state/bounds checks | `offsets_[lower]`, `requested_[lower]`, popcount/rank and `values_[index]` remain necessary |
| Same file, `visit:73–83` | **`offsets_[vertex+1]`** checks the final number of answers written | Starting `offsets_[vertex]`, requested mask and path/median/weight/value accesses remain necessary |
| Same file, `bit/rank:91–100` | Scalar range/membership tests; no extra indexed array read | Shift, mask and popcount operands are needed for the answer anyway |
| Same file, `compute_answer:143–151` | `computed_` and `logical_requests_` checks | The overflow test's `offsets_[vertex]` is also needed for the prefix sum; `offsets_.back()` is also needed to allocate values. These are not distinct assertion-only array operands |
| Same file, constructor `109–115` | Extra vector-size metadata checks, scalar root/height bounds | Constructing depths, sizes and traversals remains required |
| `verifier/experimental_depth_queries.hpp:104–116` | Constructor graph-size/root checks; per-query scalar `n` bounds checks | `first_visit`, Euler depths, block masks, microtables, sparse-table rows and logarithm lookups all remain algorithmic accesses |
| `kkt/experimental_multigraph_contraction.hpp:49,128` | Edge-count limit test; successor-walk invariant check | Edge-vector size already feeds the loop bound. `super_node_id[vertex]` is already read by the terminating walk condition and component selection. **The minimum scan and both quotient-edge passes contain no assertions** |
| `kkt/kkt.cpp:377`, forest recovery | Per-returned-position range check uses vector-size metadata | The returned position and corresponding graph edge must still be read |
| `verifier/verifier_v2.cpp:545`, partition; `verifier/median_table.hpp:16` | Scalar forest-size/height checks | Forest size is used by the next branch; height determines the table size. No additional indexed array access |

The inactive ancestor-ID methods (`add_request` and `lookup`, compressed header lines 119 and 162) also assert `depth_[lower]`, but additionally **need** `depth_[upper]` to form the bit/rank. They are not the active depth-query benchmark path. The public simple Borůvka step has the same successor invariant as retained contraction; current KKT dispatches to retained contraction instead. Generic LCA contains no corresponding explicit assertions. The phase collector has one assertion on its active pointer per collector; that pointer is also saved for restoration. It is absent from uninstrumented builds.

For a completed active verifier call, let R be its number of non-loop endpoint requests (`verifier_queries`) and T its path-walk vertex visits. At the source level, gather/scatter evaluate **2R depth-array assertion operands**, scatter evaluates **R next-offset assertion operands**, and path walk evaluates **T next-offset assertion operands**. R is not the LCA count: one LCA is performed per query edge, including loops, while each non-loop contributes two endpoint requests. These are expression counts, not independent cache misses, emitted loads or byte-traffic measurements.

`computed_` is read only by assertions. `logical_requests_` is incremented per request and used by the assertion plus a diagnostic accessor, which the active production caller does not use. NDEBUG may therefore let optimization remove some supporting state updates as well as checks. No inspected production assertion has a required mutation as a side effect. The depth array itself remains required for tree traversal; this is not a proposal to remove it.

## A separate experiment, with correctness first

1. Finish and preserve the present campaign. Freeze a later isolated worktree at an explicitly selected accepted commit. Compare the **same packed implementation** at assertions-on and `-DNDEBUG`, with identical compiler, optimization, ISA, library, seeds, fixtures, timing boundary and ownership caps. Recompile all production and main translation units consistently: the prior “only kkt.o may differ” rule does not apply to this configuration ablation. If the packed/reference interaction is studied, predeclare all four policy × assertion-setting cells; never compare NDEBUG KKT with assertion-enabled competitors as though configurations matched.
2. Preserve external verification. The diagnostic and Google drivers use throwing `require` checks; `benchmark/mst_certificate.hpp` rejects failures with exceptions. They are independent of NDEBUG. Keep the certified oracle, exact result-ID comparison, input fingerprints, warmup checks and raw output retention outside the unchanged timed boundary (tuple conversion + solver + temporary input destruction). Keep the library archive fixed. Never move certification out of the experiment or drop failing inputs to obtain a fit.
3. **Before any performance run, pass valid-input NDEBUG correctness and ASan+UBSan gates.** Reuse the independent full-KKT/positional oracle and valid multigraph tests, with exact output identities and all 65 counters compared to the assertions-on build. Exercise the supported signed weights/ties, loops, disconnected/empty cases, IDs, depth/rank boundaries and retained-edge behavior already covered by the focused suites. Retain deliberately damaged-result checks to prove the external harness still rejects errors under NDEBUG. Sanitizers supplement, not replace, independent MSF correctness checks.
4. Prepare an explicit focused NDEBUG test profile. **The current `packed_minimum_test.cpp:27` and `depth_queries_test.cpp:24` intentionally reject NDEBUG at compile time.** Existing passing receipts cannot certify the new configuration. A separately reviewed test source/profile must call the actual NDEBUG inline helper bodies while keeping its throwing oracle checks active. Do not quietly remove the old guard, mix conflicting inline-header definitions across translation units, or count only assertions-on helper tests as coverage of NDEBUG. Invalid-input assertion/death expectations stay with the assertions-on profile; NDEBUG is tested only within the documented valid domain.
5. Archive source/flags, fresh object identities and disassembly after the gate. Check whether assertion failure paths and the identified depth/next-offset operands actually disappear; inspect required requested/offset/value operations too. This distinguishes assertion removal from unrelated code placement or optimization changes. Predeclare and retain the same complete screen, balanced process order, every warmup/trial and both clocks; phase/work builds remain separate from primary uninstrumented timing.
6. Report this as an **assertion-configuration effect**, including losses. Exact logical-work equality would not show equal instructions or equal memory accesses. A later full Google fit must use all declared sizes and N=n+m, with native clocks and library fits distinct. Even an improved finite-range N fit would not prove asymptotic complexity or establish that the present superlinear-looking curve was entirely caused by assertions.

No outcome, speedup size or model-selection change is predicted here.
