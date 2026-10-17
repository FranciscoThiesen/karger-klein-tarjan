# Root-only preparation and execution

This package is source-prepared and unexecuted. No new solver or optimization is selected. Install only after source review, the existing native queue is idle, and host capacity/resource-sampler health permit a prospective 40 GiB ceiling. The 54-child schedule is fixed in `contract.py`: six 2M work inputs first, six 1M work bridge inputs, six 4M work inputs, then all 36 plain inputs with both size orders for each seed. A work failure stops the campaign before further inputs; there is no resume/skip feature.

Copy this complete package, preserving its source-review notes and manifest, to the previously absent `/Users/random_person/Desktop/kkt-prefix-label-depth/benchmark/larger_prefix`. Do not replace an existing directory. Installation changes no production file, frozen validator, generator, existing build record or prior capture. The package's original driver must match the accepted source byte-for-byte, and its only executable-code difference is the explicit three-size/three-repetition guard. Its added preprocessor guard rejects NDEBUG and unwanted instrumentation.

The selected native build is `.build/prefix-label-depth/build01/build.json` (SHA `45935beafe2dc26f0c29c6feff66caf6123ec7dcb1f20c4fcdc0f3f0d4a7ac26`). Completed `full-work01/capture.json` (SHA `df061991446cfc7c0b204656a2d3b7396079a2349d7a15ec2b0be759728ec308`) supplies the six 1M bridge identities/counters and replays the six accepted correctness/native gates. Its root release binds selected prefix commit `031062b944b6d060b7549f2d1a0925c8343e5d20`. `FROZEN_INPUTS.json` pins all imported experiment helper source before import. No candidate revision is inferred from today's HEAD.

Root should archive the actual install inventory, pure-test stdout/stderr/exit, and every attempted build/capture separately. Pure tests are prepared, not yet passed:

```sh
cd /Users/random_person/Desktop/kkt-prefix-label-depth
python3 -B -m unittest discover -s benchmark/larger_prefix -p test_run.py -v
```

The build launches exactly ten owned commands: compiler and SDK identity checks, followed by one main compile, one link, `file`, and `otool` for each of plain and WORK. It reuses the exact eight original production objects per profile and never recompiles or mixes their policies. The original main object is replaced only by the declared larger-size main. Both linked binaries must remain arm64 with a 512 MiB stack. Compiler text and SDK must equal the original build. Any drift stops instead of silently rebuilding under another configuration.

Use canonical absolute paths for every artifact argument. The build uses 180 s/4 GiB for each main compile, 60 s/12 GiB for links, and bounded 1 GiB metadata commands; solver children instead declare 600 s/40 GiB. These are sampled process-group bounds, not continuous/kernel RSS enforcement.

```sh
python3 -B /Users/random_person/Desktop/kkt-prefix-label-depth/benchmark/larger_prefix/run.py build /Users/random_person/Desktop/kkt-prefix-label-depth/.build/larger-prefix/build01 --released
python3 -B /Users/random_person/Desktop/kkt-prefix-label-depth/benchmark/larger_prefix/run.py check-build /Users/random_person/Desktop/kkt-prefix-label-depth/.build/larger-prefix/build01/build.json
python3 -B /Users/random_person/Desktop/kkt-prefix-label-depth/benchmark/larger_prefix/run.py capture /Users/random_person/Desktop/kkt-prefix-label-depth/benchmark/results/larger-prefix-screen01/capture01 --build /Users/random_person/Desktop/kkt-prefix-label-depth/.build/larger-prefix/build01/build.json --released
python3 -B /Users/random_person/Desktop/kkt-prefix-label-depth/benchmark/larger_prefix/run.py check /Users/random_person/Desktop/kkt-prefix-label-depth/benchmark/results/larger-prefix-screen01/capture01/capture.json
```

The capture ceiling is 14,400 s from after preflight replay through finalization. Each launch records the actual budget-check monotonic timestamp and uses `min(600, remaining)`; strict replay reconstructs that value. Late finalization or an unknown owned group cannot publish a passing capture. A failed attempt remains failed with its stdout, stderr, receipts and incomplete progress. Do not overwrite it or raise limits within the same declaration.

The controller preserves all 216 raw rows and reconstructs all 54 children on reload, with unchanged frozen raw validation. Work rows certify/stabilize all 65 counters but their clocks are not timing evidence. Plain rows must join their completed work input ledger. The completed study can then export 36 case/order medians per clock, all 108 measured calls per clock, 48 adjacent intervals and 24 1M→4M endpoint ratios. That reporting step is intentionally not implemented by this launch package; it must consume only a complete passing capture. No Google fitting, partial-result analysis or phase attribution is part of this experiment.
