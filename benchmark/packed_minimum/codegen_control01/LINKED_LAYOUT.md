# Linked control layout

The retained helper's **396-byte displacement relative to `kkt_internal`
survives linking** in the exact two diagnostic executables used by this build.
The linked binaries also move the start of `__text` by eight bytes, so the
helper's absolute preferred-address difference is 388 bytes.

| Location | Old depth | Fresh reference | Fresh − old |
|---|---:|---:|---:|
| `__TEXT,__text` start | `0x1000041e4` | `0x1000041dc` | −8 bytes |
| `kkt_internal` | `0x100012400` | `0x1000123f8` | −8 bytes |
| Retained helper | `0x100012c78` | `0x100012dfc` | +388 bytes |
| Caller → retained helper distance | 2,168 bytes | 2,564 bytes | +396 bytes |

Both linked `__text` sections contain 102,632 bytes and declare four-byte
alignment. Both retained symbols have the weak-definition description flag.
The linked caller contains two direct AArch64 `BL` instructions, at relative
offsets `0x40` and `0x7c`, that target the corresponding retained symbol in each
executable. Thus this layout comparison concerns the actual linked helper
called by KKT, not an unused object-file body discarded during coalescing.

The preferred addresses have these low bits:

| Symbol | Old mod 16 / 64 / 128 | Fresh mod 16 / 64 / 128 |
|---|---:|---:|
| `kkt_internal` | 0 / 0 / 0 | 8 / 56 / 120 |
| Retained helper | 8 / 56 / 120 | 12 / 60 / 124 |

These are arithmetic address residues, **not assumed cache-line sizes**.
They are Mach-O preferred virtual addresses read from the file, not observed
runtime addresses. This analysis neither measures the instruction cache or
branch predictor nor establishes that layout caused the timing differences.
It also does not explain the eight-byte shift in the start of `__text`.
The current evidence makes final layout a concrete remaining variable, while
an independently balanced timing replica remains the appropriate first check
before considering an order-file/alignment control experiment.

`inspect_linked.py` reads the existing Mach-O section and symbol tables, verifies
both binaries against `.build/packed-minimum/build01/build.json`, and decodes
only immediate `BL` words in the caller extent already established by the
whole-object comparison. It runs no compiler, disassembler, executable, or
benchmark. `linked_layout.json` binds the exact binaries, manifest, script,
and prior comparison. It does not claim a complete linked-code comparison.
