# Independent review of the LCA branch diagnostic

Reviewer: `/root/packed_implementation`, 2026-10-16. **PASS for all seven
CODEGEN_CHECKS.** This review read the five already collected object/linked
instruction listings, sources, build/link receipts and completed correctness
outputs. Only stdlib parsing/hashing and text inspection were performed; no
compiler, disassembler, test executable or benchmark was launched.

## Exact evidence

The five collection receipts have exit 0, validation pass, empty owned groups,
no potentially running native process, empty stderr, the exact recorded
artifact argument and `--disassemble --demangle --reloc`, and nonoverlapping
execution intervals. Their actual stdout hashes match their receipts, and
each input artifact's actual hash matches `collection.json`.

| Record | SHA-256 |
|---|---|
| diagnostic `build01/build.json` | `a8db555b39cfbc1db2c4e19c53161827dffb8183431bcd4bbfde22a40c49f957` |
| accepted packed `build01/build.json` | `f3b69c618be6a24ee25777a9b86786cabee3dfbb65ed3d377570d4f5b2b8fa7f` |
| `correctness01/correctness.json` | `0a874ad5ec551f4793a54845ec775501d7eac91522579b2682913aae2b4a194c` |
| `collection.json` | `3e52514870d3e6ac8f294be43017a7c1c54517b32adf599b79454d0e89e0c39c` |
| `on_verifier.stdout` | `ae8bcb148a70177e257ecab46bd077b312a8689bd59031e766d11b94fc414b44` |
| `off_verifier.stdout` | `82756b6b019a9a7d5b0000404cb979b2639acd18bca451f536b2eafbf4057937` |
| `wrapper.stdout` | `47d5a876816dd9cddf80103e79105826ee7670d09432a9387840e23d0b78b823` |
| `on_binary.stdout` | `b77c26563e4e9f58867840a4ad6e2d064c43938b7d48df2e64e30bd800370e1c` |
| `off_binary.stdout` | `c30a1734c50492f4c8f225ef815d8b705efb865a62b9e71b358f9db372d6bd4a` |

Addresses below are actual ARM64 instruction addresses, not inferred symbol
presence. Object relocations identify callees; linked listings establish that
those calls resolve to the intended implementations after linking.

## Seven checks

1. **same_block_hook.** In `on_verifier`, `query_depth` starts at `0x7210`.
   It loads the two first visits, orders them, divides by block size, then
   compares block IDs at `0x728c`. The unequal branch at `0x7290` bypasses the
   same-block path. Equality passes branch 0 in w3 and level -1 in w4, then
   calls the recorder at `0x72ac` before the existing in-block lookup. The
   linked equivalents are comparison `0x10000e260`, branch `0x10000e264`, and
   hook call `0x10000e280` to `0x10000ec64`. The path subsequently jumps to the
   common return, so it cannot also call the adjacent or middle hook.

2. **adjacent_block_hook.** After the two boundary-block minima, object
   `0x7358–0x7360` computes bl+1, compares it with br, and branches on >= to
   `0x73e8`. Since this path already established bl != br with ordered Euler
   positions, this is the adjacent case. It sets w3=1/w4=-1 and calls at
   `0x7400`, then returns the saved boundary minimum. Linked comparison/branch
   are `0x10000e32c–0x10000e334`, and the hook call is `0x10000e3d4`.

3. **middle_block_hook.** The strict bl+1 < br fallthrough calculates
   br-bl-1 at object `0x7368–0x736c`, loads the original log-table depth at
   `0x7374`, passes that same value in x4 and branch 2 in w3, and calls at
   `0x7390`. The existing two sparse-table reads then use that saved depth.
   Linked load/call addresses are `0x10000e348`/`0x10000e364`. The actual recorder
   body at object `0x7c90` checks context, domain and overflow, selects the
   vertex-size bucket, increments branch-indexed counts and weighted fields
   at offsets 0x20/0x38/0x50/0x68, and increments the level histogram at offset
   0x80 only when branch==2 (`0x7dac–0x7dcc`). Thus the argument is consumed,
   not merely passed to a dead or unrelated function. The two verifier gather
   call sites at object `0x1af4` and `0x3cc4` relocate to this query routine;
   linked calls `0x100009a4c` and `0x10000bc1c` resolve to `0x10000e1e4`.

4. **construction_hook.** `precompute`'s normal completion converges after
   the micro-table loops at object `0x6298`. The loop-exit check reloads the
   member block count into x2 at `0x6128`; the call passes n from `[x19]` and
   Euler length from `(end-begin)>>2`, then calls construction at `0x62a8`.
   Its only normal return is `0x62c8`. Linked hook/return are
   `0x10000da00`/`0x10000da20`. The construction body at `0x10000ddc8` checks
   the active recorder and positive Euler size, gets the vertex bucket,
   adds builds/n/Euler to offsets 0/8/16, computes the unchanged rectangular
   sparse allocation count B*(floor(log2(B))+1), and adds it at offset 24
   with overflow checks. It records completed constructions once each.

