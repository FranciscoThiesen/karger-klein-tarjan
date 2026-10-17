# Independent direct-arithmetic checker source review

Reviewer `/root/packed_runner`: source PASS for `review_google_arithmetic.py`.
I read the complete checker, compared its fit formulas and units with the
previous packed independent checker and the frozen prefix Google analyzer,
and inspected the new configuration-independent comparisons and endpoint joins.
No prepared module was imported; no tests, native jobs or rendering occurred.
The separately authored synthetic tests are being independently reviewed by
`/root/packed_review`; this note does not self-review them.

The checker reconstructs the complete24-curve raw matrix:2,376 native rows,
792 warmups,528 native input/configuration/clock points,1,584 paired trials
and264 case/clock summaries. It retains all132 input/order positions per clock,
all three callback labels and both calls within each callback. Both medians are
computed exactly from integer/Fraction inputs, including even-count half
medians. Per-trial exact fractions, ranges, wins/ties/losses, fingerprints and
normalization dimensions are rejoined. `nonwinning_cases` correctly includes
ties under either median definition; it does not label them strict losses.

Library CPU and manual values remain distinct from native CPU and elapsed
intervals. The33 CPU callback observations per curve select among the inherited
six through-origin bases; coefficient, normalized RMS and SSE calculations
match the existing independent formulas and seconds/ns unit conversion.
Manual coefficients use that same CPU-selected basis, and manual callback
means are joined to the two corresponding native elapsed intervals. No manual
RMS or independently manual-selected model is invented. All24 actual library
choices and144 model score rows are checked. For different selected models,
both coefficient ratios must be blank and the comparison explicitly says
`different_models_not_comparable`; same-model ratios remain checked.

All480 adjacent intervals are rejoined to exact native medians, dimensions,
fingerprints and actual N ratios. All528 native medians are required before
48 endpoint comparisons are formed: three families, two seeds, two orders,
two clocks and both predeclared low endpoints (1K/16K through1M). The exact
normalized-growth identity correctly uses separate medians. Complete66 input
fingerprints are reconstructed by `verify`; the endpoint helper itself reads
only those needed at its two low and one high endpoints. It does not claim to
validate every intermediate fingerprint in isolation.

Strict JSON/CSV parsing, complete identities, archive hash joins and final
small-file rechecks are coherent. `verify()` binds its own source before reading
the campaign and rechecks it after the arithmetic. The inherited assertion-based oracle now
refuses Python -O explicitly. Scope remains independent arithmetic and selected
raw/metadata hashing: it does not replace native receipt/environment/object,
certificate or full-work replay. The CLI uses an exclusive output directory,
retains failure status and writes all endpoint exact fractions. No new native
configuration, model choice rule, timing pool or performance acceptance gate
is introduced. Actual execution remains required before any result claim.

Reviewed SHA-256:

- `review_google_arithmetic.py`: `27b46116641b018e0f784e8ef865c2198d1a5565449a8fc3b1e9ee5f0b906696`
