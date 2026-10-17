# Retired instructions and execution cost: descriptive finite-range fits

**Instructions select N; cycles, process CPU time and wall time select N log N in every one of the six original prefix-counter curves, in both specified intervals and both declared aggregation views.** This is an offline application of the exact fitting formula and candidate menu from the already-used Google Benchmark v1.5.2 source. No Google Benchmark, solver, compiler, native probe, experiment import or renderer ran for this calculation.

The selected experimental configuration is opt-in prefix revision `031062b944b6d060b7549f2d1a0925c8343e5d20`, with assertions enabled. The completed capture contains 24 graph inputs, one warmup plus two measured calls per process. All 72 raw rows were checked against the call export, and both measured totals were checked against every case export. Warmups are retained but excluded from fitting.

The two fixed intervals are the complete four sizes **1K, 16K, 256K, 1M**, and the requested later three sizes **16K, 256K, 1M**. Every fit uses **N=n+m**, raw totals before division by N, unit observation weights, and no intercept. The menu is `(1), lgN, N, NlgN, N², N³`, with the library's strict-less-than tie rule. Nothing was dropped or selected because of its fit.

The following percentages are normalized RMS from individual measured-call observations: eight observations for four sizes, six for three sizes. Each cell gives **N / N log N**. The complete six-model scores are in [fits.csv](fits.csv); all 96 selections, including size-mean fits, are in [choices.csv](choices.csv).

## 1K→1M: all four sizes

| Curve | Instructions RMS % | Cycles RMS % | CPU RMS % | Wall RMS % |
|---|---:|---:|---:|---:|
| Hierarchy G1 | 0.1013 / 3.0528 | 4.2002 / 1.2421 | 4.2512 / 1.5180 | 4.3069 / 1.5021 |
| Hierarchy G2 | 0.0529 / 3.0782 | 3.6090 / 0.9280 | 3.7837 / 2.2265 | 3.8837 / 2.3739 |
| Shuffled weights G1 | 0.0973 / 3.0397 | 6.1453 / 4.6479 | 7.4273 / 5.8120 | 7.7897 / 6.2610 |
| Shuffled weights G2 | 0.0235 / 3.1078 | 4.1402 / 2.5486 | 4.2351 / 2.3653 | 4.1567 / 2.0589 |
| Random G1 | 0.1074 / 3.1524 | 7.2898 / 5.0623 | 7.6380 / 5.1794 | 8.1762 / 5.8211 |
| Random G2 | 0.0975 / 3.1635 | 4.5085 / 1.6578 | 4.6699 / 1.6701 | 4.7412 / 1.7410 |

## 16K→1M: three specified sizes

| Curve | Instructions RMS % | Cycles RMS % | CPU RMS % | Wall RMS % |
|---|---:|---:|---:|---:|
| Hierarchy G1 | 0.0877 / 2.6453 | 3.6388 / 1.0762 | 3.6829 / 1.3152 | 3.7312 / 1.3015 |
| Hierarchy G2 | 0.0458 / 2.6673 | 3.1266 / 0.8040 | 3.2780 / 1.9292 | 3.3647 / 2.0568 |
| Shuffled weights G1 | 0.0836 / 2.6340 | 5.3241 / 4.0270 | 6.4348 / 5.0356 | 6.7488 / 5.4246 |
| Shuffled weights G2 | 0.0196 / 2.6930 | 3.5869 / 2.2082 | 3.6691 / 2.0494 | 3.6011 / 1.7839 |
| Random G1 | 0.0931 / 2.7316 | 6.3160 / 4.3862 | 6.6177 / 4.4877 | 7.0840 / 5.0437 |
| Random G2 | 0.0836 / 2.7413 | 3.9058 / 1.4363 | 4.0456 / 1.4470 | 4.1074 / 1.5084 |

N wins **24/24 instruction comparisons** (six curves × two intervals × two aggregations); N log N wins **24/24 each** for cycles, CPU and wall. “Wins” here means only the lowest descriptive RMS among the six fixed one-coefficient models. All constant/log/quadratic/cubic alternatives and all residuals remain exported.

The per-size view uses the arithmetic mean of the two measured totals, giving exactly four or three points. It selects the same models. This agreement is algebraic, not independent corroboration: with exactly two observations at every size, `SSE_calls = 2*SSE_means + within-size SSE`, and the last term is model-independent. Coefficients coincide; call-level RMS additionally retains repeat scatter. All 288 identities were checked. For constant, N, N² and N³, 384 fits also have independently computed exact Fraction coefficients, SSE and squared normalized RMS.

## What this clarifies

Across 16K→1M, the exact coherent two-call instruction count per N changes **−1.0629% to +1.9523%**, while counted cycles per instruction rise **51.6596% to 58.5996%** and counted cycles per N rise **51.5259% to 59.6684%**. Every curve obeys the exact identity `(C/N)=(I/N)×(C/I)`, including the endpoint-growth factors. [endpoints.csv](endpoints.csv) retains all six curves and both ranges. The finite-range evidence supports: **retired-instruction volume is closely described by a linear curve here, while observed execution cost per instruction rises.** It does not identify why that cost rises.

The complete 1K→1M instruction-per-N factors are **1.003353–1.097037**. That finite instruction-volume change remains real even though N has the smallest absolute-error RMS. The fitting objective gives large absolute totals greater influence; it does not guarantee uniform relative error at small inputs. The hierarchy G1 16K case is retained, including its approximately 3.98% instruction-repeat spread and 4.26% aggregate kernel-time share. [points.csv](points.csv) keeps exact observed values; [residuals.csv](residuals.csv) exposes every fit residual. No overhead was subtracted.

## Boundaries and provenance

The V6 counters include counted task user/kernel execution and boundary-read overhead. Original CPU and wall clocks retain their unchanged narrower boundary; they are distinct metrics, not substitutes for the library's own CPU timing. The host was not established quiet (the original report records isolated load observations 40.75 before and 30.96 after). Two calls in one process are not independent process repetitions. G1 is ascending and G2 descending, so graph seed and size order are confounded. Four or three sizes cannot establish an asymptotic theorem, a quiet-host speed claim or a hardware/cache mechanism.

The exact formula is `a=Σ(y·g)/Σ(g²)`, `SSE=Σ(y−a·g)²`, `RMS=√(SSE/k)/mean(y)`. Its absolute-error implementation is authoritative over the source's misleading “relative error” comment. Python double arithmetic follows the source expressions; this is not bit-for-bit certification of a fresh native libm execution.

The latest actual 11-size Google experiment remains separate: it selected N log N on all 12 selected-prefix curves and all 12 reference curves, using library CPU to choose the model and then evaluating real time under that CPU-selected model. Its 24 recorded choices are copied to [prior_actual_google_choices.csv](prior_actual_google_choices.csv) for context only. None of those timing values enters the present fit. No new Google runtime fit has been run.

The actual frozen primary source is Google Benchmark v1.5.2 commit `73d4d5e8d6d449fc8663765a42aa8aeeee844489`, [complexity.cc](https://github.com/google/benchmark/blob/73d4d5e8d6d449fc8663765a42aa8aeeee844489/src/complexity.cc), SHA `4ed74169a0db8eed8948448e9f70ce0d60cfa832db4f0afc7bdf6ed448d72b09`. Its local source, original library/build proof, latest linked build/capture, current counter capture/exports, report and previous independent raw audit are bound in [analysis.json](analysis.json). That record describes the narrow provenance checks; it does not claim a new full native-gate replay. The reproducible stdlib source and fixed specification are preserved in `source/analyze.py` and `source/METHOD.md`.
