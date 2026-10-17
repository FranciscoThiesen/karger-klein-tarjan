# Stable-base independent raw arithmetic audit

This diagnostic ran on a busy host: the recorded pre-capture load averages were 161.3857 / 148.7104 / 117.3896 on 16 logical CPUs. Quietness was unverified. That sparse snapshot is not per-child host monitoring, and the comparisons below do not establish a quiet-host speedup.

PASS: the standalone standard-library auditor reconstructed all 144 raw calls (48 warmups and 96 measured calls), all 48 two-call cases, all 24 policy pairs, all 36 adjacent-size rows and all 24 endpoint rows. All 27,000 cells and all five complete CSV byte hashes match the strict analyzer. Warmups remain in the raw/call table but are excluded from measured comparisons. No experiment module, validator, native process, test or renderer was run by this audit.

The comparison is stable typed slot-base versus the current co-located vector-reference implementation, with the same logical work. It includes the changed constructor/reset emission; it is neither the earlier scalar-metadata comparison nor an isolated pointer-load measurement. All cases and losses remain in AUDIT.json and recomputed/.

Candidate/reference coherent two-call ratios are lower in 24/24 cases for instructions/N, 13/24 for cycles/instruction, 14/24 for cycles/N, and 8/24 for each of wall/N and CPU/N. There are no equal cases. The consistent instruction reduction therefore does not establish a broad execution-time improvement.

At n = 1,048,576 (G1 = 19000013, G2 = 19000043):

| Family | Seed | Order | I/N | C/I | C/N | Wall/N | CPU/N |
|---|---|---|---:|---:|---:|---:|---:|
| Hierarchy | G1 | BA | 0.993409 | 1.025461 | 1.018703 | 1.130536 | 1.130724 |
| Hierarchy | G2 | AB | 0.991009 | 1.113593 | 1.103581 | 1.085303 | 1.077037 |
| Shuffled | G1 | AB | 0.996517 | 0.960995 | 0.957647 | 0.955341 | 0.960841 |
| Shuffled | G2 | BA | 0.992529 | 0.821227 | 0.815092 | 0.865249 | 0.924801 |
| Random | G1 | BA | 0.992166 | 0.954717 | 0.947238 | 1.044431 | 1.040885 |
| Random | G2 | AB | 0.991676 | 0.951340 | 0.943421 | 1.008421 | 1.013898 |

The largest six cases span C/N ratios 0.815092–1.103581, wall/N 0.865249–1.130536 and CPU/N 0.924801–1.130724. Their instruction/N ratios are 0.991009–0.996517. Cycle and clock outcomes disagree in the two largest random cases: cycles decrease while both clocks increase. The audit retains raw P-subset counters, repeat observations and all normalized endpoint ratios; none establishes core placement, clock frequency, cache causality or a new asymptotic fit. The result does not justify adopting this change on performance grounds.

Provenance: [AUDIT.json](AUDIT.json) binds the complete raw inputs and all exact arithmetic. [ACTIVATION.json](ACTIVATION.json) preserves the reviewed dormant package and separately binds the final adapter/analyzer sources; [ACTIVATION.patch](ACTIVATION.patch) changes only the two completed-result digest literals. [EXECUTION.json](EXECUTION.json) records the successful standalone invocation and stream hashes. The original source-only package remains unchanged.

Capture SHA256: `5b983662796a66c3d2290bbcf0460e206fedbba2f7d2ca12663e336d8bfff7de`.
Analysis SHA256: `de676f3a7e3421fa41a04fbc190942ec47371bf99ace79248d6469176bdd3c58`.
Audit SHA256: `38c9b212373089f38ecde46578d841759b0df17a2f801125699f8c58d83874c1`.
Host snapshot SHA256: `87b34475f9e012b811f44f9385270828ad2857d8335aa72d8828fb4cff8b9a95`.
