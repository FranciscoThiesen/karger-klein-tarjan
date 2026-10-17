# Independent failure-message patch review

**SOURCE PASS; no import, test, native build or execution.**
Bound preparation manifest: SHA-256
`420957f5c383a4d823bcec4f3c82c8ba65b52ea39310139b345c3e3c1604202f`.
All four prepared-file hashes and all four preserved failure-artifact hashes
were independently rechecked. Installed diagnostic source still matches the
before snapshot `96f802426725fe088be0975be68d919df46a1c064d585cf6a3b971e50e131044`.
After source: `575f2b43176f1ac2afb3de11814a3c1cd2c316b31f169fb6bec763803c11a91c`.

The complete before-to-after difference is exactly one replacement: the
existing require(sum==q && wall>0 && cpu>0, ...) becomes an if of the negated
identical predicate, throwing the same runtime_error type with the four actual
values appended. String formatting and allocation are reached only on failure,
after all clocks have been sampled. The timed wrapper, read order, success
predicate, positive-output rows, runtime dimensions, existing validators and
production sources are unchanged. Zero wall or CPU duration still fails; a bad
checksum still fails. Existing string/stdexcept includes cover the added calls.
No source blocker was found.

The preserved native-0 receipt records actual exit1, confirmed empty process
group and no possibly-running native process. Its command is the original
H2/Q256/W1 gate; stderr is only the generic invariant error. That evidence does
not identify which conjunct failed. This patch diagnoses the next attempt;
it neither repairs a measured cause nor validates a run. Root must retain the
failed attempt and collect a fresh bound build and gate before any capture.
