# Root actual fusion codegen review

PASS for correctness release only. Inspected source, complete plain fused helper, baseline emission and callers, PHASE hot paths and linked dispatches from all eight listings. Independent review agrees. No runtime/performance conclusion is established.

## matched_selected_prefix_control_and_shared_objects

Fresh reference caller has composed-helper calls1904/1940 (linked1000120a4/1000120e0); candidate1900 resolves to fused helper. Reviewed receipt/shared-object joins and selected guard profile. No verifier object substitution.

## fused_dispatch_and_guard_closure

The prerequisite macros require retained parallel edges, packed minimum and composed quotient mapping. Plain first-minimum free265c precedes C1 test2660 and min2 allocation26d0. Zero-crossing branch277c independently returns second_started=false.

## no_first_quotient_allocation_or_edge_population

Inspected the complete fused plain helper: 8n min1,4n S1,8C1 min2,4C1 S2, final-degree and compact arrays are present; only final16*x2 Edge reservation2d0c and emission2e38. PHASE37d0/38f4 agrees. There is no intervening first-quotient Edge population.

## original_position_ties_and_mapped_successors

Plain22a8..22b0 and2734..273c pack original edge position with signed-weight bias. Second scan maps original endpoints through S1 before comparing minima; second successor walks also map original endpoints through S1. PHASE3198..31ec confirms original-position low bits.

## selected_order_terminal_branches_and_root_fields

Candidate caller appends first IDs1918, checks second_started1920, appends second IDs1938, then tests final graph1940/194c. Source preserves root-after-two updates after second append. Those WORK stores compile out of plain/PHASE and require the correctness gate.

## stable_final_remap_and_added_map_dependencies

Degree scan skips S1-internal edges2c48 before S2 accesses. Final composition2d54..2d84 marks inactive entries minus1. Stable original-edge output2dc8..2e44 normalizes endpoints. Both policies outline emplace_back and spill endpoints; fusion adds bounds assertions. Helper frame256->304B, PHASE288->336B; caller544->512B, PHASE576->544B. Additional S1-dependent gathers and larger helper code are costs, not hidden.

## unchanged_verifier_sampling_and_rng_continuation

Standalone random_sampling complete object listings match byte-for-byte text in plain and PHASE. Actual linked verifier calls resolve to the same Edge overload from the unchanged object; candidate PHASE recursion targets its own kkt_internal. Source keeps p=1/8, filtering and recursive continuation. Ordered IDs/full RNG-state equality remains a runtime gate.

## honest_work_and_phase_scope_changes

Actual PHASE enters one fused contraction scope and separate minimum scopes (2aec/2bc8/3148), including second-minimum entry when C1>1 and x1=0. Four WORK fields and two phase counts intentionally change; source formula and independent focused oracle define them. Do not interpret logical contraction volume as physical traffic or claim all65/all20 equality.

Standalone sampling listing comparisons: {"reference": {"exact_listing_equal": true, "lines": 232}, "phase": {"exact_listing_equal": true, "lines": 322}}. A first ad-hoc comparison used an incomplete symbol prefix and failed before comparing; corrected qualified-name extraction found exactly one symbol per listing and exact equality. This was a read-only analysis correction.
