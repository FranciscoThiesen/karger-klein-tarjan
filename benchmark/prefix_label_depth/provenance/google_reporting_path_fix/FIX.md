# Canonical temporary paths in the Google plot tests

This is a test-only correction for the retained actual
`google-report-pure-tests01` failure: 12 groups ran, 10 passed and 2 failed.
No test/import/native run or rendering has been performed for this correction.
The frozen original package and the installed worktree are unchanged.

The two failing negatives intended to inject a different digest for an existing
proof key. `plot_google.bind()` resolves its input before storing the key, while
the test constructed that key from an unresolved `TemporaryDirectory` path.
Here `TMPDIR` is `/var/folders/zm/cc_htkx55lv0mz6vsfhzslkm0000gn/T/`;
the read-only filesystem inspection shows `/var -> private/var`. The proof
therefore uses `/private/var/...`, but the negative inserts `/var/...`.
Those are different dictionary keys: the fixture did not present the conflict
it claimed to test. The same mistake affects the mocked strict-loader proof.

The actual loader's `candidate.add()` resolves every provenance key
(`benchmark/scaling_investigation/candidates/run_candidate.py:43`); the
independent arithmetic reader also resolves its inputs. `merge()` combines
these already-canonical maps and correctly rejects differing digests for the
same key. Its final file recheck remains a separate gate. This fix does not
widen, replace or disable either check, and does not claim support for arbitrary
unresolved maps.

The proposed diff touches only `test_plot_google.py`:

- Resolve both temporary roots before building paths.
- Assert the exact expected proof-key sets, so a fixture with mismatched keys
  fails before pretending to exercise a conflicting digest.
- Name each mocked-loader mutation with `subTest`, making any later failure
  identify its specific negative case.

All original ValueError expectations remain. File-content drift is still
checked. The four plot-input groups and eight independent arithmetic groups
remain the same 12 groups. No production plotter, analyzer, arithmetic formula,
Google runner, fixture matrix, raw result or native build input changes.

The before file is byte-identical to the installed test and original frozen
package. The failed output is copied unchanged into this preparation.
Root should preserve this package separately, require the installed test hash
to equal the before hash, replace only that test with the after file, and rerun
all 12 groups in a **new** evidence directory. Root owns installation and
execution. The prior failed attempt and original package manifests must remain.

Before SHA-256:
`1e0f264b1047dcb755818700ff56e6981ddc36aef24d43422a35fc9cea71175c`

After SHA-256:
`323859621d79cc3a46feb25a6fbf6d75d9bf8a52f5e9d201d9c6734f363b64f6`

Unchanged plotter SHA-256:
`464b284a022bbb568c39232f7eb8d34611570ea59dca946ceeb17e769c99a38a`

Failed output SHA-256:
`d020493595f5adb18978c3b27762b316cf52c8e4090aebeed48741d076e89033`

