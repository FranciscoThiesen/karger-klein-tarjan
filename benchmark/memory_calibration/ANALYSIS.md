# Completed-data analysis

`analyze.py` uses only the Python standard library and launches no child. It requires the complete continuous-guard campaign, its exact released 30-command recipe, all pinned source/native/owner hashes, and all 90 retained child output files. It verifies guard acceptance and continuous sample joins, 300-second child and 7,200-second campaign limits, owned exits, sampled RSS, stdout/stderr digests, native geometry, metadata and call chronology, full-cycle checksum formulas, oracle/fingerprint/terminal consistency, V6 PID identity, snapshots, raw deltas, timebase and P-subset bounds. The original raw files remain unchanged.

```sh
/usr/local/opt/python@3.14/bin/python3.14 /Users/random_person/Desktop/kkt-fused-boruvka-rounds/benchmark/memory_calibration/analyze.py --capture /Users/random_person/Desktop/kkt-fused-boruvka-rounds/benchmark/results/causal-scaling-2026-10-24/memory01 --output /ABSOLUTE/FRESH/analysis-output
```

Outputs are `calls.csv` (all 600 calls, including 120 warmups), `aggregates.csv` (120 seed/size/kernel groups), `metadata.json` (all 30 child metadata rows) and `analysis.json` (validation/counts/input and output hashes). No partial-campaign analysis is accepted. Native permutation and terminal-head oracles run in the executable; this analyzer independently checks the known full-cycle checksum and output invariants, without regenerating every permutation.

Each aggregate uses exactly four measured rounds in the same process. Seeds are never pooled. Instructions/load and cycles/load use sums over the same calls; cycles/instruction is `sumC/sumI`, preserving the exact multiplicative identity. CPU/wall/load, P instruction/cycle/time shares and system-time share also use coherent totals. Every derived field includes an exact Fraction string and a floating display value. Per-call minima/maxima and the number of defined calls accompany each aggregate metric. Undefined zero-denominator shares stay empty rather than removing calls.

V6 does not provide a user-versus-kernel split of instruction/cycle counts here. `system_time_share` is a ratio of raw task time ticks. `cycles_per_cpu_ns` and `cycles_per_task_ns` are counted ratios across their respective timing envelopes, not direct physical-frequency measurements. `task_minus_cpu_ns` exposes the wider V6 boundary. Small CPU/wall differences can have either sign because their brackets differ. No fit, confidence interval, independent-replicate claim, or cache-level attribution is computed.

The first completed analysis is [memory-analysis01](../results/causal-scaling-2026-10-24/memory-analysis01/analysis.json): 30 children, 600 calls, 120 warmups, 480 measured calls and 120 aggregates. Source author executed only this completed-data stdlib analysis; root owns all actual native evidence.
