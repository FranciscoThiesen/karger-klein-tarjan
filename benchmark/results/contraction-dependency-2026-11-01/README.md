# Contraction dependency experiment, November 1, 2026

Completed forward and reversed campaigns on a native Apple M3 Max: 18 inputs, 720 calls per campaign (144 warmups and 576 measured). Every call and loss is retained. These are first-contraction diagnostic loops, not full-solver timing or a new Google Benchmark complexity fit. The second campaign remains separate.

- [Protocol and source](../../contraction_dependency_replay/PROTOCOL.md).
- [Forward analysis](analysis-forward01/analysis.json) and [reverse analysis](analysis-reverse01/analysis.json), with coherent aggregates, individual calls and round comparisons alongside them.
- [Independent unpooled audit](audit-comparison01/NOTE.md).
- [Emitted-code review](check01/CODEGEN_REVIEW.md); native and ASan/UBSan checks passed.
- Forward and reverse plots are in `figures-forward01/` and `figures-reverse01/`; [PNG visual review](VISUAL_REVIEW.json) binds all four inspected images.
- [Explanation and interpretation limits](../../../docs/causal-scaling/DEPENDENCY_RESULTS.md).

Root launched the released recipes through the existing continuous-clock supervisor. Raw child stdout, stderr and receipts remain under `forward01/children/` and `reverse01/children/`. Acceptance checks clocks and process ownership; it does not certify host quietness, fixed frequency, affinity, or cache residency. Recipes bind native binaries and source hashes. Binaries reside in the ignored local `.build/` directory; rebuild from the recorded compiler commands before attempting a new run. New observations must use fresh output directories and stay distinct from these records.
