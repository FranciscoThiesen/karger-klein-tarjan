# Independent source review of the Google arithmetic tests

Reviewer `/root/packed_review`: **source PASS**, no blocker in
`test_review_google_arithmetic.py`. This review covers the eight prepared groups
and their interfaces to the current checker; it is not a review of the complete
report package or an executed-test result. No prepared-module imports, tests,
native jobs or rendering were performed.

The linear/NlogN examples use all eleven declared sizes and three callbacks per
size. The independently known through-origin example is correct: for points
`(1,2),(2,5)`, coefficient `12/5`, SSE `1/5`, normalized RMS
`sqrt(1/10)/(7/2)`. Scaling duration by 10^9 scales the coefficient by 10^9 and
SSE by 10^18 while preserving normalized RMS. Same-model coefficient ratios and
different-model blank fields are checked separately; no incompatible basis
comparison is accepted by the tested helper.

The six-observation example correctly has three wins and three losses, paired
median `21/20`, separate-median ratio `16/15`, minimum `7/10` and maximum `2`.
Positive integer clocks, exact even medians, ties and invalid count/type/domain
inputs are tested. These expectations are independent of the helper's formulas.

The endpoint fixture supplies all 528 family/seed/order/policy/clock/size medians
and 66 graph fingerprints. The 48 expected endpoint rows cover both 1K→1M and
16K→1M ranges, both orders and both clocks. Half-integer medians remain exact
fractions. Separate ratios and normalized growth match
`G_prefix/G_reference = r_high/r_low`; constant-rate curves retain the same
2/3 speed ratio at both endpoints and relative growth one. Missing/extra median
entries, invalid scalar values and used endpoint normalization/fingerprint
corruption are negative cases. The helper validates the full median matrix but
only fingerprints it actually uses at the endpoints; the complete fingerprint
map is established separately by `verify()`. These tests do not claim full
filesystem/CSV/library verification through `verify()`.

The strict JSON/CSV tests reject duplicate keys/headers, nonfinite JSON and
incorrect widths. Bound-file drift is tested both during a second read and a
later recheck, with global binding state cleared around the fixture. The test
module imports only the independent stdlib checker; no experiment or plotting
module is loaded. Actual test execution remains root-owned.

Exact reviewed test SHA-256:
`06de1ccd794a7758d49e73fe5ca3577b1c93ef0658b1479b061a0c722e40c6cb`.
Final checker SHA-256: `27b46116641b018e0f784e8ef865c2198d1a5565449a8fc3b1e9ee5f0b906696`.
The checker interface was inspected in this source snapshot; if its helper
contracts change, the test-interface review must be reconsidered.

Final provenance-only rebind: `verify()` now binds its own source immediately
after clearing the binding map, and `main()` no longer overwrites that entry
after verification. Reversing exactly those two lines reproduces the previous
reviewed checker hash `637d323cfee8ebbd5d3feac58cf257583c24bf5679f5fed9a8f3c11b0a2a6b81`.
Thus all arithmetic/helper bytes and the test file remain unchanged. The source
digest observed at entry now survives through the final recheck. No module
imports, tests or native execution were involved in this byte comparison.
