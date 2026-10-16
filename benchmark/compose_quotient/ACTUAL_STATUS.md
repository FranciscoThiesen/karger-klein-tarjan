# Composed-map execution status

This experiment is installed in `/Users/random_person/Desktop/kkt-compose-quotient`,
starting at accepted packed-minimum commit
`4f5773081e427f98aca41fb094c9e7800ecb288f`.
The prospective wording in the frozen PROTOCOL.md and ANALYSIS.md records the
preparation state; this separate note records actual execution without changing
the source inventory bound to the build and correctness evidence.

Completed on 2026-10-16:

- Runner, correctness-validator and analyzer tests: 9, 8 and 10 groups passed.
- Build01: all 64 owned compile/link commands passed for eight native variants.
- Codegen01: all three disassemblies and independent review passed. The candidate
  contains the vertex-map composition pass and removes the two secondary map
  loads from the output-edge loop. The packed minimum scan is unchanged.
- Correctness01: 106 owned commands, including 14 native test executions, passed.
  Every focused configuration reports 13,011 graph cases, 96,060 kernel calls,
  784 key pairs, 16,010 composition calls and 77,166 composed vertices. Native
  and ASan/UBSan full-solver comparisons also pass; the 64 unchanged work
  counters match and the additional vertex visits satisfy their declared bound.
- Smoke01: nine children and 18 raw rows passed capture and strict reload.

- Work01: 72 children and 144 raw rows passed capture, strict reload and
  analysis. All 64 unchanged counters match across policies; the declared
  additional vertex visits satisfy the bound on all 24 inputs.
- Timing01: 48 children and 192 raw rows passed capture, strict reload and
  analysis. Of 24 case medians, 17 improve on each clock. At 1,048,576
  vertices, five of six improve by approximately 2–5%; the remaining random
  graph case regresses approximately 1%. All seven losing cases remain.

- Phase01: 48 children and 192 raw rows passed capture, strict reload and
  analysis. Other contraction work decreases on all six largest cases;
  the random G2 total still regresses when other phase differences are included.
- Control01: 18 children and 72 raw rows passed capture, strict reload and
  analysis. At 1M vertices, all three G1 case medians improve against both the
  fresh reference and the unchanged packed parent on both clocks. All three
  small cases lose against the old parent. The old/fresh comparison also moves,
  so this supports a modest, workload-specific gain rather than a universal one.
- Current plot tests: three groups passed; four figures rendered and visually
  reviewed. Build metadata and source copies are archived separately from native
  products; the archive does not replace strict original-build validation.

The candidate is retained as an opt-in large-instance experimental baseline;
the default configuration is unchanged. All native jobs were owned and serial.
No Google Benchmark expansion is included in this screen, and the four-size
custom fits must not be presented as new Google Benchmark results.
