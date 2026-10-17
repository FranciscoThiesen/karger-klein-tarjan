# Actual execution status

The complete fixed-helper locality capture passed on 2026-10-16. It contains four fresh native processes, 480 original records, 120 warmups and 360 timed calls. The strict capture reload passed. No production source was changed.

- Final build: `.build/prefix-working-set/build03/build.json`; all 13 owned commands passed.
- Native and ASan/UBSan gate: `benchmark/results/prefix-working-set-2026-10-16/gate03/gate.json`; all four children and 32 checksum records passed. Gate timing is not performance evidence.
- Actual object/linked review: `codegen01/review.json` in the same result directory; root and independent reviews passed all eight checks.
- Complete timing capture: `capture01/capture.json`; all four children exited successfully and all declared rows passed.
- Original build metadata/logs are also archived in `build-metadata01`; binaries/objects are excluded from that archive.

Both earlier failed gates are retained. Gate01 stopped at a generic clock/checksum invariant. An error-message-only change made gate02 report the exact failure: checksum256 equalled expected256, wall_ns=0 and cpu_ns=1000. The tiny H2 fixture was increased from 256 to 65,536 queries; strict positive-duration and checksum checks remain unchanged. H10 and the full H22 timing declaration were not altered. Fresh build03 and gate03 passed. Both source changes and independent reviews are archived under provenance.

Reporting is complete: all eight arithmetic and three plotting test groups passed, strict analysis01 exported all raw records and exact tables, and figures01 rendered all three figures. Root reviewed all three original PNGs and recorded bound visual QA. The first reporting attempt exposed a reused mutable mock proof; the narrow fresh-copy fixture correction and failed attempt are retained. Production validation and measurements were unchanged. See docs/prefix-label-depth/GOOGLE_AND_LOCALITY.md for the joint interpretation and the diagnostic-to-solver scale limitation.
