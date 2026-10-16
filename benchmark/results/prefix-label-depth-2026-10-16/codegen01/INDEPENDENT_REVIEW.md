# Independent prefix-label source and actual codegen review

PASS for the eleven source/codegen requirements; no blocker found. Reviewer:
`/root/packed_review`. This review read the ten already-collected owned
object/linked disassemblies and their receipts, build metadata and exact source.
It launched no native command, imported no prepared module and ran no test.
Small stdlib instruction comparisons and source/hash checks are recorded in
`INDEPENDENT_INSTRUCTION_SOURCE_PROOF.json`, SHA256
`c131cb73f2b837112a8f84cccf24f19bb929dde0b6f14a3b1bd32f2245655c63`.

The bound parent is composed/depth
`92ff6eb3e4cc33e1d082f0b05f1985465314aa23`; build is
`.build/prefix-label-depth/build01/build.json`. All ten disassemblies have actual
exit 0, empty stderr, serial owned receipts and matching raw/artifact hashes.
Runtime correctness, exact work deltas and phase counts remain subsequent gates.

## Source and controls

**old_depth_body_preserved.** The depth header is byte-identical to the bound
parent. Removing precisely the three prefix conditional additions recovers the
parent verifier source byte for byte. Independently comparing all 7,537
instruction words of the old-parent and fresh-reference verifier objects finds
only two differences: assertion source-line immediates at `0x731c` and `0x7344`
change from 545 to 555. Corresponding depth constructor, precompute and query
bodies are instruction-word identical between reference and prefix objects:
90, 631, 82 words in plain mode and 90, 724, 82 in phase mode. This compares actual
instructions, not only exported names.

**composed_parent_kkt_preserved.** KKT source and its composed helper match the
parent bytes. Every non-verifier object hash matches between reference and
prefix for plain/work/phase builds; KKT hashes are separately recorded in the
sidecar. The build recipe retains packed and composed flags on the KKT TU and
adds the prefix flag only to the candidate verifier TU. No sibling experiment
or assertion-profile change is included.

**controls_no_prefix_dispatch.** Old-parent/reference plain and reference phase
linked verifier paths call the ordinary depth constructor/query and contain no
prefix helper. Their tuple wrapper reaches the ordinary tuple template, and
the Edge overload's direct and tuple-conversion paths reach that same policy.
The sidecar records exact linked calls for all five inspected variants.

## Both selected paths

**both_verifier_overloads_select_policy.** The tuple overload invokes its
`verify_tree_marks<tuple>` instantiation; the Edge overload contains its direct
instantiation and a tuple-conversion path. Actual plain linked calls from the
tuple helper are old-depth construction at `0x10000b2dc`, label preparation at
`0x10000b300`, and fallback query at `0x10000b540`. The Edge direct body has the
same sequence at `0x10000d000`, `0x10000d024`, `0x10000d558`; its conversion path
also targets the inspected tuple helper. Phase linked sequences are respectively
`0x10000902c`/`0x100009058`/`0x100009428` and
`0x10000b4dc`/`0x10000b508`/`0x10000c174`. These targets resolve to the actual
retained constructor, prefix preparation and retained query bodies.

**retained_depth_constructor_unconditional.** In each helper-construction path,
the old constructor returns before label preparation is called. Plain object
call pairs are `0x1710` then `0x1734`, and `0x3434` then `0x3458`; phase pairs
are `0x1b4c` then `0x1b78`, and `0x3ffc` then `0x4028`. No eligibility branch
bypasses the reference build. Source member initialization and the inspected
old constructor/precompute agree with this order.

**word_query_xor_prefix_and_boundary_rank.** Both overloads load two 16-byte
records by endpoint index. The plain object XOR cores begin at `0x192c` and
`0x3944`; linked counterparts are `0x10000b4f8` and `0x10000d510`. Phase cores
begin at `0x1f00` and `0x4c4c`; linked at `0x1000093e0` and `0x10000c12c`.
All four 14-word XOR-through-result cores exactly match their linked instruction
words. Each performs XOR, CLZ, mask selection, both boundary ANDs and NEON
`cnt.8b`/`uaddlv.8b` population count. The common-prefix-zero case selects zero;
XOR-zero selects the all-ones register. Thus padding-identical labels retain
the boundary intersection, while divergent labels count only completed common
edges. Source guards keep C++ CLZ and shifts defined; the emitted ARM CLZ and
conditional selects implement those guarded results, including zero/full width.

