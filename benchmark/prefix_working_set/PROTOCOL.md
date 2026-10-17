# Prefix query working-set diagnostic

Prepared source only. No test, native build, sanitizer run, emitted-code review,
timing or result is claimed. Root owns execution after the existing serial
campaigns. The separate reviewed prospectus is preserved under provenance.

This adds a diagnostic, with **zero production edits**. It calls the actual
`prefix_label_depth_lca::query_depth` from one noinline wrapper in a separate
translation unit; the method itself can inline. Both translation units use
`-UNDEBUG -fno-lto`, with no work/phase instrumentation. Native uses the accepted
AppleClang compiler, SDK, `-O3 -march=native`; ASan+UBSan uses the existing LLVM22
toolchain and `-O1 -g`. The entire original helper and directed child graph stay
alive throughout each process, including its fully built legacy depth RMQ.

## Fixed declaration

- Perfect binary tree height22,8,388,607 vertices and16,777,213 Euler entries.
  Exact longest prefix label43 bits; actual eligibility and length are checked.
- Q=1,048,576 runtime pairs in one reused8MiB buffer. SplitMix64 resets to the
  same seed for every buffer: two words per pair, then an untimed width mask.
  Two windows start at the first and second leaf quarters; widths2^6 through2^20.
  All pairs have LCAdepth1, nonzero XOR with leading-zero count2, and the same
  intersected top boundary bit. Every pair is checked before timing.
- Each target width is paired with an identical-seed W64 anchor. At W64 target
  and anchor streams coincide. One warmup and three timed calls per condition.
  Calls sum actual answers and explicitly check checksumQ after each timer.
- Four fresh processes: seed19000013 ascending/descending, then seed19000043
  descending/ascending. Target/anchor first alternates by width position plus
  process rotation0..3, giving two of each ordering at every width.
-480 records:120 warmups,360 timed. Keep all clocks, losses and failures. Do not
  bootstrap the nested calls or treat these four processes as many independent
  samples. There is no performance-dependent stop or favorable-size filter.

Elapsed `CLOCK_MONOTONIC` surrounds only the wrapper call. Process CPU surrounds
that interval and its two wall-clock reads, matching the established nested
clock convention. Neither includes generation, validation, construction or
coverage counting. Retain both clocks separately. Setup and constructor wall
durations are metadata, not part of query timing; owned receipts retain sampled
whole-process RSS, not a constructor-only peak.

`prepare` validates every endpoint pair and calls the actual method outside
timing in addition to checking its two production label words. It counts exact
distinct endpoints using one maximum-width byte bitmap allocated at setup and
retained throughout the process (2 MiB in the full declaration). Each condition
resets only its needed prefix outside timing; no per-condition allocation occurs.
Actual ordered-stream FNV1a64 (explicit
little-endian uint32 endpoint bytes) is a deterministic identity check, not a
cryptographic proof; all sources/binaries/logs have SHA256 bindings. Every W64
anchor has the same digest and endpoint coverage for a seed. Opposite orders
must agree on every seed/width digest and distinct endpoint count.

Report addressable32W separately from actual16×unique endpoint bytes. Read
`hw.cachelinesize` inside the native arm64 child and page size through `sysconf`;
count requested virtual line/page units covering **both fields of every distinct
16-byte record**, using actual addresses and alignment. Preserve the actual
granules and base addresses. These are address counts, not measured misses,
resident bytes, cache contents or a peak working set. The fixed8MiB endpoint
stream can still interact with gathers and cache occupancy.

## Gates and owned execution

The standalone build binds/replays the accepted prefix build and root's already
written prefix release, including its original full-solver correctness and
completed native captures. It does not change or replace those records. Exact
source inventory includes this package and the existing validators; original
production headers remain bound by the accepted build.

