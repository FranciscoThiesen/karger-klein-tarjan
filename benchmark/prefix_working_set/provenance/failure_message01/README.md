# Expose the failed invariant's actual values

This is a source-only, diagnostic-only correction following the preserved
`gate01/native-0` failure. Its stderr reports only
`working_set: timed checksum/clock invariant`; that does not establish whether
the checksum, wall duration or CPU duration caused the failure.

The one replacement preserves the exact predicate
`sum==q && wall>0 && cpu>0`. On failure only, it adds the actual checksum,
expected checksum, wall nanoseconds and CPU nanoseconds to the exception.
Successful calls do no extra formatting or allocation. The query loop,
timing reads/boundary, production helper, runtime dimensions and all validators
are byte-unchanged. Zero durations still fail.

Both full source versions and the unified patch are retained. PREPARATION.json
binds their hashes and all four original failed-gate artifacts. Root owns a
fresh build02 and repeat gate after independent review; nothing here has been
imported, compiled, tested, installed or executed. No reported value is a
prediction of that rerun.
