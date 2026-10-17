# Independent working-set diagnostic source review

**SOURCE PASS.** No diagnostic import, test, compiler, solver, timing or rendering
was executed by this reviewer. This binds all seven operational files and both
prospectus files through PREPARATION.json SHA-256 `ec00c26255dd87671f63b8f47639a738a18886e1d06d1220fa9c1f0f1aae5b3c`;
all declared hashes were re-read and matched. The actual production prefix
header also matched the manifest. Native and codegen gates remain unexecuted
for this preparation; this is not performance evidence.

The fixed perfect binary tree uses BFS heap IDs and retains both the full
production prefix helper and its original RMQ member, plus the complete directed
child graph. H22 gives 8,388,607 vertices. The first 21 splits consume two code
bits each and the final split one: maximum length43, checked at runtime. Left
endpoints are in the first leaf quarter and right endpoints in the second,
with width at most one quarter. Their LCA is depth1, XOR has exactly two leading
zeros, and the common-prefix boundary mask contains one edge boundary. These
facts are checked independently from the actual returned depth before timing.
All shifts/index arithmetic are within the declared H<=22, qbits<=20 bounds;
record size and production label layout have explicit assertions.

The separate-TU noinline query_loop receives runtime helper, pair pointer and
count, calls the actual inline production method and accumulates all answers.
No LTO, NDEBUG, work or phase instrumentation is allowed. There is no source
substitution of the known answer. Actual emitted object and linked call/loop
inspection remains mandatory: source structure alone cannot prove compiler
behavior. Eight named codegen observations plus two bound review notes must be
provided; eligibility, assertions and general query branches remain meaningful
review obligations even though this fixture always follows the word path.

SplitMix64 restarts from the same seed for each condition and consumes exactly
two words per pair. Only untimed masking changes the endpoint range. The 8MiB
pair buffer and maximum-width 2MiB coverage bitmap are allocated once, retained
and address-checked across the process; labels and all helper arrays also remain
live. Exact distinct endpoints are counted from the bitmap. Iterating selected
records in increasing address order makes last-unit deduplication sufficient
for virtual cache-line/page units, including both fields and straddling records.
The addressable 32W-byte range, actual16*unique payload, full label allocation,
fixed stream, actual system granules and virtual-address counts remain separate.
The latter are requested-address coverage, not hardware misses or resident bytes.

Four fresh processes cover both seeds and both orders. Target/anchor order
alternates by position+rotation and is balanced two each at every width. W64
anchors share the exact stream and endpoint coverage for their seed, including
the W64 target. Each condition has one warmup plus three timed calls:15 widths
*2 conditions*4 calls*4 processes=480 rows,120 warmups and360 timed calls. The
parser checks every row, exact schedule, schema/types, fixed process metadata,
stream repetitions, geometry and checksum. Cross-order seed/width digests and
unique counts must match; allocation-dependent coverage may differ by process.
All rows and both clocks are retained. Four processes do not imply360 independent
samples. The FNV stream digest is an identity check, not a cryptographic proof.

Wall timing surrounds only the wrapper; process CPU includes the two wall-clock
reads in the established nested-clock convention. Setup/generation/validation/
coverage are excluded. Width-dependent untimed clearing, validation and coverage
visits still precondition memory differently; a warmup does not prove identical
cache state or stationarity. Paired anchors and reversed orders help expose drift.
This controlled experiment changes reuse, translation and memory-level overlap
together. It cannot identify a cache level/core type, isolate one-load latency,
attribute the full-solver curve, establish an asymptotic class or rank MST algorithms.

The controller delegates accepted build/release replay to existing validators,
then binds this package. Both standalone TUs share flags and production headers.
Thirteen owned build commands construct native and ASan/UBSan binaries, validate
compiler/SDK/arm64/stack and bind all objects/binaries. Four small H2/H10 gate
executions produce32 checked rows with exact native/sanitizer stream joins.
Two owned disassemblies precede manual review and any capture. Source, prerequisite,
command, output and receipt hashes are replayed. Child300s/12GiB bounds, clean
environment proof, serial intervals, group exit and resource observations are
checked. The1800s recorded campaign interval excludes prerequisite preflight and
includes final rechecks. Late/failing finalization preserves a failed record.
No full end-to-end mocked build or measured gate success is claimed by the ten
prepared pure test groups; their declared schedule/type/drift/ownership checks
were reviewed without execution.

No source blocker remains. Preserve this preparation and review, run the existing
pure/native/sanitizer/codegen gates under root ownership, and retain any failed
large condition instead of silently adjusting sizes or deadlines.
