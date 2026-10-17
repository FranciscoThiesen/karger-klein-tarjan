# Prospective installation; root release still required

This package is source-only and conditional on the completed prefix native
experiment. It targets `/Users/random_person/Desktop/kkt-prefix-label-depth/benchmark/prefix_label_depth`
beside the exact frozen `run.py`, `contract.py` and existing correctness source.
Do not modify those files, any production source, the original Google timing
main/parser, or any prior result/build inventory.

After independent source review, root copies the eleven operational files
`google.py`, `test_google.py`, `full_work.py`, `test_full_work.py`,
`analyze_google.py`, `test_analyze_google.py`, `adjacent_growth.py`,
`test_adjacent_growth.py`, `GOOGLE_PROTOCOL.md`,
`FULL_WORK_PROTOCOL.md`, and `GOOGLE_ANALYSIS.md` here. Every operational
destination must be absent before copying; do not replace the existing native
`ANALYSIS.md`, `analyze.py`, reporting sources, or any other file. Preserve this complete preparation
under a distinct provenance directory, including its source bindings and
independent review. These additions are outside the native build's source
inventory, while their own Google/full-work artifacts bind their exact bytes.

From the worktree, root runs only the four new pure test modules before any
release or native launch:

```sh
python3 -m unittest discover -s benchmark/prefix_label_depth -p 'test_full_work.py'
python3 -m unittest discover -s benchmark/prefix_label_depth -p 'test_google.py'
python3 -m unittest discover -s benchmark/prefix_label_depth -p 'test_analyze_google.py'
python3 -m unittest discover -s benchmark/prefix_label_depth -p 'test_adjacent_growth.py'
```

No tests have been run in preparation. These tests mock all native launch paths.
Only after root reviews the complete prefix correctness/smoke/work/timing/phase/
control evidence may it write `kkt_prefix_google_root_release_v1`. Its required
fields are: `release:true`, nonempty `reason`, `candidate_build` absolute path,
`candidate_build_sha256`, `parent_revision` equal to the frozen runner revision,
root-recorded full 40-hex `candidate_revision`, `policies:["reference","prefix"]`,
`assertions:"enabled"`, native `source_sha256`, a `gates` map naming all six exact
record paths, and `bound_sha256` including the native build and all six records.
Additional bound decision notes are allowed. No filled release is provided.

Run the separate full-work capture/check, build the three-command Google pair,
then the 24-curve capture/check and independent analysis using the exact paths
root chose. Both Google build and capture remain conditional: build replays the
release gates; capture also requires complete 66-graph full-work evidence. Recheck
the frozen native source inventory before and after installation. Preserve all
failed attempts. This install changes no accepted baseline or user-facing API.
