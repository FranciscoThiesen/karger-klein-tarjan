# Independent prospective branch runner review

2026-10-16, reviewer `/root/packed_review`.

**PASS for source/design after corrections.** No imports, mock tests,
compilation, disassembly, native execution or rendering were performed.
This is not a build, correctness or capture result.

| File | SHA-256 |
|---|---|
| `run.py` | `e645a01ffd85d975fbe2f01232164ed21021992e6112962f35ffa4faa65a0754` |
| `test_run.py` | `45aba6617466a230e1ce1357b652f81d9bfe1497ae3ce2fa186c33c9649f35b3` |
| `PROTOCOL.md` | `a85a92c7f19262df0d597835e1f1375a8c2e60fef95f33964c212b6c0cd24919` |
| `INSTALL.md` | `f981cc2f0eda4bd356c93a3a9c5abd251fec088f7b845e0c6c195bc51c40ec65` |

Corrections made during review:

- A finalization deadline guard now turns a late proposed pass into a retained
  failed record and raises. The ceiling covers parsing and hash rechecks after
  the final child, not merely child execution.
- Receipt validation checks duration, sample count, peak and complete required
  clean-environment key coverage. Zero observations remain allowed for very
  short children, with the independent known-empty-group proof mandatory.
- The focused/wrapper and parser source reviews are part of the bound package.
- The five external code-generation receipts must be serial and nonoverlapping
  in declared artifact order. Campaign containment is correctly stated only
  for build, correctness and capture, rather than inventing a codegen campaign.
- Pure fixtures now cover overlay drift/extra files, object/build/review
  binding failures, a hash-updated overlapping codegen receipt and late
  finalization. These fixtures have not run.

## Identity and overlay

Prerequisites strictly reload the accepted packed build/work and completed
Google capture and join their exact build path/digest. The accepted native
correctness record must affirm its original successful native/sanitizer state,
empty groups and exact source/build identity; its bound artifacts are retained.
No older pre-packed revision is presented as the accepted packed source.

The two archived packed-work records are selected by the complete identity and
repetition 0/1 after strict parent capture validation. Only then are augmented
loader annotations projected away to produce the exact original raw schema.
The separate parser checks both rows, all 65 work fields and fingerprints.

The overlay copies inventoried native source/header bytes, validates the
original and shared-header snapshots, and requires exactly the declared depth
header replacement plus added recorder header. Extra files and unrelated
changes fail. Quoted relative includes resolve within this copied tree.
Frozen production files remain untouched.

## Recipes and native ownership

The deterministic 44-command recipe uses four native compilations, twelve
sanitized compilations, eight links and twenty profile inspections. Native
on/off share seven accepted packed-work objects plus the new wrapper; off uses
the accepted verifier and on compiles the overlay verifier. Sanitized variants
rebuild every solver unit, sharing only consistently sanitized objects. The
observer macro appears only in the on verifier TUs; NDEBUG only in the two
standalone focused test profiles. Every executable has architecture and
512-MiB stack checks. Compiler/linker diagnostics are retained and actual zero
exit is required; profile inspection outputs stay strict.

Every child uses the accepted owned launcher. Positive and intentionally
negative receipts have distinct exact exit/error expectations. Expected
negatives retain failed receipts and cannot swallow timeouts or unknown-group
errors. Cleanup identity, known direct and group exit, resource observations,
caps, environment and immutable stdout/stderr hashes are checked. A poisoned
or uncertain owner forbids continuation. Child deadlines use remaining
campaign time; reload reconstructs commands and serial campaign intervals.

## Gates and observations

The 40-execution correctness plan is complete: four focused profiles, 24
native/sanitizer on/off smoke calls and 12 expected negatives. Successful
focused stdout is identical across profiles. Smoke sidecars compare exactly
between native and sanitizer; off counters are all zero, and native-on smoke
must observe all three query branches. The future 24-input capture keeps the
declared families, sizes and seeds, always both warmup and counted calls.

The codegen prerequisite binds the exact verifier/wrapper objects and linked
executables, real owned disassembly receipts, tool hash, reused packed KKT
object and two substantive reviewer notes. It requires written observations
for each hook and isolation property; these remain human source/instruction
judgments, not semantic facts proved by string length or symbol matching.
No CLI boolean substitutes for the required artifacts and review.

Raw sidecars are retained byte-for-byte as the third stdout line. Reload
reparses all stdout and recomputes summaries, checks exact whole-invocation
joins to both work rows, enforces all empty buckets and integers, and rechecks
bindings before success. Partial matrices and late/failing attempts cannot
be labeled pass. All elapsed/CPU values are unusable as timing evidence.

The eleven prepared runner mock groups and nine parser groups are source-
reviewed, unexecuted fixtures. Installation, pure test execution, actual
build/sanitizer gates, linked-code review and the full diagnostic remain
future root-owned steps in a quiet window.
