# Actual main boundary and object review

PASS for the narrow requested observation. Both actual main-object and linked-image disassemblies were read; no diagnostic was executed. Commands, target/output hashes and the exact source/build bindings are preserved in `commands.json` and `REVIEW.json`.

All eight reused `prefix-reference` objects match both the new build record and the original accepted-prefix build byte hashes: Borůvka, Kruskal, Prim, LCA, union-find, graph utilities, verifier and KKT. The new main object is `836cc9c0…`; linked image is `7cdc9633…`. This verifies reuse, not whole-image instruction identity.

The object relocations establish the call identities; corresponding linked instructions show this order:

| Action | Main-object offset | Linked call |
|---|---:|---:|
| Before V6 snapshot | 0x66c | 0x100012eb4 |
| UTC / process CPU start | 0x680 / 0x6a4 | 0x100012ec8 / 0x100012eec |
| Steady-clock start | 0x6b4 | 0x100012efc |
| Input construction | 0x6c8 | 0x100012f10 |
| KKT with sampler 3001 | 0x6d8 | 0x100012f20 |
| Input vector delete, when present | 0x6e8 | 0x100012f30 |
| Steady-clock end | 0x6ec | 0x100012f34 |
| Process CPU / UTC end | 0x704 / 0x724 | 0x100012f4c / 0x100012f6c |
| After V6 snapshot | 0x740 | 0x100012f88 |

`read(int)` receives the cached self PID. Its linked `mov w1,#6` at `0x100018930` precedes the API call at `0x100018934`, confirmed by the object's `_proc_pid_rusage` relocation. Raw counter copying and API/clock return checks remain in the observer. The `CLOCK_MONOTONIC_RAW` API brackets surround that call. `pair_valid` and positive instruction/cycle comparisons occur after the second snapshot. Result equality is called at `0x100013030`; first output begins at `0x10001306c`. The original independent reference/certificate remains before the repeated region, as established in the source review.

No observer API call moved into the original clock interval. Some pure duration arithmetic is delayed until after the second snapshot; the actual clock-read boundaries remain in the declared order. Thus source preservation is not a claim about every wrapper instruction's position or identical main register allocation. The counter envelope remains wider than the original clocks. This review establishes neither quiet-host conditions nor a performance result, exact overhead subtraction, cache cause or hardware-counter freshness guarantee.
