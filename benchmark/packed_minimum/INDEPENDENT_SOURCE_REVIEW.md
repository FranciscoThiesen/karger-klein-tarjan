# Independent packed-minimum source review

PASS for the supported input contract, source review only. Reviewed the live
two-file production diff, the exact preserved old header, the independent
focused test, and the previous scaling source audit. This review ran no native
build, test, solver, or timing campaign.

The signed-cost sign-bit bias is monotone over the complete 32-bit signed
range. The low word orders input positions, preserving the first edge on an
equal-cost tie. Widening precedes the shift. At most `INT_MAX` records means
the largest valid position is `INT_MAX-1`; an `INT_MAX` weight therefore cannot
collide with `UINT64_MAX`. Absence is decoded before narrowing. The new size
assertion precedes narrowing in the packed specialization. These are valid-input
claims, not additional guarantees for malformed vertices or huge vectors.

Both template policies and helper definitions are identical across translation
units. The experiment macro changes only the two KKT call sites. The shared
wrapper remains the false policy, keeping the retained-B comparator independent.
Work/phase macros must still be consistent across linked objects, as before.
The false specialization retains the old strict-cost comparison. Component
walks, selected-ID order, quotient order, metadata and random consumption are
unchanged. Equality of all 65 logical counters is expected, while the minimum
array grows from 4n to 8n bytes; equal `initialized_slots` does not mean equal
allocated bytes.

The focused test compares old bytes, the false wrapper, explicit false and
explicit true policies against an independent per-vertex argmin plus BFS
quotient oracle. It covers complete signed extremes, sentinel separation,
reversed/rotated order, parallel records, ties, isolates, metadata, input
immutability and consecutive quotient rounds. Its declared 12,999 initial
graphs and 784 key-order comparisons are arithmetically consistent. Helper-only
loop/repeated-ID cases do not expand the full solver's input contract.

Required execution evidence remains: native and sanitizer gates; full-solver
MSF/counter replay; actual packed dispatch and eliminated old-cost gather in
emitted code; identical common-object provenance; and a fresh unchanged-depth
control to detect refactor-induced reference slowdown. Output equivalence
cannot itself distinguish the two intentionally equivalent policies.

| Reviewed live file | SHA-256 |
|---|---|
| `kkt/experimental_multigraph_contraction.hpp` | `67848070e9732aeedea6a437c3a8023897245432db06b9d1032c4766a41911bb` |
| `kkt/kkt.cpp` | `5ee519e26876ba11cf07d13d114854a884f191a801e9d34329d4008f15b57a85` |
| `benchmark/packed_minimum/packed_minimum_test.cpp` | `58f16db42cd26ce2aae15b57dac3cf57dce0ac0d720c5cc5731572239f7840b0` |
| `benchmark/packed_minimum/before/kkt/experimental_multigraph_contraction.hpp` | `2ccec9a8c64ecc2272e7ba05d3aad0fe2741f1d7a7129520eced902b5f603d0f` |