5. **observer_off_has_no_solver_hooks.** The off verifier is the exact accepted
   packed-work verifier object. Its actual `query_depth` body at `0x6f20`
   increments only the existing work counter, retains the same/adjacent/middle
   arithmetic, and returns at `0x6fdc` or `0x7080` without a recorder call.
   Its precompute normal return is `0x62b4`, also without the construction
   hook. The entire off object contains no diagnostic relocation or symbol.
   The linked off query at `0x10000e744` retains those hook-free paths and the
   two gather calls resolve to it, at `0x10000a29c`/`0x10000c46c`. The linked
   off binary has no diagnostic query/construction body; its wrapper still
   establishes and prints the deliberately zero recorder. All 1,536 counters
   were independently checked zero in every native/sanitizer off smoke.

6. **accepted_packed_kkt_reused.** Both native link receipts pass the identical
   accepted `.build/packed-minimum/build01/packed-work/kkt.o`, without another
   KKT object. Its actual SHA-256 is
   `b16f8ff9bb7a6aeae3efca891d8fb6f0f2d6a1175716953b337ed6cd054ba27e`, equal to
   the accepted build inventory. Linked on KKT internal calls at
   `0x100011114` and `0x100011150` both reach the packed helper `0x100011a54`;
   off calls `0x100011314`/`0x100011350` reach `0x100011c54`. The on minimum
   loop at `0x100011b54–0x100011b98` actually forms the signed-cost-xor key,
   combines its high word with the edge position, and performs unsigned
   comparisons and eight-byte per-vertex loads/stores. This is the accepted
   packed algorithm, not an accidentally substituted reference contraction.

7. **two_solver_calls_in_scope.** Wrapper object `main` validates argc=6 and
   the exact string "1", zeros 12,288 bytes, checks inactive TLS, stores the
   recorder pointer at `0x679c`, calls the unchanged driver at `0x67a8`, and
   restores null at `0x67ac` before success-only output. Its exception path
   also restores null at `0x68b8`. Linked on store/call/restore are
   `0x100019264/0x100019270/0x100019274`, with exception restore
   `0x100019380`; off equivalents are 0x200 higher. This TLS descriptor is
   the same diagnostic descriptor used by the actual hook bodies. Inside
   the linked on driver, `0x10001312c` initializes rep=0; `0x100013150–168`
   increments and exits only for rep>reps; `0x1000131e8` is the single KKT
   call site in that loop. With the wrapper's reps=1 contract, exactly the
   warmup and one measured call execute within the recorder scope. Off has
   the corresponding call at `0x1000133e8`. The independent Kruskal/certificate
   setup remains outside that loop and does not call private depth LCA.

## Output reconciliation

I independently parsed all 24 existing positive wrapper stdout files, rather
than relying on the gate's pass flags. Every file has the two validated raw
rows (rep 0 warmup, rep 1 measured) and one sidecar. All 65 work fields and both
fingerprints agree across those rows, on/off, and native/sanitizer for each
input; same-policy sidecars match native versus sanitizer exactly. Every
construction total equals the sum of both raw rows' LCA fields, all three
branch counts sum to both rows' `lca_queries`, and middle histograms sum to
middle counts. The six n=1024 native-on aggregates are:

| Family | Graph seed | Same | Adjacent | Middle | Builds | Vertices | Euler entries | Sparse cells |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| leaf_hierarchy4 | 19000013 | 410 | 1780 | 68108 | 12 | 462 | 912 | 1678 |
| leaf_shuffled4 | 19000013 | 456 | 2178 | 60832 | 4 | 174 | 344 | 702 |
| gnm_random | 19000013 | 258 | 1232 | 31424 | 6 | 160 | 314 | 660 |
| leaf_hierarchy4 | 19000043 | 384 | 3080 | 69098 | 12 | 486 | 960 | 1728 |
| leaf_shuffled4 | 19000043 | 460 | 1778 | 64864 | 6 | 206 | 406 | 968 |
| gnm_random | 19000043 | 376 | 1410 | 28322 | 2 | 116 | 230 | 468 |

The archived four focused runs also report identical coverage: 300 trees,
740,040 pairs per policy, 42 rejection cases, levels mask 511, and all three
branches. These are diagnostic counts, not timing measurements: hooks add
calls, checked arithmetic and logarithmic diagnostic loops. This review
supports the counts-only capture gate and makes no performance/causal claim.
