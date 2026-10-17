# Root review of actual working-set code

PASS. I inspected the owned object disassembly and the actual linked call site, not only the C++ source.

## actual_shared_query_loop_call

Linked call 0x1000037bc targets shared wrapper 0x100006da8 with runtime helper, pair-buffer and count arguments, between monotonic clock reads.

## runtime_endpoint_buffer_loads

Object offsets 0x38 and 0x40 load both endpoints from the runtime pair buffer; 0xa4 advances by eight bytes and 0xa8/0xac control the runtime loop.

## actual_code_and_boundary_loads_from_both_labels

Object offsets 0x5c and 0x64 load two 16-byte label records using runtime IDs; both codes feed XOR and both boundary words feed the mask intersection.

## eligibility_and_assertion_semantics

Eligibility is loaded and branched at 0x1c/0x20, endpoint checks remain at 0x3c..0x54, and the ineligible branch calls the legacy depth helper at linked 0x100006f20.

## nonzero_xor_prefix_and_popcount_path

XOR/CLZ at 0x68/0x6c, conditional mask construction through 0x84, boundary intersection and CNT/UADDLV at 0x94/0x98 remain actual runtime operations.

## checksum_accumulation_retained

Object 0xa0 accumulates each computed answer and 0xb0 returns the sum; linked main compares it with runtime Q at 0x100003850 after timing.

## no_lto_constant_answer_or_size_specialization

The separate query_loop translation unit is noinline and all compile/link recipes disable LTO; the shared loop receives no width or fixture-specific argument and does not return a constant answer.

## no_work_or_phase_instrumentation

Both source translation units reject work/phase instrumentation and NDEBUG; build recipes enable no instrumentation and the hot disassembly has no counters, collectors, clocks or allocation calls.

The linked caller reads process CPU before monotonic time, calls the wrapper, then reads monotonic and process CPU time. It saves the real return value and checks it against Q; zero intervals still fail. The failed tiny gates were therefore a clock-resolution issue, preserved separately, not permission to accept zero durations. The corrected tiny fixture uses more queries; the full declared experiment is unchanged.

I also read the independently decoded import-stub proof and comparison of 187 nonrelocated object/linked instructions. The disassembler's nearest-symbol annotation for clock/assert stubs is misleading, so the review uses the actual import identities.

This is a controlled query-locality diagnostic. Hoisting eligibility, n and label base in the batch loop is valid but differs from a full solver call context. Requested-address coverage does not measure cache misses and does not identify a cache level, DRAM, TLB, core placement or whole-solver bottleneck. No performance conclusion precedes the capture.

Build SHA-256: 40471ea208e3b367d8bc39df8b0598b218a4c3f4c83770045db499023dd14408

Codegen record SHA-256: a1dfcdeefe762b814c776cec90386d4bb54a053475a9f25e8db317f81a950148