The build recipe has13 owned commands: two compiler versions, SDK query, and
two compiles/link/file/otool per profile. No production objects are relinked.
The native and ASan+UBSan gate has four owned executions: each profile runs H2,
Q65536,W1 and H10,Q4096,W64..256. Both use one warmup and one measured/checksummed
call per condition:32 raw records total. These gate timings are not performance
results. Exact endpoint digests and geometry join across native/sanitizer
profiles; addresses and clocks are allowed to differ.

Collect two owned disassemblies of the **native loop object and linked binary**
after that gate. Root and an independent reviewer inspect actual loop/call
instructions before a capture. Required observations are listed in
`run.CODEGEN_CHECKS`: endpoint loads, production label fields, eligibility and
assertion behavior, XOR/prefix/popcount, checksum, actual shared wrapper calls,
and absence of instrumentation, constant-answer folding or specialized loops.
Valid hoisting/unrolling is allowed. Static instruction inspection cannot
establish dynamic cache misses or core placement. The manual review artifact
names exact build/codegen hashes, concrete written observations and both review
notes; a command-line pass boolean cannot bypass it.

Every command uses the reviewed owned process controller and a clean toolchain
environment. Native/compiler invocations use explicit arm64. Each child is
capped at300s and12GiB. Each of build/gate/codegen/capture has a1,800s serial
ceiling for its recorded campaign interval, which starts after prerequisite
replay and includes final hash rechecks. Preflight/replay time is outside this
interval. Child deadlines are capped by the recorded time remaining. Serial receipt
intervals, raw log hashes, resource observations and confirmed process-group
cleanup replay on load. Failed/late finalization writes a failed record. Never
drop a failed largest point or silently relax limits; any new bound requires
a separately declared attempt. No concurrent native workloads or rendering.

## Future commands and review record

Keep this package as a separate directory; it may later be copied to a new
`benchmark/prefix_working_set` directory after confirming no path collision.
Do not copy any header into a production directory. Preserve original prep and
review notes in provenance. Run pure tests only after root releases a quiet
window:

```
python3 -m unittest discover -s /path/to/package -p test_run.py -v
python3 /path/to/package/run.py build --parent-build /absolute/prefix/build.json --release /absolute/google-release01.json --output /new/build01
python3 /path/to/package/run.py gate --build /new/build01/build.json --output /new/gate01
python3 /path/to/package/run.py collect-codegen --build /new/build01/build.json --gate /new/gate01/gate.json --output /new/codegen01
```

The root-written review has schema`kkt_prefix_working_set_review_v1`,
validation`pass`, exact`build_record/build_sha256` and
`codegen_record/codegen_sha256`, a`checks`mapping with every CODEGEN_CHECKS name
mapped to a substantive observation, and`notes`mapping `root` and `independent`
to `{path,sha256}`. It is written only after actual reviews. Then:

```
python3 /path/to/package/run.py capture --build /new/build01/build.json --gate /new/gate01/gate.json --review /new/codegen01/review.json --output /new/capture01
python3 /path/to/package/run.py check --capture /new/capture01/capture.json
```

The10 prepared pure groups exercise schedule balance, exact row/schema/type
checks, stream joins, gates' small runtime dimensions, explicit build flags,
environment/resource receipt proof and late/overlapping campaign rejection.
They do not replace actual C++ compilation, sanitizer execution, codegen review
or the full native capture; no end-to-end mocked build is claimed.

## What the result could establish

Compare per-process target/anchor ratios on each clock, plot actual touched
payload/line/page counts, and retain all repeated anchor times to expose drift.
Broadening the accessed label set/reducing reuse may increase measured query
cost even with one fixed helper and query path. A repeatable effect supports
that controlled locality mechanism; a flat result bounds it in this setup.
The intervention changes reuse, translation and memory-level overlap together.
It cannot identify a particular cache level, isolate one-load latency, prove
the cause of KKT's whole-solver curve, estimate asymptotic complexity or justify
a production change. This is not a Google Benchmark run or an MST comparison.
