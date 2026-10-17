# Correct the synthetic full-work fixture

The first root-owned execution of `test_full_work` ran eight groups and retained
three errors plus one failure. The four failures reached the unchanged common
raw validator's `wrong linked KKT counters` check. The synthetic fixture had
zero `kkt_calls` and zero `hash_insert_items`; a declared connected graph instead
requires positive calls, exactly `n-1` inserted forest edges, and zero hash
lookups. The deadline test consequently failed before its intended late-pass
check. This is a fixture failure, not evidence about a native algorithm run.

The patch only gives the fixture its input `n`, sets `kkt_calls=1`,
`kkt_vertices=n`, `hash_insert_items=n-1`, and explicitly retains zero lookups.
Both policies receive the same base work map; the existing prefix delta and
work-proxy calculation are unchanged. Every validator and every negative test
remains unchanged. The remaining common work bounds are satisfied by the
existing zero counters and the new vertex count. No test has been rerun here.

The original held package and installed files are untouched. `before/` contains
the exact original test; `attempt01/` preserves root's original stdout, stderr
and test record. After independent source review, root may archive this package
under a new provenance directory, verify the installed test still equals the
recorded before hash, replace only `test_full_work.py` with `after/`, then run
the pure suites into a new attempt directory. Preserve attempt01 and the
original preparation/review; this is a separate, explicitly recorded revision.

The new test source hash must be used by subsequent full-work captures. This
change does not alter frozen prefix production/native build inventory, source
objects, runtime policy, Google main, input generators, or any native gate.
