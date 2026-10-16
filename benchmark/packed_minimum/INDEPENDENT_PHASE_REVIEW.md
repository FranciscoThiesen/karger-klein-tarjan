# Independent review of the completed phase screen

**Arithmetic PASS, 2026-10-16.** Recomputed all 1,056 phase summaries, 528
phase differences and 48 minimum-scan event-normalized summaries from the
retained `phase-analysis01/all_raw_rows.json` values without calling the
analyzer. Verified exact phase additivity for all 192 raw calls and all 24
input delta decompositions. Joined every event-normalized row to the separate
matched work raw records by complete input identity; the denominator equals
`contraction_edges` on all six policy/repetition work records for each input.
No native jobs or rendering were performed for this review.

## Findings

- Median minimum-scan time improves on all 24 inputs. At 1M vertices,
  packed/reference median ratios range from 0.2044 to 0.2519, a 74.8–79.6%
  reduction in measured time per actual minimum-loop edge.
- Packed scan time per edge is still size-dependent: between 16K and 1M
  vertices it grows 1.39–1.75 times across the six curves. This interval is
  descriptive only; no size is removed from the fit or exported data.
- Using additive mean wall times, the minimum-scan saving accounts for
  86.6–106.2% of total diagnostic saving. The above-100% case reflects losses
  elsewhere, particularly hierarchy G2 query gathering (+0.862 ns/N).
  Shuffled G2 query gathering also regresses (+0.236 ns/N), as does random G1
  mark scattering (+0.067 ns/N). All individual phase differences remain.
- At the largest size, packed query gathering takes 24.1–31.1% of elapsed
  diagnostic time, exclusive contraction 27.2–30.6%, and mark scattering
  13.4–15.7%. Together they account for 68–74%. Minimum scanning now takes
  6.7–9.0%, limiting the gain from any further scan-only improvement.

## Interpretation

The result supports the intended mechanism at phase granularity: nearly all
the measured wall-time reduction appears in the deliberately changed scan,
with identical counted work. The representation also changes state width,
comparison widths and branch behavior; no unique cache/latency cause is
identified. Diagnostic wall-time differences cannot be added to native CPU
times or treated as uninstrumented phase measurements.

The `contraction` phase is exclusive of `minimum_scan`; it includes allocation,
component walks, quotient passes and cleanup. Query gathering includes both
ancestor lookup and compressed-request registration, so its large share does
not identify LCA layout alone as the bottleneck. Mark scattering includes the
two compressed path lookups plus the heavy-edge decision. The next candidate
should target one of these costs or their working set, with another exact
work/correctness gate. The unapplied split-minimum candidate has a smaller
remaining ceiling than before the packed intervention.

This phase result meets the targeted-phase part of the expansion criterion.
It does not resolve the separate shuffled old-source/reference regression;
that requires the predeclared balanced replication before expansion release.
