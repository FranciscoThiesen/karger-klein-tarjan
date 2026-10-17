# Independent working-set actual-code review

**PASS for all eight required CODEGEN_CHECKS.** This review reads existing source,
13 build receipts, two owned disassemblies and the linked Mach-O bytes; it
launches no compiler, disassembler, solver or benchmark and imports no experiment
module. A small stdlib reader produced
[INDEPENDENT_INSTRUCTION_SOURCE_PROOF.json](INDEPENDENT_INSTRUCTION_SOURCE_PROOF.json)
(SHA-256 `0290f8515e811e04778a3b482c77103c3448953512922d511b36b364c51f5306`). It records exact source/raw/receipt hashes, selected words,
all187 matching nonrelocated instructions, and decoded import-stub names.

Build03 SHA-256:
`40471ea208e3b367d8bc39df8b0598b218a4c3f4c83770045db499023dd14408`.
Gate03 and codegen01 metadata are pass and name this build. All15 inspected
build/disassembly commands have actual exit0, confirmed empty groups, unchanged
stdout/stderr hashes and serial intervals within each campaign. Existing strict
controller reload remains root-owned; this note does not replace it.

## actual_shared_query_loop_call

The linked timed caller loads the actual helper pointer at `0x1000037b0`,
pair-buffer pointer at `0x1000037b4`, and runtime count at `0x1000037b8`, then
calls the single shared wrapper at `0x1000037bc -> 0x100006da8`. Monotonic
clock reads are at `0x1000037a0` and `0x1000037d4`; process-CPU reads surround
those at `0x100003780` and `0x1000037f8`. The wrapper is not replaced by the
known fixture answer. One common call site serves the runtime condition and
repetition loops. The source still validates and generates outside timing.

## runtime_endpoint_buffer_loads

Object `0x38/0x40` (linked `0x100006de0/0x100006de8`) loads left/right
32-bit IDs from the runtime pair pointer. It advances that pointer by8 at
`0xa4` and decrements runtime x2 at `0xa8`, with backedge `0xac -> 0x38`.
The loop is neither a constant count nor a repeated precomputed answer.

## actual_code_and_boundary_loads_from_both_labels

The eligible loop loads the label vector base once at object `0x2c`, scales
both runtime IDs by16 at `0x58/0x60`, and executes `ldp` at `0x5c/0x64`
(linked `0x100006e04/0x100006e0c`). Each load reads both uint64 fields of
its distinct endpoint record. The code words feed XOR; both boundary words
feed the intersection. No dense surrogate, copied label stream or constant
mask replaces these accesses.

## eligibility_and_assertion_semantics

Eligibility is loaded/branched once before the fast loop at object `0x1c/0x20`
(linked `0x100006dc4/0x100006dc8`). Hoisting this immutable test is valid.
The vertex-count load is `0x28`; both signed-negative and >=n tests remain
at `0x3c..0x54`, branching to the assertion path `0x19c`. Its call at
linked `0x100006f60` targets stub `0x100007354`, independently decoded from
Mach-O indirect symbols as `___assert_rtn`. The object relocation also names
that function, with production source line131.

If eligibility is false, object `0xe4..0x198` retains runtime endpoint loads,
the original reference member address and a real depth-RMQ call at `0x178`
(linked `0x100006f20 -> 0x100006f64`). That helper still contains endpoint
checks, first-visit loads, block division, microtable boundaries and sparse
middle lookup. Its invalid-input path reaches linked cold function
`0x100007200`, then the same assertion stub. This fixture is word-eligible;
retaining a general fallback does not claim it is dynamically exercised here.

## nonzero_xor_prefix_and_popcount_path

Object `0x68/0x6c` (linked `0x100006e10/0x100006e14`) performs actual XOR
and CLZ. `0x70..0x84` constructs the prefix mask and preserves both zero-common-
prefix and equal-code semantics with comparisons/conditional selects. `0x88/0x8c`
intersects both boundary words and the mask. `0x94/0x98` executes CNT/UADDLV
(linked `0x100006e3c/0x100006e40`). The fixture's known nonzero XOR/clz2 and
LCAdepth1 are not folded into this generic loop. All its guarded mask behavior
remains, including equal-code handling that this geometry does not exercise.

## checksum_accumulation_retained

The per-query population count is moved into an integer and accumulated into
x19 at object `0xa0` (linked `0x100006e48`); x19 is returned at `0xb0`.
The fallback result also enters that accumulator at `0x17c`. Main saves the
actual return value after the call, compares it to runtime Q at
`0x100003850`, and branches to the diagnostic failure path at `0x100003854`
on mismatch. Zero elapsed and CPU intervals are also rejected at
`0x100003858..0x100003864`, after all clock reads. Thus the newly informative
failure message did not remove checksum or positive-duration requirements.

## no_lto_constant_answer_or_size_specialization

All13 recorded build commands were read. Four compiles independently build
main/loop for native and sanitizer profiles, all with exactly one `-UNDEBUG`
and `-fno-lto`; both links also have `-fno-lto`. Native uses O3/march=native,
sanitizer O1 plus ASan/UBSan. The noinline declaration and definition are both
present, and the caller genuinely calls the separately compiled runtime loop.
No width argument or fixture geometry enters that TU. The eligible loop has
runtime count, endpoint and label loads, even though eligibility, n and label
base are validly hoisted. There is no size-specialized copy or constant sum.

## no_work_or_phase_instrumentation

No compile recipe defines a KKT_ENABLE instrumentation macro. Both diagnostic
TUs have explicit preprocessor rejection of NDEBUG, WORK and PHASE modes.
The complete eligible instruction loop has only domain checks, endpoint/label
loads, answer arithmetic, pointer/count updates and checksum accumulation—no
counter updates, TLS collector access, clocks or allocator calls. The fallback
matches the uninstrumented source operations. Assertions are enabled in both
profiles; production headers are hash-identical to the bound accepted build.

## Linked identity and limits

Across the wrapper, legacy query and relocated cold block, all187 nonrelocated
object words match their corresponding linked words exactly. Relocated calls
and strings were inspected separately. The linked disassembler's nearest-symbol
comments misleadingly call imports offsets from sysctlbyname; the stdlib Mach-O
reader identifies `0x100007354` as assert and `0x1000073b4` as clock_gettime,
so no claim depends on those nearest-symbol comments.

This validates the intended timed code, not a timing result. The batch context
permits eligibility/n/base hoisting and differs from the full solver's gather
context. Requested-address coverage is not measured cache behavior, and this
review does not identify a cache level, core placement, bottleneck or asymptotic
complexity. The complete declared capture and its paired anchors remain needed.
