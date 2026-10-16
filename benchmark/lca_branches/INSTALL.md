# Prospective installation and release

This package is prepared but unrun. Root alone chooses the post-Google quiet
window. Do not import, test, compile, disassemble, capture or render while the
packed timing campaign remains active.

1. Create `benchmark/lca_branches` inside the accepted packed worktree,
   `/Users/random_person/Desktop/kkt-packed-minimum`. Copy this runner package
   there, including `run.py`, `parser.py`, both pure test files, this document,
   `PROTOCOL.md` and `INDEPENDENT_PARSER_REVIEW.md`. Preserve any prospective
   independent runner-review note as an additional archive.
2. Copy the exact contents of `/tmp/kkt-lca-branch-diagnostic-prep` into that
   directory: `before`, `after`, `driver`, `diagnostic_wrapper.cpp`,
   `focused_test.cpp`, `diagnostic.patch`, `DESIGN.md`, `RUN_DESIGN.md`,
   `INDEPENDENT_SOURCE_REVIEW.md`, `INDEPENDENT_GATE_DESIGN_REVIEW.md`.
   Do not apply the patch to production. The runner creates an exclusive
   source overlay inside its future build directory.
3. Root runs the small pure tests from the installed directory, preserving
   stdout/stderr and actual exit. The commands are prospective:

   ```sh
   python3 -m unittest test_parser test_run
   ```

   Review failures before any native build; retain failed attempts. Freeze the
   complete package after necessary fixes and independent source review.
4. Select completed accepted `build.json`, work `capture.json`,
   `correctness.json`, and actual Google `capture.json` paths. Their exact
   build/hash/source joins are mandatory. There is no unresolved-parent SHA
   placeholder to replace: identity is the accepted packed build hash.
5. Use fresh exclusive destinations for each action. Example argument shapes
   below are placeholders for root to replace with the actual bound records:

   ```sh
   python3 benchmark/lca_branches/run.py build --accepted-build ACCEPTED_BUILD_JSON --work ACCEPTED_WORK_CAPTURE --correctness ACCEPTED_CORRECTNESS_JSON --google COMPLETED_GOOGLE_CAPTURE --output NEW_BUILD_DIRECTORY
   python3 benchmark/lca_branches/run.py check-build NEW_BUILD_DIRECTORY/build.json
   python3 benchmark/lca_branches/run.py correctness --build NEW_BUILD_DIRECTORY/build.json --output NEW_CORRECTNESS_DIRECTORY
   python3 benchmark/lca_branches/run.py check-correctness NEW_CORRECTNESS_DIRECTORY/correctness.json
   ```

6. Root collects real owned objdump evidence and two independent written
   reviews following `PROTOCOL.md`. Create the review record from the actual
   checked build/correctness context and bind its cumulative artifact hashes.
   Required top-level keys are schema, validation, build_record,
   build_record_sha256, accepted_build_sha256, source_sha256, artifacts,
   packed_kkt_object, packed_kkt_sha256, observations, reviewers,
   native_process_may_still_be_running and bound_sha256. Artifact and reviewer
   subfields are specified in the protocol. Do not invent execution evidence
   or use a boolean to bypass missing source/linked-code findings.
7. Only after the complete correctness and real dispatch review pass, root may
   launch the counts-only matrix:

   ```sh
   python3 benchmark/lca_branches/run.py capture --build NEW_BUILD_DIRECTORY/build.json --correctness NEW_CORRECTNESS_DIRECTORY/correctness.json --codegen-review REAL_REVIEW_JSON --output NEW_CAPTURE_DIRECTORY
   python3 benchmark/lca_branches/run.py check NEW_CAPTURE_DIRECTORY/capture.json
   ```

Record status, exact hashes and limitations before interpreting the counts.
The retained driver's clocks are unusable as performance measurements. A
future chart/report must call `load()` and use only its checked sidecars and
exact count summaries. No renderer or timing analyzer is included here.
