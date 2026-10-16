# Independent runner and correctness review

Source review completed before performance measurements. No native command was
launched by this reviewer. The immutable experiment runner, protocol and mock
test hashes reviewed were:

| File | SHA-256 |
|---|---|
| `run.py` | `f34d9d041764c3dca4c280d5066169b056d24cb90b628f8d691384ee204f6297` |
| `PROTOCOL.md` | `38cbb9650d2eb52c8ee4aaff7c5d612b3b67875f999b142980df71bbd1dacd0d` |
| `test_run.py` | `9b870ca17493aeec260b19e49a2d9899f9a6299a4c6b9dade92a3978cb0b1dd4` |
| `correctness.py` | `c48f8a932c59db1c320b29423b4b7740c6d36023ab2f2d00e043d40421f4adea` |

The old-depth control compiles only the KKT translation unit from the exact
parent source/header snapshot and links fresh reference objects elsewhere.
The other linked diagnostic translation units do not include the retained
contraction header, so the old and refactored inline wrapper definitions do
not coexist in that binary. Reference/packed object proofs permit precisely
`kkt.o` to differ. All policies retain depth queries and the existing optimized
configuration; packed dispatch is confined to KKT. Compile/link commands,
native ABI/stack, source inventory, receipts, hashes, raw row identities and
historical fixture fingerprints are checked on reload.

The screen retains all 24 declared inputs. The expanded schedule explicitly
crosses both graph seeds with both size orders: 66 graph identities, 132
positions, all eleven powers of two. Two-policy process order alternates and
the three-policy refactor control rotates. The screen still confounds graph
seed with size order. Expansion uses the declared implementation signal, not
selection of a preferred asymptotic label. No historical durations are pooled.

The correctness runner reuses exact native production objects, recompiles all
sanitizer objects with consistent instrumentation and flags, and verifies the
toolchain, SDK, stack, complete suite output, exact IDs/counters and focused
oracle results across policies/profiles. Leak detection is explicitly disabled.
All owned groups must be empty with known successful exits. The reviewed
revision caps each command by the remaining overall campaign time as well as
its individual deadline; this closes an initial source-only ceiling gap.

One prerequisite-loader limitation remains in the frozen experiment runner:
it compares the correctness gate's source map but does not independently
compare its recorded build path/hash or explicit no-running flag. Before
timing release, root must verify the gate's `build_record` and
`build_record_sha256` exactly match the selected build and
`native_process_may_still_be_running` is false. This check was requested after
the build source freeze; no frozen runner was edited. The actual generated
gate records all three fields. The source review is conditional on that
direct check and all execution gates passing.

`analyze.py` separately retains every row and warmup, validates the complete
matrix, reports both native clocks, distinguishes paired-ratio medians from
ratios of separate medians, and keeps every size/residual in independent
two-model fits. Expanded ascending/descending positions remain separate.
Phase deltas add exactly; optional matched work data normalizes minimum-scan
time by `contraction_edges`, the number of minimum-loop iterations. The
broader `contraction_edge_visits` counter also includes quotient passes and
is not used as the literal minimum-loop denominator. These fits are not actual
Google Benchmark output. Eight synthetic arithmetic/parser test groups passed
before timing; native observations remain a separate stage.
