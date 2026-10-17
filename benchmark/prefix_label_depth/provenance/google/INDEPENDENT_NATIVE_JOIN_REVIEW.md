# Targeted independent Google/native integration source review

Status: source PASS, 2026-10-16. Reviewed by packed_implementation, independently
of the orchestration author. No experiment imports, tests, builds, native
launches or analysis executions were performed. This is the targeted
release/build/fixture/main review; it does not replace the whole-package review
or establish runtime correctness.

- The root-authored release binds the exact current native build, source
  inventory, parent revision, declared assertion state and all six distinct
  correctness/smoke/work/timing/phase/control gates. The native validators are
  replayed; a release flag alone cannot substitute for the underlying gates.
- The separate work capture spans all 66 family/size/graph identities at the
  declared sampling seed, both policies, warmup and one call: 132 children and
  264 raw rows. Existing strict row validation enforces typed identities,
  fingerprints, complete work schema and same-policy repetition equality.
  The prefix contract enforces exact +3V/+2V with the other 63 fields equal.
  The reported width bound is explicitly sufficient, not a measured label width.
- The Google build keeps the hash-pinned historical main/parser/harness and
  library proof, recompiles one shared main with its preserved flags, and links
  each policy's exact eight current uninstrumented production objects. Compiler,
  SDK, assertion state, object hashes, native profile and stack are checked.
  The main's configuration remains KKT with the declared input/timing boundary;
  no policy macro on the main is claimed to implement verifier dispatch.
- The Google prerequisite requires the same native build and release as the
  complete work gate and joins its 66 input fingerprints to the historical
  workload. All 24 curves, eleven sizes, callback/call order, actual library
  records and certificates remain mandatory; failed attempts stay failed.
- Owned child deadlines/RSS, serial intervals, actual exits and empty process
  groups are replayed. My sole requested fix is resolved: Google curve receipts
  now require the complete clean-environment key set, allow only extra DYLD_
  entries, and require empty values, matching the full-work validator.
- Synthetic fixture sources cover the complete matrices, changed release/build
  joins, missing work identities, incorrect deltas, reordered/incomplete rows,
  mismatched fingerprints, malformed library results, resource/cleanup failure,
  dirty/missing environment proof and declaration changes. The three new
  environment mutations enter receipt validation directly with freshly read
  records, so they cannot pass merely by failing an unrelated stale hash check.
  All prepared test groups remain unexecuted by this reviewer.

Exact reviewed files:

| File | SHA-256 |
| --- | --- |
| `google.py` | `d66e445b9a0c009a2ff40bb9d4329221bbb0c24ffd70102289e617fce57c466c` |
| `full_work.py` | `2d0f93e174b3d61a5305977f6aba2d90820e862d3ae71ec2142ea1acf63fc33e` |
| `test_google.py` | `4d7da446223e997174e773b424f3cdf6e2e990874b0724cb22347703342f5d47` |
| `test_full_work.py` | `0d64a25d133a2e1b033b84cc54d3638de9faa3fcd51365fe437f89ab3cc0444e` |
