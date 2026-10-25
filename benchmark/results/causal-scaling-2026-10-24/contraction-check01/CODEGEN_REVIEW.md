# Root code-generation check

Native and ASan/UBSan self-tests both passed:12cases,3terminalcases,37kernelcalls,8negativecases. Both binaries are arm64. Build/check campaigns passed the continuous guard.

The linked native binary contains one degree_pass entry. The timed call at0x100002454 directly calls it; two other calls belong to self-test. Its scalar loop loads both endpoints, then their component IDs, compares IDs, and conditionally updates both degree entries. No vector clone, stride parameter, mode branch or address-specific dispatch occurs in this loop. The retained kernel-disassembly.txt is extracted exactly from the full disassembly. These checks establish the intended address-only intervention, not a processor stall cause.
