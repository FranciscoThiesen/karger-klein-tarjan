# Whole-object control comparison

The retained-helper refactor did **not add executable work to the compared
normal paths** in these compiled objects. The whole helper and `kkt_internal`
have the same instruction words except for assertion source-line immediates.
The object does reorder three functions. This narrows the control question but
does not explain the observed timing differences by itself.

This inspection reads the existing `codegen01` listings and their already-built
Mach-O objects. It does not launch another disassembler, compiler, solver or
benchmark. `compare_existing.py` parses the relocation/symbol/string tables
directly, verifies every listed instruction word against the corresponding
object bytes, and compares functions at matching function-relative offsets.
`comparison.json` binds the inputs and script by SHA-256.

## Retained helper and caller

| Body | Old-depth object | Fresh reference object | Instructions |
|---|---:|---:|---:|
| `kkt_internal` | `0x18c4` | `0x18c4` | 537 in each |
| Retained helper | `0x2220` | `0x23ac` | 536 in each |

`kkt_internal` differs in one instruction, at relative offset `0x684`:
`mov w2, #366` becomes `mov w2, #377`. This sets the line-number argument for
the immediately following `__assert_rtn` call. The assertion checks that a
returned sample position indexes G. Its failure block is not entered in valid
successful executions. All other 536 instruction words match.

The retained helper differs in one instruction, at relative offset `0x73c`:
`mov w2, #83` becomes `mov w2, #128`, again immediately before `__assert_rtn`.
This assertion checks a successor walk's component/marker state. Its remaining
535 instruction words match, including the full minimum scan, selected-edge
emission, both successor walks, quotient construction and cleanup structure.

The old retained function is named `retain_parallel_step`; the fresh one is
`retain_parallel_step_policy<false>`. Relocations at the caller's two retained
contraction calls select those respective bodies directly. There is no extra
runtime wrapper-call instruction in the fresh caller. The comparison treats
these corresponding helper symbols as the same role, and resolves constant
strings by their contents instead of assuming equal symbol-table numbers.

All normalized caller relocation targets agree. All helper relocation targets
agree except its function-name string used by the assertion: at offsets
`0x724`/`0x728`, the PAGE21/PAGEOFF12 pair changes from
`"retain_parallel_step"` to `"retain_parallel_step_policy"`. The assertion
expression and source filename strings are unchanged. Allocator, vector-growth,
deallocation, exception and assertion-function relocations match.

This distinction matters: the existing disassembly command did not print
relocations. Its external `bl` instructions have placeholder targets pointing
back at themselves, and ADRP annotations reflect object addresses. Comparing
only printed absolute addresses would manufacture differences when a function
moves; comparing only raw `bl` words would hide changed call targets. The
direct relocation-table inspection addresses both issues.

## Whole object, not just the minimum loop

Both objects contain **13,820 text bytes, 3,455 instructions, 22 displayed
function bodies, 65 symbols, and 250 text relocations**. After matching the
corresponding retained helper, every function has the same instruction count.
Only three instruction words differ across all matched bodies:

| Body | Relative offset | Difference |
|---|---:|---|
| Public deduplicating Borůvka (`ltmp0` listing label) | `0xafc` | Assertion line 100 → 103 |
| `kkt_internal` | `0x684` | Assertion line 366 → 377 |
| Retained helper | `0x73c` | Assertion line 83 → 128 |

The public deduplicating helper is not selected by the optimized retained KKT
path. The function layout changes in exactly this region:

| Body | Old offset | Fresh offset |
|---|---:|---:|
| Retained helper | `0x2220` | `0x23ac` |
| Tuple-vector `emplace_back` helper | `0x2a80` | `0x2220` |
| Selected-ID/problem pair destructor | `0x2bcc` | `0x236c` |

The tuple-vector helper has 83 instructions; the pair destructor has 16. Their
combined 396 bytes (`0x18c`) explain the retained helper's shift. Their bodies
and normalized relocations match exactly. All other displayed function start
offsets remain the same. There is no net object text-size growth.

## What this does and does not establish

The finite control timing differences cannot be explained by a newly inserted
per-edge comparison, an extra indirection, a longer successor walk, or an extra
wrapper call visible in these particular object bodies. The successful-path
instruction sequences and semantic relocation targets match. The three changed
line constants belong to failure paths.

Function order, final link placement, instruction-cache/branch-predictor
interactions, allocator/address-layout variation and changing machine state
remain possible influences. This inspection does **not** measure any of them.
This whole-body comparison uses object files. The separate
[linked layout inspection](LINKED_LAYOUT.md) confirms that the helper
displacement survives linking, but does not measure its performance effect. Cold-block/string changes can also affect layout
without executing the changed instructions. Therefore neither “layout caused
the difference” nor “the difference is just noise” follows from this evidence.

Keep the fresh reference and unchanged old-depth timing controls and their
losses. The comparison supports treating their successful retained scan and
caller computations as equivalent, while leaving performance uncertainty
explicit. It does not justify replacing one policy's fresh durations with
another policy's historical results.
