# Independent larger-prefix arithmetic audit

PASS: 54 complete children / 216 raw calls, including 108 uninstrumented timed calls per clock. All 14,490 exported CSV cells independently match the raw records: 72 case/clock summaries, 48 adjacent intervals, 24 endpoints, and 1,170 work-counter cells. Three timed calls determine each process median; warmups and work-profile clocks are excluded.

Configuration: selected opt-in experimental prefix baseline `031062b944b6d060b7549f2d1a0925c8343e5d20`, assertions enabled, sampling seed 3001. Here 1M/2M/4M denote 2^20/2^21/2^22 vertices and N=n+m (33n for hierarchy/shuffled weights, 17n for random). These are fresh three-size native measurements, not Google Benchmark model fits or a comparison with another MST algorithm.

All 24 endpoint and 48 adjacent T/N ratios exceed one. Wall and CPU agree on direction for every interval. Across the twelve curves, 1M→4M T/N rises 25.46–100.09% (wall) and 25.44–99.87% (CPU); adjacent rises span 5.92–86.31% (wall) and 6.20–87.12% (CPU).

| Family | Seed | Order | 1M→2M wall / CPU | 2M→4M wall / CPU | 1M→4M wall / CPU |
|---|---|---|---:|---:|---:|
| Hierarchy | G1 | ascending | 1.119512 / 1.117312 | 1.275070 / 1.274864 | 1.427456 / 1.424420 |
| Hierarchy | G1 | descending | 1.164405 / 1.164785 | 1.208406 / 1.208511 | 1.407074 / 1.407655 |
| Hierarchy | G2 | ascending | 1.073951 / 1.068145 | 1.863145 / 1.871220 | 2.000926 / 1.998735 |
| Hierarchy | G2 | descending | 1.146700 / 1.138765 | 1.219901 / 1.232583 | 1.398860 / 1.403622 |
| Shuffled weights | G1 | ascending | 1.136472 / 1.123545 | 1.103956 / 1.116488 | 1.254616 / 1.254425 |
| Shuffled weights | G1 | descending | 1.110392 / 1.108161 | 1.288517 / 1.287137 | 1.430759 / 1.426355 |
| Shuffled weights | G2 | ascending | 1.059187 / 1.061995 | 1.473168 / 1.467554 | 1.560359 / 1.558535 |
| Shuffled weights | G2 | descending | 1.110159 / 1.104880 | 1.336816 / 1.331691 | 1.484079 / 1.471359 |
| Random | G1 | ascending | 1.079768 / 1.074247 | 1.175570 / 1.183134 | 1.269344 / 1.270978 |
| Random | G1 | descending | 1.101766 / 1.102057 | 1.285602 / 1.274107 | 1.416432 / 1.404139 |
| Random | G2 | ascending | 1.120626 / 1.116309 | 1.390935 / 1.384527 | 1.558718 / 1.545560 |
| Random | G2 | descending | 1.124975 / 1.120224 | 1.238718 / 1.229859 | 1.393527 / 1.377717 |

The largest order difference is hierarchy G2 at 4M: the ascending process median is 1.442403× the descending wall median and 1.434432× its CPU median. Across all six inputs, ascending/descending medians range from 0.965074–1.025563 at 1M, 0.927865–1.042897 at 2M, and 0.893518–1.442403 at 4M on the wall clock; CPU ranges are 0.966058–1.022685, 0.926684–1.033859, and 0.896790–1.434432. Identical input fingerprints do not make these separate process executions equivalent host states. Both clocks rise together, but their magnitudes differ; exact ratios remain in the tables.

Work quantities below are their 1M→4M normalized ratios. All 65 counters plus the work proxy, all three size intervals, zero-denominator cases and exact rational differences are preserved in `work-growth-exact.csv`; some registry fields are maxima or witnesses, so that table is not an instruction census.

| Family | Seed | Proxy/N | Contraction edge visits/N | LCA queries/N | LCA scans/N | Initialized slots/N |
|---|---|---:|---:|---:|---:|---:|
| Hierarchy | G1 | 1.00081603 | 1.00017153 | 1.00060258 | 0.99629900 | 1.00171288 |
| Hierarchy | G2 | 1.00067819 | 1.00027713 | 1.00062323 | 0.99582459 | 1.00124802 |
| Shuffled weights | G1 | 1.00029089 | 1.00018255 | 1.00054679 | 0.99715423 | 1.00013991 |
| Shuffled weights | G2 | 1.00318752 | 1.00039336 | 1.00141747 | 0.99501969 | 1.00662309 |
| Random | G1 | 1.00155705 | 1.00091533 | 1.00231351 | 0.99499013 | 1.00209739 |
| Random | G2 | 1.00114236 | 1.00047319 | 1.00175174 | 0.99436390 | 1.00166621 |

The work proxy/N increases only 0.0291–0.3188%, and contraction edge visits/N increases 0.0172–0.0915%; LCA queries/N increases 0.0547–0.2314%. LCA block-scan visits/N decreases 0.2846–0.5636%. Thus the counted operation-volume changes are much smaller than the observed elapsed-time growth. This does not identify the cost of each operation, count every machine instruction, or establish a hardware cause.

Host quietness was not established. Root reported load averages 11.36/16.91/38.06 at 04:08 and 11.73/16.17/36.47 at 04:09, with OS daemons and other Python work present. These are contextual observations supplied by root, not a reconstruction of host state at each sample. The data support describing this capture, while the process/order variation prevents treating its larger ratios as clean isolated scaling or attributing them to caches, scheduling, or a source-level log factor. No crossover or asymptotic/model classification is asserted.

Audit provenance: the first invocation rejected the `/tmp` spelling at its canonical-path preflight before reading capture data or creating output. The unchanged script then passed with `/private/tmp` spelling (same physical output location). Native/resource/source validation was performed by the completed root pipeline; this independent pass uses only standard-library reads and arithmetic. No runner imports, solver executions, tests, rendering, or partial captures were used.
