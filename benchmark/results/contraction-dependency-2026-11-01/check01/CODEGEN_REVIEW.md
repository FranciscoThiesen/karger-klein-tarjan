# Emitted-kernel review before timing

Root inspected the native `otool -tvV` output in `children/native-disassembly.stdout` after both native and ASan/UBSan self-tests passed: 23 fixtures, 3 terminal cases, 325 kernel calls and 10 rejection cases each. Native binary SHA-256: `e8cbb2d43608b9d1b46546471adeffb4d5e36f7c3722d37d5c4ca40117e552f3`.

- `degree_pass`, entry `0x100011bbc`: the original scalar function retains two endpoint-indexed component loads at `0x100011be0` and `0x100011be8`, the crossing comparison, and the two ordered degree load/add/store sequences. It has no stack frame.
- `degree_tile8`, entry `0x10001170c`: all up-to-sixteen component loads and stores to the 64-byte temporary arrays precede the first degree update. The compiler expands both waves, retaining per-lane tail comparisons. It uses a **96-byte frame**, writes the gathered values to stack slots, reloads them for degree updates, and emits a stack-canary check. This is not a register-only or instruction-neutral intervention. Those costs remain in timing.
- `map_checksum`, entry `0x100011a40`: the main loop is compiler-unrolled over four edges, with eight component loads and eight partial checksum accumulators. The tail retains both component loads. It performs no degree updates or crossing tests. Thus the source's two sums become more independent machine accumulation chains; this arm is not a scalar-loop latency subtraction.
- `degree_predecoded`, entry `0x100011b60`: endpoints directly supply the component IDs, followed by the crossing comparison and two ordered degree load/add/store sequences. Argument `x2` (the component map) is never dereferenced. Both placement labels call this same entry. There is no stack frame.

The scans are observable and retained. Code generation confirms the intended access interventions, while also exposing scheduling, instruction and frame differences that prevent an additive attribution of elapsed time. No performance result is inferred from this inspection.
