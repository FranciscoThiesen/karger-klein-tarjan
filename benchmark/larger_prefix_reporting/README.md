# Fixed-prefix larger-size reporting

Prepared source only. Run only after the complete larger-prefix capture passes. The analyzer calls the original strict loader once, retaining all 216 raw rows. It exports 36 case/order medians per clock, all 108 timed calls per clock, 48 adjacent growth ratios, 24 full-range ratios and all 65 counters for all 18 work inputs. Neither work clocks nor warmups enter timing summaries. There is no model-selection or claim that three sizes establish asymptotic complexity.

Review and execute the three pure arithmetic tests before using the analyzer. Install these files separately from the frozen launcher package, under `benchmark/larger_prefix_reporting`; this does not change any build or capture dependency.

```sh
python3 -B -m unittest discover -s benchmark/larger_prefix_reporting -p test_analyze.py -v
python3 -B benchmark/larger_prefix_reporting/analyze.py --capture /Users/random_person/Desktop/kkt-prefix-label-depth/benchmark/results/larger-prefix-screen01/capture01/capture.json --output /Users/random_person/Desktop/kkt-prefix-label-depth/benchmark/results/larger-prefix-screen01/analysis01
```

The review must independently recalculate actual medians and ratios from complete raw captures, including every seed/order/clock. Figures should consume these complete tables, keep both orders visible and describe the finite observed interval without naming a cache boundary or claiming a crossover against another solver.
