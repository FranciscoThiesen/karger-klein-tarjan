# Actual codegen review

After all eight listings exist, root and an independent reviewer must inspect both fresh policies' KKT objects and linked diagnostics in native plain and PHASE. Source-only review does not satisfy this gate. Describe actual instruction/dependency/call sites, sizes and any tradeoffs; absence of a symbol alone is insufficient.

Use this manual JSON schema with actual hashes only:

- schema: `kkt_fused_boruvka_manual_review_v1`; validation: `pass`.
- commands_sha256: exact commands.json; collection_sha256: codegen/stage.json.
- checks: exactly the eight keys below, each with substantive prose.
- notes and independent_review: distinct objects `{path, sha256, reviewer}`, with canonical paths and distinct reviewer identities.

Required keys:

1. `matched_selected_prefix_control_and_shared_objects`: fresh baseline retains the original two-call path; shared objects/main/verifier are exact and relevant profiles/guards remain.
2. `fused_dispatch_and_guard_closure`: actual KKT recursion selects fusion only for candidate; macro prerequisites and both early-return paths are identifiable.
3. `no_first_quotient_allocation_or_edge_population`: first quotient Edge allocation/population is absent; identify the actual surviving state/allocations rather than infer from a name.
4. `original_position_ties_and_mapped_successors`: packed low32 uses original positions; second endpoint/neighbor accesses traverse the first component map.
5. `selected_order_terminal_branches_and_root_fields`: separate ID appends and first/second termination preserve caller order; root-after-two writes retain their position.
6. `stable_final_remap_and_added_map_dependencies`: final stable output and composed map are present; retain added dependent-map loads/scans and any spills/code-size changes.
7. `unchanged_verifier_sampling_and_rng_continuation`: same selected verifier and downstream RNG/forest/filter continuation; no hidden layout, batch or prefetch change.
8. `honest_work_and_phase_scope_changes`: physical fused scopes and WORK source accounting match the independent four-delta contract; do not claim all65/all20 equality or unchanged minimum_scan scope.

The entry-count/proxy arithmetic comes from reviewed source and focused correctness, not a claim that an uninstrumented listing contains the WORK counters. Preserve all eight complete listings and receipts. A passed review enables correctness execution only; it does not release a measurement.
