# Independent review of canonical temporary fixture paths

Reviewer `/root/packed_review`: **source review PASS**, no blocker. No prepared
module imports, tests, native jobs, rendering or installation were performed by
this reviewer. I inspected the retained actual failure, both test revisions,
the exact patch and the unchanged provenance functions.

The observed two failures are consistent with the diagnosed fixture error.
`plot_google.bind` stores `Path(path).resolve()`; the old negative tests used the
unresolved temporary path as their conflicting dictionary key. The filesystem
currently resolves `/var` to `/private/var`. Those two spellings therefore name
one file but distinct dictionary keys, so the old fixture did not inject a
conflicting digest for the existing key. The actual native `candidate.add`
canonicalizes its keys, as does the independent checker's `read`. `merge`
combines those maps and rejects differing digests on the same key. This source
review does not claim it canonicalizes arbitrary externally supplied maps.

The exact before/after comparison contains only two temporary-root `.resolve()`
changes, explicit proof-key-set assertions, and `subTest` labels around the
existing loader negatives. Every `ValueError` expectation remains; file-content
drift is still checked. The explicit key assertions strengthen the fixtures by
confirming that the later corruption targets an existing key. No production
plotter, validator, rejection rule, fit formula, input matrix or native source
changes. The same twelve groups require an actual root-owned rerun before a
test PASS can be claimed. The earlier source reviews did not catch this
platform path-alias issue and must not be represented as executed tests.

Verified hashes:

- Before: `1e0f264b1047dcb755818700ff56e6981ddc36aef24d43422a35fc9cea71175c`.
- After: `323859621d79cc3a46feb25a6fbf6d75d9bf8a52f5e9d201d9c6734f363b64f6`.
- Patch: `87c6ca7ba3bd30f2e2cdd236ed7ea11ca5dfb52e0470b8d7aea9700625e8f21d`.
- Fix note: `69da5e147aa227895d3768bf59ea6ce516c03af8934b6bccf6632ba1dd146838`.
- Failed output: `d020493595f5adb18978c3b27762b316cf52c8e4090aebeed48741d076e89033`.
- Unchanged installed plotter: `464b284a022bbb568c39232f7eb8d34611570ea59dca946ceeb17e769c99a38a`.

At review time both installed and frozen original tests still match the before
hash. The archived failure output is byte-identical to root's
`google-report-pure-tests01/output.txt`. Preserve that failed attempt and original
package; root may install only the corrected test after checking the before
hash and retain the subsequent rerun in a new evidence directory.
