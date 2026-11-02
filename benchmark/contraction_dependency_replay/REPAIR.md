# Mixed-auto declaration repair

Root native build01 failed at main.cpp:142: the single `const auto` declaration attempted to deduce both uint64_t/unsigned-long-long and size_t/unsigned-long types. The sanitizer compile was not attempted. The complete original thirteen-file package, including bindings and the original independent review, is preserved byte-for-byte under `../results/contraction-dependency-2026-11-01/build01/source-before-fix` relative to this file (canonical path recorded below).

The sole C++ change splits map_span and degree_bytes into separate declarations. Both expressions, all kernels, observation boundaries, oracles and schedules are unchanged. Current SOURCE_BINDINGS, HELD_RECIPE and PREPARATION are refreshed; the pending binary remains null. Original independent source-review files are historical and cover the preserved pre-fix source only. A distinct narrow repair review will bind the new bytes. No compiler, tests or benchmark were executed by the source author.

Snapshot: `/Users/random_person/Desktop/kkt-fused-boruvka-rounds/benchmark/results/contraction-dependency-2026-11-01/build01/source-before-fix`

Before main SHA256: `78a4c9a458ff0e3fa752d41cc6dcaf0f80c57df41f142c224009e2db99535fcc`

After main SHA256: `e83547517f2697687f59810f53b9dd081dfc2bde54e65c49b5bfa77a142b5db4`

Original manifest SHA256: `798e7a4821d473d2a74e956a1a403b075c0ee37900243b3ad5b738d0822df757`
