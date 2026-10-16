# Packed per-vertex minimum experiment

Prepared on `codex/kkt-packed-minimum` from `b97eece086351554d3824dbc6d679f32d692b2dc`.
This document records source inspection and application only; compilation,
correctness, generated-code inspection and performance validation are separate
gates. No result is implied by the fixture counts below.

## Intervention

The retained-parallel contraction helper now has two template policies. The
reference stores an edge position per vertex and gathers the previous edge's
cost before comparing a new edge. The packed policy stores the cost and position
in one `uint64_t`, removing that dependent previous-cost gather from the minimum
scan. It still reads endpoint-indexed minimum state and later fetches selected
edge endpoints during component construction.

Only the two retained-contraction calls in `kkt.cpp` select the packed policy,
under `KKT_EXPERIMENT_PACKED_MINIMUM`. That flag requires
`KKT_EXPERIMENT_RETAIN_PARALLEL`. The shared `retain_parallel_step` wrapper
permanently calls the false policy, including for the retained-B comparator.
The public deduplicating step is unchanged. Every translation unit sees the same
header definitions; dispatch is in the KKT translation unit. Existing work and
phase flags must remain consistent across all objects of each linked profile.

Both compared KKT policies must enable the existing depth-query path. A fresh
reference and an unchanged-depth control are needed to detect any speed change
introduced by the template refactor itself. Source equivalence alone does not
establish equal code generation or speed.

## Correctness argument

For signed 32-bit costs and input positions in `[0, INT_MAX)`, the packed key is

```text
((uint64_t(uint32_t(cost) XOR 0x80000000)) << 32) OR uint32_t(position)
```

The sign-bit bias maps signed cost order monotonically to unsigned order. The
low word orders equal costs by input position. The scan visits positions in
ascending order, so this chooses exactly the first equal-cost edge selected by
the old strict-cost comparison. Widening precedes the shift. `UINT64_MAX` marks
absence and cannot equal a valid key: the maximum valid position is
`INT_MAX - 1`, even for an `INT_MAX` cost. Absence is checked before converting
the low word back to `int`. The packed path asserts the edge count is at most
`INT_MAX` before narrowing it. This retains the implementation's supported
index range; it does not add an arbitrary-size graph guarantee.

Consequently the selected position for each vertex is identical. Selection
order, successor walks, component numbering, stable quotient record order and
external-ID metadata are otherwise unchanged. No random draw is added, so
identical contraction results preserve later random sampling trajectories
inductively. End-to-end replay remains a required runtime check.

The minimum array grows from **4n to 8n bytes** on the tested ABI. Its logical
`initialized_slots` count stays n; that counter does not measure bytes. All 65
logical work counters are expected to match, while allocation bytes and timing
can differ. The larger state can itself hurt locality, so a performance win is
not assumed.

## Independent focused oracle

`packed_minimum_test.cpp` compares four kernels: the exact original helper,
the new public wrapper, the explicit false policy and the packed policy. Its
independent oracle scans all edges per vertex using lexicographic `(cost,
position)` minima, constructs components by adjacency/BFS, and emits a stable
quotient. It checks selected-ID order, every `Edge` field and order, vertex
count, legacy metadata, input immutability and all 65 work fields through
consecutive quotient rounds.

The declared matrix contains 12,999 initial graphs: fixed boundary fixtures,
all absent/−1/0/+1 edge assignments on four vertices plus an isolate, and seeded
small multigraphs, each in three input orders. It includes 784 pairwise key-order
comparisons spanning signed extremes and large valid positions without an
enormous allocation. Loops and repeated external IDs are helper-compatibility
fixtures only; they do not enlarge the full solver contract.

The original header is preserved byte-for-byte in
`before/kkt/experimental_multigraph_contraction.hpp`. Only the test namespace
is renamed through a macro, after resetting the header guard. Compile with both
`-I ROOT` and `-I ROOT/kkt`; the latter also resolves the frozen header's original
relative includes. Run the helper test with work counters and assertions, with
and without the packed feature macro, and with native and ASan/UBSan profiles.
The full solver still needs independent MSF validation and work/RNG replay.

## Source SHA-256 inventory

The production files exactly match the independently reviewed preparation;
only the copied test's stale preparation wording was changed. The original
`kkt.cpp` hash was
`090fe210c83da14cc2a64d484cbd0d5f7caa756e6cfa54d026c43f758c20d628`.

| Path | SHA-256 |
|---|---|
| `kkt/experimental_multigraph_contraction.hpp` | `67848070e9732aeedea6a437c3a8023897245432db06b9d1032c4766a41911bb` |
| `kkt/kkt.cpp` | `5ee519e26876ba11cf07d13d114854a884f191a801e9d34329d4008f15b57a85` |
| `benchmark/packed_minimum/packed_minimum_test.cpp` | `58f16db42cd26ce2aae15b57dac3cf57dce0ac0d720c5cc5731572239f7840b0` |
| `benchmark/packed_minimum/before/kkt/experimental_multigraph_contraction.hpp` | `2ccec9a8c64ecc2272e7ba05d3aad0fe2741f1d7a7129520eced902b5f603d0f` |
