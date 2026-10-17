# Independent prefix working-set design review

Reviewer `/root/packed_review`: **design/source PASS**, no blocker in the
prospectus. This is not a C++/runner review, build, test, timing result or native
release. No experiment imports, tests, rendering or native commands were run.

Reviewed prospectus SHA-256:
`36b1ba5a13d4f890feac61dc42dc6b31f1b2af1e116d56ae2c713c95a90ec995`.
The cited production prefix header matches
`e7a8d6db14a513b7760263d972fa89e98c3dd3cc53217f6d1c8846860b5955ed`.

For a perfect binary tree of height22, the first21 edge codes on any leaf path
have length2 and the final edge has length1: the exact leaf label length is43.
The first and second leaf quarters share root-left code00, then diverge in
the next code's first bit. Their code XOR therefore has highest bit61 and
64-bit CLZ2; the common prefix contains exactly one edge boundary. LCAdepth1
follows from both the independent tree geometry and the prefix proof. The
earlier informal44-bit statement was a safe upper bound, not the exact width;
the prospectus correctly uses43. All leaf indices, n=8,388,607 and Euler
length16,777,213 fit the represented integer domain; block size11 agrees with
the existing helper's formula.

Holding the full helper/tree alive at fixed height isolates a narrower effect
than growing the tree. The same runtime query wrapper, Q=2^20, 8MiB pair buffer,
assertion configuration, answer, eligibility branch and CLZ result are retained.
The actual emitted code still needs review to establish those loads/computations
survive optimization; source intent alone is insufficient. A separate-TU
noinline wrapper with no LTO is a sound design for that check. Wrapper/checksum
cost remains inside the measured loop and must not be called isolated LCA-load
latency.

The with-replacement random stream does not guarantee full window coverage.
At the largest width, approximately63% expected endpoint coverage is correctly
distinguished from the addressable32MiB label payload. Exact distinct endpoint,
line and page coverage outside timing should be retained. Line/page accounting
must use actual native granules and cover both fields of each16-byte record,
including its actual base alignment. These are requested-address counts, not
observed cache/TLB misses. The fixed8MiB pair stream itself competes with label
gathers; fixed background allocations and construction history also remain.

The fixed schedule reconciles to480 records: four crossed seed/order process
curves,15 widths, target plus W64 anchor, one warmup and three timed calls.
Because the width count is odd, reversing its order preserves width-index
parity; alternating with process parity gives each width two target-first and
two anchor-first processes. W64 target and anchor must share an identical
ordered endpoint stream. Repeated anchors for each seed should retain that
same digest. They can reveal drift but do not establish a fixed core, cache,
frequency, thermal state or simultaneous pairing.

Controlled target/anchor differences would support sensitivity to broadening
the accessed label set and reducing reuse in this setup. They cannot identify
a particular memory-hierarchy level, explain the entire KKT curve, or prove a
complexity class. Flat results would likewise be specific to this setup. The
prospectus correctly retains both native clocks, all widths and observations,
resource failures, sequential ownership, actual-code review and separate
small-input correctness/sanitizer gates. The estimated sub1GiB logical storage
is explicitly not an RSS claim. Any reduction in maximum size after a resource
failure needs a separately declared attempt, not silent deletion.

The C++ implementation, stream/coverage oracle, receipt parser, ownership gates,
compiler flags and actual assembly remain to be independently reviewed before
root decides whether to run the diagnostic.
