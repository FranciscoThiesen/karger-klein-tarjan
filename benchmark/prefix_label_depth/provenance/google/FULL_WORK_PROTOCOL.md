# Prefix Google prerequisite: full matched work

Prepared source only. No execution or prefix-policy acceptance is implied.
Install beside the unchanged `benchmark/prefix_label_depth/run.py`; all new
reporting/Google files remain outside that frozen native inventory.

Reuse its exact accepted native build and the `reference-work`/`prefix-work`
diagnostic executables. No new C++ source or instrumentation is introduced.
The separate root-authored release record must name the exact native build/hash,
parent revision, root-recorded candidate revision, source inventory, assertions
enabled, policies `reference,prefix`, a substantive decision reason, and all six
completed correctness/smoke/work/timing/phase/control records with hashes.
The validator replays existing correctness/codegen and capture gates. The
candidate revision is the root's recorded revision, while exact source and build
bytes are mechanically checked; the loader does not infer acceptance from HEAD.
This is an experimental release decision already authorized by the user, not
a new user approval flow. No release artifact is supplied in this preparation.

The fixed input matrix is three existing families × two graph seeds
(19000013/19000043) × eleven sizes (2^10 through 2^20), sampler 3001: 66 graphs.
G1 sizes ascend and G2 descend, families in existing order. Policies alternate
by case, putting each first 33 times. Each of 132 serial children runs one warmup
and one checked diagnostic repetition, retaining all 264 original raw records,
all 65 counters and original fingerprints/certificates. These are deterministic
work observations, not performance estimates or independent samples.

Every matched pair must have 63 counters exactly equal. Prefix adds precisely
3×reference `lca_vertices` to `initialized_slots` and 2×that value to
`lca_block_scan_visits`; this is checked for both raw calls. At least one
positive vertex witness is required across the matrix. Each JSON work summary
also retains the sufficient label-width bound `ceil_log2(input_n) +
2*path_max_height`; `word_path_guaranteed` requires that bound<=64 and positive
`lca_calls`. It is a source-derived sufficient condition, not a measured maximum
label length or fallback count. The exact focused word/fallback tests remain in
the existing correctness prerequisite.

Use the original owned controller with 300-second/12-GiB per-child ceilings,
remaining-time caps, a 7200-second whole campaign ceiling, serial contained
receipt intervals and confirmed empty process groups. Replay checks typed raw
identity, declarations, source/build/release hashes, complete environment proof,
both-call work, all 66 graphs and all 132 children. Failed/late attempts retain
raw/logs/receipts and cannot be stamped successful. Outputs are exclusive.
As in the existing controller, the recorded campaign interval starts after
initial native-build/release validation; it includes every child and the
per-child/final validation. That initial prerequisite replay is outside the
recorded 7200-second interval.

Google capture and reload require this separately named full-work schema and
join its66 identities to every size in both Google orders and both policies.
The existing four-size native `work` mode remains unchanged. No unsupported
`full-work` or `full-timing` mode is passed to the frozen native runner.

Root-only future commands, from the declared prefix worktree, after review and
actual release:

```sh
python3 benchmark/prefix_label_depth/full_work.py capture RESULT/full-work01 --build NATIVE/build.json --release RESULT/google-release01.json --released
python3 benchmark/prefix_label_depth/full_work.py check RESULT/full-work01/capture.json
```

Here `RESULT` and `NATIVE` are explanatory placeholders, not bound paths.
Pure tests launch no native process and must be run by root after installation.
