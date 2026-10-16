# Independent actual compose arithmetic review

Actual result: **PASS**. Five pure tests passed (0.009s; tool chunk `8df836`,
exit 0). The independent stdlib audit completed in 0.594s (chunk `11f1f1`,
exit 0) after root released the quiet window. This reviewer imported no
experiment runner/analyzer and launched no native benchmark. Execution and
source identities are archived in `INDEPENDENT_ARITHMETIC_EXECUTION.json`.

All 24 shared input identities agree across work, timing, phase and control.
The checker recomputed all selected CSV cells from original raw stdout, joined
through receipt/capture/analysis/build metadata hashes. It verified 1560 work
rows, 24 delta rows and 1 total; 96 timing summaries, 144 trial ratios and 48 case
comparisons; 1056 phase summaries and 528 exact phase differences; 36 control
summaries, 108 trial ratios and 36 case comparisons.

The original 65-field schema is preserved. Old/reference agree on all 65;
composed/reference agree on 64. Added contraction vertex visits total 12,014,922,
within the 12,015,916 aggregate bound, with positive differences on all 24 inputs.
That bound is not an exact aggregate eligibility oracle.

On the 24-input timing screen, ratios of separate medians favor composition on
17/24 inputs for each clock. Medians of paired-label ratios favor it on 16/24
for each clock. Individual trials favor it on 50/72 wall and 51/72 process CPU
calls. The different median definitions are kept distinct. Every loss under
either case definition and all individual trial losses remain in the audit CSVs.

At 1,048,576 vertices, the six endpoints are:

| Family | Graph seed | Wall composed/ref | CPU composed/ref | Other contraction delta ns/N | Total phase delta ns/N |
|---|---:|---:|---:|---:|---:|
| leaf_hierarchy4 | 19000013 | 0.948737 | 0.948681 | -2.783058 | -4.322473 |
| leaf_shuffled4 | 19000013 | 0.963595 | 0.963554 | -2.280902 | -2.040444 |
| gnm_random | 19000013 | 0.977589 | 0.977514 | -1.670741 | -1.184689 |
| leaf_hierarchy4 | 19000043 | 0.976052 | 0.976033 | -2.087306 | -1.804093 |
| leaf_shuffled4 | 19000043 | 0.947988 | 0.948114 | -1.824750 | -0.882440 |
| gnm_random | 19000043 | 1.012009 | 1.011901 | -1.388691 | +0.643957 |

The first two ratio columns use separate medians of uninstrumented calls.
The last two are separate instrumented mean differences, composed minus
reference, divided by N=n+m. Other-contraction time decreases at all six large
inputs, but other phases offset it for random G2: total phase time rises by
0.643957 ns/N. This distinction prevents attributing the complete runtime result
to one phase. The count/phase arithmetic does not identify a hardware cause.

The separate G1 endpoint control favors composed/reference on 4/6 cases and
composed/old-packed on 3/6, for both clocks. Those control results are not pooled
into the 24-input timing summary. Seed/order confounding, one sampling seed
and separate policy processes remain limitations.

This audit does not replace the strict native source/object/ownership/MSF/
sanitizer gates. Custom fit/residual/endpoint CSVs and the optional minimum-scan
table are explicitly outside this arithmetic audit; no Google model conclusion
is added. Complete results and all losses are in `independent-arithmetic01/`.
