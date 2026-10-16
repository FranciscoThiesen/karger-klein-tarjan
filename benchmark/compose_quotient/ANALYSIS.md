# Prospective composed-map screen analysis

Prepared source only. Neither this analyzer nor its tests have been executed. `analyze.py` adapts the reviewed packed-minimum analyzer, imports the prospective runner only from its CLI entry point, and never launches native work. Its pure tests import no runner, compiler or solver. It accepts only captures that the installed runner strictly reloads; it does not create or extend a schedule.

Install analyze.py, test_analyze.py and this note beside the future runner. After actual source/build/correctness/smoke/work gates and captures pass, root can run, using new exclusive output directories:

```sh
python3 -B benchmark/compose_quotient/test_analyze.py
python3 -B benchmark/compose_quotient/analyze.py --capture RESULTS/work01/capture.json --output RESULTS/work-analysis01
python3 -B benchmark/compose_quotient/analyze.py --capture RESULTS/timing01/capture.json --output RESULTS/timing-analysis01
python3 -B benchmark/compose_quotient/analyze.py --capture RESULTS/phase01/capture.json --work RESULTS/work01/capture.json --output RESULTS/phase-analysis01
python3 -B benchmark/compose_quotient/analyze.py --capture RESULTS/control01/capture.json --output RESULTS/control-analysis01
```

`reference` is the accepted packed implementation. `composed` adds the map-composition pass. `old_packed` is the unchanged-parent control. Timing tables retain composed/reference and old_packed/reference comparisons where available, plus direct composed/old_packed comparisons. Every warmup stays in all_raw_rows.json; only non-warmup calls enter time summaries and fits. Both clocks, all cases, all trial ratios, all wins/ties/losses and both definitions of median ratio are retained. The pairing describes shared deterministic inputs and repetition labels in separate processes, not simultaneous trials or independent replications.

Fits keep all declared sizes and provide all-call, per-size mean and per-size median aggregations, N versus N log2 N zero-intercept residuals, and endpoint time/N changes. N=n+m. Four-size screen fits and two-size control descriptors are **not actual Google Benchmark model output or asymptotic evidence**. No Google campaign or larger expansion is introduced here.

Phase means, ratios and signed deltas retain every exclusive phase plus outside_collector. The exact rational mean differences must add to the total difference; medians are not used for additive attribution. Optional minimum-scan normalization uses the common contraction_edges count, not the sum of all contraction passes. The source contract also keeps lca_queries as a common field for separately prepared query-rate diagnostics.

Work has three distinct tables:

- work.csv contains 65 rows per input. For the 64 unchanged fields, all policies/repetitions must agree, and common_value/value_per_N are valid shared values. Every row additionally retains explicit reference, composed and old_packed values and per-N values.
- The contraction_vertex_visits row has counter_contract=bounded_extra_vertex_visits. Its common_value/value_per_N are **always blank**, even when this particular input has zero delta. policies_equal reports actual equality for that input; it does not promise global equality of the changed counter. composed_minus_reference and composition_upper_bound explicitly record the added pass and its bound. old_packed/reference must agree on all 65 fields. Every policy must be unchanged across its warmup and measured repetitions.
- composition_deltas.csv keeps each input's explicit visit values, added visits, upper bound and positive-dispatch flag. composition_totals.csv retains the number of positive inputs and sums of deltas/bounds. The entire declared smoke/work matrix must have a positive witness. Each delta satisfies 0 <= delta <= reference.contraction_vertices; individual zero deltas and deltas equal to the bound are valid. No table claims the aggregate delta equals root n or all recursive vertices. The exact local n-or-zero rule remains the focused oracle's responsibility.

The analyzer binds itself separately in analysis.json and preserves the runner's full input/build/receipt bindings. It is not added to the native build inventory. Tests cover complete matrices, both ratio definitions, unchanged-parent comparisons, N/NlogN synthetic curves, retained orders, all 64 equality fields and the changed-counter bound, warmup corruption, false old-control equality, whole-matrix wrong dispatch, valid individual zero/boundary deltas, phase additivity and shared edge-count normalization. Run them only in a root-approved quiet window.
