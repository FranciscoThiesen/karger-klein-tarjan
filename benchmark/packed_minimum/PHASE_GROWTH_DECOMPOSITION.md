# Descriptive work/rate decomposition

Prepared during Google capture; execution belongs to root. The standalone
stdlib script imports no experiment runner and launches no subprocess. It
reads only the completed phase analysis's `analysis.json`, `all_raw_rows.json`,
`phase_times.csv` and the completed work analysis's `analysis.json`, `work.csv`.
It checks those selected output hashes, all input fingerprints, the complete
declared matrix and equal work across policies/repetitions. It does not repeat
the full build/receipt hash sweep or replace the original strict capture check.

For each exclusive phase, let w=events/N and r=mean phase ns/events. Its mean
time per N is exactly wr. Between two endpoints, the symmetric identity is

```text
change = (w1-w0)*(r0+r1)/2 + (r1-r0)*(w0+w1)/2.
```

This splits the interaction equally, without privileging either endpoint.
It is an algebraic decomposition, not causal attribution. The rate term
includes changing internal operation mix, allocation and memory behavior as
well as cost per instruction. For exclusive other contraction, edge count is
only a scale variable for a mixed phase; calling that factor “all work” would
be incorrect. Gathering/scattering also combine several operations per edge.

The four decomposed phases are minimum_scan/contraction, normalized by
contraction_edges, and query_gather/mark_scatter, normalized by lca_queries.
Each remaining phase, including outside_collector, is retained separately.
Total elapsed mean change is checked exactly as the sum of every contribution.
No uninstrumented CPU time is used or attributed.

Means are reconstructed as exact fractions from original integer nanoseconds,
then checked against the exported CSV means. Medians are not additive and are
not used in the decomposition. Outputs retain decimal values plus exact
rational strings. Signed contributions and shares are never clipped; shares
are undefined when total change is zero.

The primary endpoints are 16,384 and 1,048,576 vertices. All four screen sizes
remain in points.csv, and the 1,024-to-1,048,576 sensitivity comparison is also
exported, preserving the smallest calls. Both policies and all six family/seed
curves remain separate. Expected output: 1,056 phase points, 96 four-phase
splits, 408 individual remaining-phase deltas and 24 total summaries.

Root can first execute the four synthetic test groups, then run:

```sh
python3 -B benchmark/packed_minimum/test_decompose_phase_growth.py
python3 -B benchmark/packed_minimum/decompose_phase_growth.py \
  --phase benchmark/results/packed-minimum-2026-10-16/phase-analysis01 \
  --work benchmark/results/packed-minimum-2026-10-16/work-analysis01 \
  --output benchmark/results/packed-minimum-2026-10-16/phase-decomposition01
```

Synthetic checks exercise rational interaction/reversal, the complete matrix,
negative changes, undefined zero-change shares, additivity, identity, count and
export corruption. They have not been run by the author while Google measures.

## Completed checks

The completed phase-decomposition01 output passed independent raw arithmetic. After Google timing ended, all four synthetic test groups passed in quiet-tests01. The two-panel figures-decomposition01 rendering passed exact input joins and root visual review.
