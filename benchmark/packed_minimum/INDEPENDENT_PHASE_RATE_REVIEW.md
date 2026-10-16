# Independent phase-rate review

Source review and small arithmetic check only; no native execution or rendering.
The existing completed phase/work analyses remain unchanged.

`phase_rates.py` joins by family, n, graph seed, sampling seed, m, both input
fingerprints and N. It rejects duplicate/nonidentical work records, nonpositive
denominators, duplicate phase points and an incomplete four-size matrix. It
binds its source and both input analysis/table hashes. This is a derived table
over previously validated analyses, not a replacement for the strict raw
capture loaders.

An independent CSV calculation recomputed all 192 minimum/median/maximum
rates and all 96 endpoint comparisons, using the original `phase_times.csv`
and `work.csv`. All matched within relative tolerance 2e-15; every N also
equaled n+m. The check completed in 0.085 seconds with exit zero (tool chunk
`984603`). It did not import the rate-producing script.

Source inspection of `compute_heavy_marks` confirms one counted LCA invocation
per verifier query edge and two compressed-path requests/lookups for distinct
endpoints. These timing inputs have no loops. Thus `lca_queries` is a useful
edge denominator for gathering/scattering, but not a count of every internal
operation in either phase. Likewise `contraction_edges` is the literal minimum
scan iteration count but only a scale denominator for exclusive other
contraction, which mixes vertex/edge work, allocation and cleanup.

Packed 16,384-to-1,048,576 median-rate growth ranges across all six curves are:

| Phase | Minimum growth | Maximum growth |
|---|---:|---:|
| query_gather | 2.1670053618 | 2.5005780192 |
| contraction | 1.8912464913 | 2.0112296738 |
| mark_scatter | 1.7072155167 | 1.9813893918 |
| minimum_scan | 1.3943129544 | 1.7524845896 |

The artifact also retains every 1,024-point endpoint comparison; none is
discarded. These are exclusive diagnostic elapsed times. They cannot separate
hardware effects from changes in constant-bounded query paths or component
mixtures, and they are neither native CPU rates nor complexity fits.

Verdict: PASS for the stated descriptive calculation and qualified report
interpretation. No new timing, cache measurement or asymptotic conclusion.
