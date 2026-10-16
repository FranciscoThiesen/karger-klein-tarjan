# Counts-only private LCA branch diagnostic

Prepared on 2026-10-16; no imports, mock tests, compiler invocations, native
executions or captures have been performed for this runner. Root chooses the
quiet release window after the packed-minimum Google campaign completes.
Installation does not change production sources or existing frozen evidence.
The original `RUN_DESIGN.md` and its review remain exact historical design
snapshots; this document describes the subsequently prepared orchestration.

## Question and scope

Count how often the private depth-only LCA follows its same-block,
adjacent-block and middle-block query paths, by logarithmic vertex-count bucket.
Retain construction sizes, query-weighted sizes and middle sparse-table levels.
This is an explanatory diagnostic, not an algorithm optimization or a timing
experiment. Its explicit recorder performs additional logarithmic loops and
overflow checks. Every retained elapsed/CPU field is raw provenance only.
No output of this package estimates a branch's latency, cache behavior,
causality or asymptotic complexity.

The primary identity is the accepted packed build record's exact hash, source
inventory and object inventory. Its pre-packed Git revision is not relabeled
as an accepted packed commit. The prerequisites must include that exact native
build, its completed 24-input work capture, exact native/sanitizer correctness
record, and the completed 24-curve Google capture whose candidate build joins
the same accepted build. The parent loaders revalidate their evidence. The
correctness record must bind the exact build path and digest and affirm known
empty process groups; a same-source gate from another build is rejected.

## Source and build boundary

The source overlay copies every inventoried accepted C++ source/header. Exactly
two relative paths differ: the private depth header is replaced with its
prepared observer version, and `common/lca_branch_diagnostic.hpp` is added.
The shared phase/work headers and unchanged diagnostic driver snapshots must
equal accepted bytes. The overlay is necessary because the verifier uses
quoted relative includes. No source or flag changes are applied in place.

Native off/on wrappers share the exact accepted seven non-verifier packed-work
objects and one freshly compiled wrapper object. Off also reuses the accepted
verifier object; on compiles only the overlay verifier with
`KKT_DIAGNOSTIC_LCA_BRANCHES`. The wrapper includes the recorder but never the
private LCA class. Its original main is the byte-identical driver snapshot,
included with its name changed. The original diagnostic main object is never
linked. Both wrappers therefore use the same accepted packed `kkt.o`.

The sanitizer profile rebuilds all eight solver units, using Apple-silicon
Clang 22, `-O1 -g`, address/undefined sanitizers, no sanitizer recovery and frame
pointers. Its on/off variants share seven non-verifier objects and the wrapper;
their verifier objects are separate. Work and depth flags remain identical;
packed dispatch is defined only in the KKT TU, observer dispatch only in the
on verifier TU. Leak detection is disabled, with explicit halt/abort settings.

Four standalone focused binaries use the independent three-class oracle in
native and sanitizer profiles, each with assertions and with `NDEBUG`. The
full-solver wrappers retain assertions. All executables have a checked 512 MiB
stack and arm64 Mach-O profile. The native compiler output and SDK must equal
the accepted build; the sanitizer compiler must identify Clang 22 and arm64.
Compiler/linker diagnostics are retained verbatim and require actual exit zero;
compiler/SDK/file/load inspection outputs have strict profiles.

The declared build has 44 owned commands: 16 compilations, eight links,
16 executable inspections and four compiler/SDK inspections. This is a
recipe count, not evidence that any command has run.

## Correctness gates

The correctness campaign has 40 owned executions:

- Four focused profiles. Each must report 300 trees, two no-query cases,
  740,040 pairs per policy across three policies, 42 caught negative cases,
  all three query paths, partial tails and levels 0 through 8. Exact stdout
  must match all four profiles; stderr must be empty.
- Twenty-four positive wrappers: three families times two graph seeds at
  1,024 vertices, native/sanitizer, observer off/on. Native and sanitized on
  sidecars must match exactly. Off must leave all 1,536 counter fields zero.
  The combined native-on smoke must actually observe all three query paths.
- Twelve expected-negative wrappers: missing argument and noncanonical
  repetitions return exactly 2 with the declared message; unsupported family
  returns exactly 1 with its declared message. Both policies and both profiles
  are checked. Stdout must be empty and no sidecar can survive.

The existing accepted full-solver correctness remains a prerequisite; it is
not relabeled as a new execution. New full-solver smoke checks external MSF
certificates and Kruskal results through the unchanged driver, all 65 original
work fields and both fingerprints against both archived packed-work records.
Native/sanitizer/original equality holds for each call, including warmup.
Only the focused test is run with `NDEBUG` in this package.

An expected negative keeps the original owned receipt marked `failed` with
the exact `RuntimeError('nonzero native exit')` and its real exit code. The
gate records that this particular failure was expected. It never rewrites a
failed native receipt into a passing one. A timeout, poisoned sampler, RSS
violation, unknown group exit, unexpected stderr or other exception fails the
campaign and forbids treating it as a passing correctness gate.

