# Prospective correctness runner: independent source review

Reviewed `correctness.py` and `test_correctness.py` as source only during the
packed Google campaign. No imports, tests, builds or native commands were run.
This is not a completed correctness gate for the future candidate.

No source correctness blocker found. The runner requires the installed,
explicitly bound accepted packed parent and exact fresh build. It binds the
original and accepted packed oracle headers to their declared bytes, while
adding gate/test/suite sources to the broader evidence inventory. The build's
source inventory remains unchanged and exact for downstream prerequisite
comparison.

The execution matrix has 106 commands: 37 native and 69 sanitizer. Fourteen
positive executions cover three focused macro configurations per profile and
two full suites under each of two policies per profile. Full-solver native
objects are the reviewed build objects; sanitizer production objects are
rebuilt with the same policy-specific dispatch and work instrumentation. The
focused test directly covers six kernels. All profiles retain assertions,
native arm64 and the declared stack. ASan/UBSan use the stated leak-disabled
configuration.

The focused parser requires declared graph/key coverage, six calls per round,
a source-derived round ceiling, a bounded positive eligible-vertex total and
identical output across macro/profile configurations. The C++ independent BFS
oracle carries the exact local n-or-zero obligation. Full-solver comparison
requires identical graph identity, fingerprint and edge IDs, 64 exact counters,
and only a bounded increase in `contraction_vertex_visits`. It correctly does
not pretend this aggregate bound alone proves exact eligibility or dispatch.

The separate dispatch artifact requires the exact parent/build/source,
three actual uninstrumented objects/binaries, owned successful disassembly
receipts and raw bytes, six written observations and independently authored
notes. It has no command-line pass override. This is an archived manual
source/codegen judgment, not an automated semantic proof. Source/body
preservation, both KKT call sites, the new vertex pass and the output lookup
change still require actual inspection after build.

Each child uses the remaining campaign budget after source recheck, validates
the effective limits and successful empty process group, binds output bytes
and blocks continuation after resource-monitor failure. Exceptions leave a
failed gate with incomplete booleans. The overall matrix and elapsed ceiling
are checked before a pass is emitted.

Packaging follow-ups sent to both authors before any future freeze:

- Install both new correctness files and replace stale statements that the
  gate is unimplemented with its actual prepared-but-unrun status.
- Bind the mandatory CODEGEN.md contract in the companion runner inventory.
- The mocked child-environment test now includes the requested nonempty-CC
  mutation and requires rejection before appending a successful command.
  This addition was source-reviewed but has not been executed.

The companion capture runner's campaign-interval/serial-proof gap and CODEGEN
inventory omission have since been repaired and source-reviewed. Those
prospective fixes do not alter any currently frozen packed evidence.
