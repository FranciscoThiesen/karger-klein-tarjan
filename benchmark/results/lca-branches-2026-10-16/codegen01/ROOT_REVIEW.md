# Root source and linked-code review

2026-10-16: PASS for diagnostic dispatch. This is not timing evidence.

The on-verifier query_depth body starts at object 0x7210. It compares block IDs at 0x728c: equality reaches the hook at 0x72ac with Branch=0 and level=-1. The unequal path compares bl+1 with br at 0x735c. Strict separation loads the existing log-table level and calls the hook at 0x7390 with Branch=2 and that level, before the two sparse-table reads. The remaining adjacent path calls at 0x7400 with Branch=1 and level=-1. These are mutually exclusive branches, preserving the three source predicates and the existing return values.

The actual on executable resolves these calls at 0x10000e280, 0x10000e364 and 0x10000e3d4 to the recorder query function at 0x10000ec64. Both Edge and tuple verifier paths call this query_depth implementation (object relocations 0x1af4 and 0x3cc4). This verifies linked dispatch, beyond symbol presence.

Construction is emitted at the end of precompute, after its existing loops: object 0x62a8 calls construction with the existing vertex count, Euler vector length and block count. The executable resolves it at 0x10000da00 to 0x10000ddc8. The wrapper does not fabricate construction/query totals.

The off verifier is the exact accepted packed-work verifier object and contains no recorder reference; the off executable contains no resolved construction/query hook calls. The common wrapper still creates and emits its zero recorder, as intended. Both native wrappers reuse exactly the accepted packed-work kkt.o, SHA256 b16f8ff9bb7a6aeae3efca891d8fb6f0f2d6a1175716953b337ed6cd054ba27e. No KKT solver object is recompiled for the native observer.

Wrapper main checks argc=6 and the literal repetition string 1, zeros the 12,288-byte fixed recorder, installs its thread-local pointer at 0x679c, invokes the unchanged driver at 0x67a8, and clears the pointer at 0x67ac before output. The exact driver snapshot runs one warmup and one measured solver call; certificates use their own oracle and not this private depth helper. The completed 40-execution correctness gate joins both raw calls to all 65 accepted work counters, verifies macro-off zeros, native/sanitizer sidecar identity, all three branch paths, four focused assertion/NDEBUG profiles and twelve expected negative exits. Thus the recorder scope is both solver calls, and its clocks cannot be compared with the uninstrumented timings.

All five disassemblies were collected serially by owned commands with exit zero, empty stderr and known-empty groups. Their receipts and exact artifact hashes are retained beside this note. No graph-family or complexity conclusion is drawn before the full counts matrix.
