# Source-only installation of the prefix-label sibling

Prepared only. Root owns installation, every native launch and all execution
release. No prepared test, build, correctness gate or timing is a result.

1. Create a clean `/Users/random_person/Desktop/kkt-prefix-label-depth` worktree
   at exact accepted composed/depth commit
   `92ff6eb3e4cc33e1d082f0b05f1985465314aa23`. This is a sibling of boundary
   minima; do not substitute a boundary, first-visit, flat or active-byte parent.
2. Verify `/tmp/kkt-prefix-label-prep` against its frozen `SOURCE_CHECKS.json`
   (SHA-256 `d8aaf9660a3f85a576960fe16c9e5af9eff2e848e768d5a71c636e193f90144a`)
   and `INDEPENDENT_SOURCE_REVIEW.md`
   (SHA-256 `6630ea15f0d4bc49b8bc03dd25d017162c048eeb812b28927997c00197f05d4a`).
   Compare its complete `before` tree against the selected
   parent. Apply only `prefix_label_depth.patch`: one changed verifier source
   and one added `verifier/experimental_prefix_label_depth.hpp`. Check exact
   `after` bytes. Original depth/common headers and both KKT files stay exact.
3. Create `benchmark/prefix_label_depth`. Copy this harness's run, contract,
   correctness and analyze Python files, all four test files, PROTOCOL.md,
   CODEGEN.md, ANALYSIS.md and INSTALL.md. Let HERE denote this new directory.
   Correctness requires direct operational copies at
   `HERE/prefix_label_depth_test.cpp`, `HERE/before/` and `HERE/after/`; copy the
   focused test and both complete snapshot trees from the frozen candidate there.
   Preserve the entire untouched candidate package at `HERE/provenance/candidate/`
   and the entire untouched harness package at `HERE/provenance/runner/`.
   These separate provenance directories retain all designs, proofs, manifests,
   patches and review notes without name collisions or overwrites. All snapshot
   headers stay below this benchmark directory; none is an extra ROOT/*/*.hpp
   production header.
4. REVISION and PARENT_POLICY are already bound to the exact commit and composed
   policy above. Do not rewrite either. EXPECTED_ROOT is the new worktree path.
   Archive copied-file hashes and source installation receipts; freeze these
   files before build01. No candidate code is applied by this preparation.
5. Only after root releases a quiet window, run the prepared pure groups:

   ```sh
   python3 -m unittest discover -s benchmark/prefix_label_depth -p 'test_*.py' -v
   ```

   Contract/analyzer tests are source-independent; runner/correctness tests
   require installation beside the repository's existing controller helpers.
   Preserve any failed attempt, and fix only before freezing a distinct attempt.
6. Proposed root-only sequence, always using new exclusive output paths:

   ```sh
   python3 benchmark/prefix_label_depth/run.py build .build/prefix-label-depth/build01
   # Collect/review the ten actual disassemblies specified in CODEGEN.md.
   python3 benchmark/prefix_label_depth/correctness.py benchmark/results/prefix-label-depth-2026-10-16/correctness01 --build .build/prefix-label-depth/build01/build.json --dispatch-review benchmark/results/prefix-label-depth-2026-10-16/codegen01/review.json --released
   python3 benchmark/prefix_label_depth/run.py capture benchmark/results/prefix-label-depth-2026-10-16/smoke01 --build .build/prefix-label-depth/build01/build.json --mode smoke
   python3 benchmark/prefix_label_depth/run.py capture benchmark/results/prefix-label-depth-2026-10-16/work01 --build .build/prefix-label-depth/build01/build.json --mode work
   ```

   Timing, then separate phase/control captures require all three `--gate`
   paths: correctness01/gate.json, smoke01/capture.json and work01/capture.json.
   Strictly `check` every capture before analyzing it into a fresh directory.
   Do not modify source/flags/gates after build; a change is a retained new attempt.

The planned core build is 64 commands. Correctness is 88 commands, comprising
10 positive native/sanitizer executions and two expected native prerequisite
compiler rejections among its build/inspection commands. Ten separate owned
codegen commands precede correctness. These are schedules, not executed counts.
