# Packed-minimum Google Benchmark comparison

This is a prospective, fresh 24-curve comparison, separate from the native screen. It reuses the exact `current_complexity.cpp` main and Google Benchmark v1.5.2 archive (commit `73d4d5e8d6d449fc8663765a42aa8aeeee844489`). No historical timing is pooled with a new observation. Root owns native launches.

There are three fixed families (`leaf_hierarchy4`, `leaf_shuffled4`, `gnm_random`), graph seeds 19000013 and 19000043, sampling seed 3001, and both ascending and descending size orders **for each same graph seed**. Every curve contains the eleven powers of two from 1,024 through 1,048,576. The two leaf families have m=32n and random has m=16n; N=n+m. Policy pairs alternate reference/packed versus packed/reference by curve specification. All ascending curves precede all descending curves; crossing seed and order removes the earlier exact confounding but does not randomize machine history or certify a thermal state.

Each curve executes three callbacks per size, each containing a checked warmup and two timed calls. In total: 24 curves, 2,376 native records (792 warmups, 1,584 timed), 792 reference certificates and 24 actual Google BigO/RMS pairs. Every loss, individual clock and diagnostic flag is retained. Policy pair labels refer to distinct processes, not the same instantaneous machine state.

One fresh common main is compiled with the previous main's exact flags, relocating only its project include path. Each executable links its eight uninstrumented production objects from the new packed build; `kkt.o` is the only differing object. The diagnostic main is not linked. All policies keep depth-query/parallel-retention/Edge-view/compressed/eighth sampling. No production or frozen main edit is performed by this package.

The previous depth Google build is matched to its committed exact archive copy; the complete historical immutable proof, original library acquisition/build revision and archive hash, main/parser bytes, linked schema smoke, native build metadata and compile/link lifecycle receipts are rechecked at their original physical paths. New objects, binaries and commands have their own bound proof. Old collector globals are never changed. The old raw checker had the old graph-seed/order schedule hardcoded, so its native CSV parser is copied here with only the directed-size schedule check adapted to this declaration; its field, integer, identity, clock and fingerprint checks are retained. The unchanged pure certificate, fingerprint and actual-library-schema validators are reused directly. Actual library fits are independently reconstructed for validation but are never replaced by a desired fit label.

Build uses three owned commands (one compile, two links). Capture requires exact smoke/work and native/ASan/UBSan correctness gates; if a full-work capture exists for the declared expansion, supply it as an additional gate. The correctness gate must match the exact build record path and hash and affirm no live process. These checks add the explicit build join to the frozen native runner's source-inventory join.

Each curve has a 600 s observed-native-exit deadline, a 12 GiB sampled owned-group RSS ceiling, and the whole campaign has a 14,400 s ceiling including validation. The per-curve ceiling is unchanged from the completed depth study; the total is declared before running the four-times-larger matrix. Unknown/nonempty cleanup, three consecutive unavailable resource samples, poisoned sampler, nonzero exit or invalid output stops the attempt. Exclusive directories retain every failure. These sampled ceilings make no claim about unsampled RSS peaks.

The Google library selects its `oAuto` model using its process CPU observations across all sizes. It fits the manual-time coefficient using that same selected model; the exported RMS is CPU-only. Keep native CPU, native elapsed, library CPU and library manual time distinct. Report each family/seed/order curve. Do not divide coefficients from different model types or relabel a model selected by Google. Neither a preferred N fit nor a preferred N log N fit is an asymptotic proof.

```sh
python3 benchmark/packed_minimum/google.py build .build/packed-minimum/google-build01 --candidate-build .build/packed-minimum/build01/build.json --released
python3 benchmark/packed_minimum/google.py capture benchmark/results/packed-minimum-2026-10-16/google01 --build .build/packed-minimum/google-build01/build.json --gate PATH_TO_SMOKE --gate PATH_TO_WORK --gate PATH_TO_CORRECTNESS --released
python3 benchmark/packed_minimum/google.py check benchmark/results/packed-minimum-2026-10-16/google01/capture.json
```

Preparation still requires independent source review, focused synthetic checks, actual common-main build/profile checks, successful native curves and strict reload. This document does not assert those future measurements happened.