## Real linked-code review

Before full capture, root must archive a real source/linked-code review with
schema `kkt_lca_branch_codegen_review_v1`. There is no boolean CLI bypass.
It binds the exact diagnostic and accepted builds, full current package source
inventory, reused packed KKT object and its hash. Five artifact entries,
in `codegen_artifacts()` order, bind the native on-verifier object, accepted
off-verifier object, common wrapper object and on/off linked executables.
Each entry has `path`, `sha256` and `receipt`. The receipt must show an actual
owned zero-exit command:

```text
/usr/bin/arch -arm64 /opt/homebrew/opt/llvm/bin/llvm-objdump --disassemble --demangle --reloc ARTIFACT
```

Each raw disassembly must be nonempty, stderr empty, resource caps satisfied
and process group known empty. The five receipts must be serial, nonoverlapping
and ordered as `codegen_artifacts()` lists them. Bind the objdump executable, objects, binaries,
receipts and raw logs. `observations` must contain substantive written findings
for each of `CODEGEN_CHECKS`: three query hooks, construction hook, absence of
solver hooks with observer off, packed-object reuse and the two-call wrapper
scope. Inlining may remove a standalone hook symbol; reviewers must trace
linked instructions and source correspondence rather than infer dispatch from
symbol spelling. Two distinct named reviewers provide separate hashed written
notes. The record includes `validation: pass`, no error,
`native_process_may_still_be_running: false`, and `bound_sha256` covering all
prerequisite, build, correctness and review evidence. These are obligations for
future real review, not findings made by this preparation.

## Frozen count matrix and raw parsing

The full capture contains exactly 24 native-on children:

| Dimension | Values |
|---|---|
| Family | `leaf_hierarchy4`, `leaf_shuffled4`, `gnm_random` |
| Vertices | 1,024; 16,384; 262,144; 1,048,576 |
| Graph seed | 19,000,013 and 19,000,043 |
| Sampling seed | 3,001 |
| Solver calls per child | warmup 0 and counted call 1 |

G1 uses ascending sizes and G2 descending sizes, with the listed family order
inside each size. This reproduces the primary work screen and is not used for
performance claims. There is no automatic expansion or new Google campaign.

Each successful stdout must contain exactly three newline-terminated JSON
objects: two exact-schema original driver rows, then the sidecar. Duplicate
JSON keys, nonfinite values, wrong integer/bool types, missing or extra fields,
partial output, another instrumentation profile or other repetitions fail.
The parent work loader first validates original receipts/raw rows; only its
known annotation fields are projected away before handing the two complete
original-schema rows to the independent parser.

Both raw rows must match each other and their corresponding archived row on
all 65 counters, work proxy, dimensions and graph/topology fingerprints.
Sidecar construction totals equal the **sum of both rows** for LCA calls,
vertices, Euler entries and sparse cells. All three branch totals sum to both
rows' LCA queries. Per-bucket counts satisfy Euler identities, bucket bounds,
middle-level reconciliation and the supported positive-int domain. Empty
buckets and zero branches remain explicit. The sidecar is archived byte for
byte as the third stdout line, retaining the original stdout too. Derived
fractions and means use exact rational strings; zero denominators are null.
There is no division by two presented as an independent sample or object
lifetime reconstruction.

## Ownership, caps and reload

Every child uses the accepted bounded controller and `/usr/bin/arch -arm64`
where executable architecture matters. Ordinary children have 300 seconds and
12 GiB RSS; compilation has 180 seconds/4 GiB, links 60 seconds, profile
inspections 30 seconds. The build and correctness campaigns each have 3,600
seconds; full capture has 7,200. Each child deadline is capped by campaign
time remaining. Finalization and hash verification are included in the
campaign ceiling; a late finalization is written failed and raises.

Records retain each exact command, profile, real receipt, stdout/stderr hash,
sanitizer environment, deadline, RSS cap, exit/cleanup and interval. Build,
correctness and capture reload
reconstructs the entire schedule, requires serial nonoverlapping receipt
intervals contained in the campaign interval, exact duration/sample/peak
summaries, and complete clean-environment key coverage. Three unavailable
resource observations, dirty overrides and unknown native ownership fail.
Output directories are exclusive. A failed attempt remains failed and is
never reused or truncated. Reload recomputes all gate/sidecar summaries from
raw logs and rechecks every bound artifact. These full local checks require
the referenced original objects; metadata-only archives cannot replace them.

Prepared mock tests exercise schedules/recipes, positive and expected-negative
receipts, rejected overlap/out-of-campaign intervals, late finalization,
negative-exit continuation, smoke dispatch witnesses, both-call raw/sidecar
joins and exact build/error rejection. Parser tests separately exercise strict
schemas and arithmetic. Their preparation is not a test result.
