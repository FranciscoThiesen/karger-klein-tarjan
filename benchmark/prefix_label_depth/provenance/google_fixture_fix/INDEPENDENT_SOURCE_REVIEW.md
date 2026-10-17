# Independent review of the full-work test fixture correction

Reviewer `/root/packed_review`: **source review PASS**. No prepared-module import,
test, native command, or installation was executed by this reviewer. This note
binds preparation SHA-256
`81a7a7d381edd03fd141133183be78546027b93534b229c5672e60c1d0fabc00`.

I read the retained actual failed test output and the unchanged common
`benchmark/scaling_investigation/run.py:287` validator. Its work branch requires
positive `kkt_calls`, exactly `n-1` `hash_insert_items`, zero `hash_lookup_calls`,
and `kkt_vertices <= 2*n`. The original synthetic fixture zeroed those fields,
so the reported three errors and one deadline-test failure arose before their
intended checks. The prior source review did not catch this fixture omission;
its source PASS was not an executed-test claim.

An exact source comparison confirms the correction changes only `work()` to
`work(n)`, assigns `kkt_calls=1`, `kkt_vertices=n`, `hash_insert_items=n-1` and
explicit zero lookups, and passes `case['n']` at its sole call site. Both policies
receive the same base values. Existing prefix deltas, work-proxy computation,
warmup/repetition consistency, every validator and all negative-test bodies are
unchanged. The remaining common work inequalities still hold for the fixture's
zero counters; its declared sizes are positive. This repairs the valid fixture
rather than weakening the checks it exercises. Only root's rerun can establish
that the complete suite passes.

Verified exact hashes:

- Before test: `0d64a25d133a2e1b033b84cc54d3638de9faa3fcd51365fe437f89ab3cc0444e`.
- After test: `6286f3de03da72f9ef15568af4eec5299abedd0b1e6524d3528da4a441fd955d`.
- Patch: `056cd379433a36fd3dd941ff3e023072d9a1a6db2073fb13fc22144f8d3105c5`.

All manifest-listed files match their hashes. The three archived attempt01 files
are byte-identical to root's actual failure artifacts. At review time, the
installed test and original prepared test still match the before hash. No
production source, controller, input generator, validator, benchmark policy or
native gate is changed. Preserve the original preparation/review and failed
attempt; install this as a separately recorded fixture revision and retain the
new root-owned test result separately.