**whole_helper_eligibility_and_overflow_fallback.** Query entry loads the one
helper eligibility byte, not a per-node partial-label flag. In plain object
code, tuple `0x18dc`/`0x18e0` and Edge `0x38f4`/`0x38f8` select the word path or
fallback. Fallback calls at `0x1974`/`0x398c` resolve in the linked binary to
`depth_lca::query_depth` at `0x100010254`; phase fallback resolves to
`0x10000f3f8`. The encoder records maximum used width and clears eligibility
when it sees 65 (`0x6a3c`–`0x6a54`). The used>64 and remaining-width comparisons
at `0x6b34`, `0x6bac`, `0x6bb8` precede label shifts. Overflow supplies zero
record words and 65 to the recursive call; the common child call and sibling
advance remain at `0x6acc`–`0x6af0`. Later descendants and sibling branches are
still visited. Queries cannot combine a valid partial label with an overflowed
one because the whole helper falls back.

## Construction, accounting and phases

**two_label_traversals_and_scratch_lifetime.** Plain prepare_labels assigns
records, allocates/zeros 8V bytes of weight scratch, sets eligibility, calls
leaf_weights at `0x5174`, then encode at `0x5198`, then deletes scratch at
`0x51a8` before returning. The actual leaf pass accumulates child weights,
skips only the parent, substitutes 1 at a leaf and stores one weight. The
encoder stores the two record words, forms aligned interval codes, appends
one edge boundary and recursively visits every child. Their 47-word and 136-word
bodies are exactly identical between plain and phase objects. Native starts
are `0x6934`/`0x69f0`; phase starts `0x7ecc`/`0x7f88`. Existing valid-tree and
recursive-stack assumptions are retained; this is not a general cyclic-graph
validator.

**single_query_charge_in_each_mode.** This requirement is established from the
bound source because these plain/phase objects compile out work counters.
The ineligible branch returns the old query before the local increment; the
eligible branch increments once. The old query itself increments once. No
query is removed for a self-loop; request/scatter handling remains unchanged.
Actual equal lca_queries counts remain required in the work gate.

**exact_three_two_vertex_work_charges.** Bound source adds exactly 3V logical
initialized slots (two record fields plus one scratch word) and one node-visit
charge in each of the two complete traversals, exactly 2V. Overflow does not
short-circuit either traversal. Legacy preprocessing and its lca_calls charge
remain unchanged. Therefore 63 fields stay equal and the two declared deltas
are +3V/+2V on successful valid-tree construction. This is a source proof;
focused/full-solver runtime accounting is still required. Logical slots are
not byte counts: the implementation retains the old RMQ and adds 16V persistent
bytes plus 8V temporary weights.

**two_sequential_lca_build_phase_entries.** In prefix-phase prepare_labels,
object `0x64bc` selects phase 11 and `0x64c4`–`0x64cc` increments its call slot.
The unchanged depth precompute separately selects 11 at `0x6828` and increments
at `0x6830`–`0x6838`. The common phase header confirms lca_build is enum 11 and
its call slot is 11 × 56 + 8 = 624 (`0x270`). The old precompute completes its exit
accounting before the constructor returns and preparation begins. In the label
scope, scratch deletion at `0x656c` precedes its ending clock at `0x6574` and
previous-phase restoration at `0x65b0`–`0x65b4`. The two scopes are sequential,
not nested with each other. Reference phase has only the old precompute entry.
Later captured calls must show candidate lca_build exactly twice reference;
all measured duration must remain, without division by entry count.

The fast word sequence is inlined while the old RMQ query remains out of line.
Any future improvement includes this call/inlining and layout difference along
with the representation change. Inspection alone establishes neither dynamic
mode frequency nor a speedup, linear time fit or cache/hardware cause.
