# Independent retired-counter arithmetic

This small stdlib script reads a **completed** selected-prefix V6 capture after root has run the frozen controller's strict `check`. It imports no experiment module and launches nothing. Its checks cover the fixed matrix, raw receipt/hash joins, input/process identities, counter arithmetic and complete output; they do not replace the existing source, object, certificate, ownership or deadline replay. No currently running or partial capture was read while preparing it.

Root's prospective commands, with absolute paths and a fresh output directory:

```sh
python3 -B /private/tmp/kkt-prefix-rusage-prep/run.py check /private/tmp/kkt-prefix-rusage-capture01/capture.json
python3 -B /private/tmp/kkt-prefix-rusage-analysis-prep/analyze.py --capture /private/tmp/kkt-prefix-rusage-capture01/capture.json --output /private/tmp/kkt-prefix-rusage-analysis01
```

All four sizes (1,024; 16,384; 262,144; 1,048,576), three families and both seeds remain. G1 used ascending sizes and G2 descending sizes, so seed and size order are confounded. `N=n+m` always uses the actual row's edge count.

The four CSVs contain:

- `calls.csv`: all 72 calls, including 24 explicitly marked warmups. Each row preserves all eight raw counter deltas, both original native clocks, process/input identity, raw Mach tick units and timebase, plus exact I/N, C/I, C/N, P shares, kernel/user tick shares and CPU/wall. The read-duration columns describe the two observed API envelopes, not an overhead correction.
- `cases.csv`: all 24 cases. Only repetitions 1 and 2 enter summaries. It includes their raw I/C/clock values, signed repeat differences, ranges, max/min ratios and range/mean ratios. `median_call_*` is the exact median of the two per-call ratios; a ratio is undefined if either constituent ratio is undefined. Warmup values stay in `calls.csv`.
- `adjacent.csv`: all 18 adjacent-size comparisons, regardless of whether cost rises or falls.
- `endpoints.csv`: all 12 predeclared 1K→1M and 16K→1M comparisons. Both comparison files include signed differences and high/low ratios for every coherent and median metric, retaining undefined ratios as blank cells.

Every ratio has an authoritative exact Fraction string and a convenience floating-point decimal. Blank means undefined, not zero. The per-call identity is `C/N = (I/N) × (C/I)`. Coherent summaries use `sum(I)/(2N)`, `sum(C)/sum(I)` and `sum(C)/(2N)`, so that identity and its endpoint/adjacent growth factorization also hold exactly. These summaries are means per call and a ratio of totals. The script never asserts that the product of separately median-aggregated factors equals median C/N; `median_call_cycles_per_instruction` is deliberately retained separately. With exactly two calls, a median raw total equals its mean, but this does not make a median ratio equal a ratio of totals.

Counter observations cover all counted task threads and execution levels, including kernel work and the surrounding counter/clock boundary. They are not algorithm-only instructions. Raw user/system and P times are Mach ticks, converted only through each recorded timebase. P values are subsets, not a core pin, clock-frequency estimate or cause of a cycle change. A zero P share does not prove absent hardware support. Kernel/user ratios describe recorded time rather than an instruction split.

The loaded host, API overhead, two calls in one process and seed/order association remain limitations. The capability probe's empty-bracket counts are not subtracted and are not a bound on solver-envelope overhead. Differences in instructions per N and cycles per instruction are descriptive. No cache-level attribution, frequency inference, complexity fit, confidence interval, independent-sample claim or performance release follows from these tables.

The exclusive output directory retains partial files and a failed `analysis.json` if analysis fails. Successful metadata binds the script, this note, capture/build/declaration, all 24 original receipts/stdout/stderr files and the four exported CSVs. Sources and inputs are rehashed before success. Large native binaries and the upstream proof graph are intentionally left to the preceding strict controller replay.

Preparation and synthetic arithmetic tests are source-only until root releases execution.
