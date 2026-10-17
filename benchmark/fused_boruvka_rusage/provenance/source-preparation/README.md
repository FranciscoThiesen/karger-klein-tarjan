# Source-only two-round contraction fusion

This package is an uncompiled, unexecuted experiment against selected prefix production `031062b944b6d060b7549f2d1a0925c8343e5d20`. The inspected prefix worktree HEAD `883be8c0b7723fc9e0d5aefb51fb84c28c6fe5bf` has the same production bytes. Nothing has been applied to a worktree. Root alone will create the separate branch and run a reviewed finite gate.

`two_round_fusion.patch` adds one unconditional helper/result type and a KKT-only opt-in caller branch, `KKT_EXPERIMENT_FUSE_TWO_CONTRACTIONS`. That macro requires retained-parallel, packed-minimum and composed-quotient policies. Deleting the additions recovers both original files exactly. The public deduplicating Boruvka path and existing retained helpers remain unchanged.

The helper returns `retained_two_step_result { edges1, edges2, reduced, second_started }`. It never constructs the first quotient vector. Instead it derives second-round minima by reading original records through the first component map. Low32 of a second minimum is always the **original record position**, not an external ID or virtual quotient position. Stable-subsequence order makes the minimum and mutual-endpoint tie rules equivalent. Inactive first components are skipped during second component numbering, and become −1 only in final composition. Original first-internal edges are excluded before any second-map access. Only the final quotient is materialized in original record order with normalized endpoints.

The first minimum buffer is destroyed before second-state allocation. The second map is allocated only after a nonempty virtual quotient is found. First termination returns `second_started=false`; the caller appends only edges1 and leaves root-after-two fields untouched. Otherwise it appends edges1 then edges2, sets root-after-two fields, and takes the original final-quotient early return. The edges1 append occurs after the fused helper returns, so allocation/deallocation timing and phase attribution need not match the original two-call caller, even though ordered IDs do.

The independent helper oracle lives under `focused/` and is prepared separately. It compares both selected-ID sequences, termination stage, full final problem metadata/ordered records and immutable input against two original calls and an independent argmin/BFS construction. Helper-only loops, repeated IDs and ties preserve existing compatibility; they do not broaden the selected experimental full-solver domain of loop-free inputs with distinct IDs and distinct represented weights. No focused or full gate has been executed from this package.

## Work and phase contract

Let C1 be the raw first component count including inactive components, x1 its crossing-record count, k1 the active first component count, and C2 the second component count over those active components. Counts come from the independent oracle, not from candidate counters. Candidate-minus-baseline deltas are:

| Branch | Edge visits | Vertex visits | Initialized slots | Edge materializations |
| --- | ---: | ---: | ---: | ---: |
| C1≤1 | 0 | 0 | 0 | 0 |
| C1>1, x1=0 | −m | −n−C1 | −C1 | 0 |
| x1>0, C2≤1 | −m−x1 | C1−2k1−n | −2k1 | −x1 |
| x1>0, C2>1 | m−3x1 | C1−3k1 | −2k1 | −x1 |

These are the four changed fields `contraction_edge_visits`, `contraction_vertex_visits`, `initialized_slots` and `edge_materializations`. The other 61 fields retain the same logical trajectory. In particular, contraction call/input/output summaries retain logical virtual-quotient volumes; they do not assert that the first quotient was stored. Physical visits count every inspected original record, including records later skipped. The general fused path performs 4m edge inspections versus 3m+3x1, so low-x1 cases can increase work and remain in the oracle. There is no threshold or fallback policy.

There is one actual contraction scope per fused helper, versus one or two original scopes. A second actual minimum-scan scope runs whenever C1>1, including the x1=0 discovery path. Thus the two intentional phase-entry changes are contraction (−1 when second_started) and minimum_scan (+1 only when C1>1,x1=0); the other 18 entries remain equal. Moving first-activity discovery into minimum_scan changes exclusive phase meaning. Future measurements must retain combined contraction+minimum_scan and total time, not compare exclusive minimum_scan as an unchanged operation.

The frozen scaling validator's `contraction_edge_visits <= 3*contraction_edges` is unsuitable for low-x1 fusion cases. A future candidate-specific capture validator needs a separately reviewed truthful bound (the physical scans satisfy ≤4 times logical contraction_edges); preserve the old validator and all raw observations. Full correctness parsing does not impose that old bound. No validator is modified here.

## Storage and prospective validation

On the pinned 16-byte Edge layout, x1 populated Edge records and their intermediate vector allocation disappear. During the second nonterminal phase the candidate's map/minimum payload is `4n + 12C1 + 8C2` bytes, versus `12k1 + 8C2` in the old second helper, which also retains `16x1` first-quotient payload. Final `16x2` output and selected-ID buffers are common. This accounting excludes allocator overhead, capacities beyond exact reserves, caller result storage and unrelated live recursion. It gives no universal RSS or peak-live reduction for isolate-heavy inputs. Extra dependent map reads and original-edge rescans are explicit costs.

The finite execution plan will reuse matching selected-prefix non-KKT objects and existing full/retention/certificate and private sequence/RNG fixtures. It must run native and sanitizer helper/solver checks, native/sanitizer all65 equality within each policy, exact61 across policies, three missing-prerequisite compile rejections, and actual KKT/linked disassembly review before timing. Full solver formulas require independent per-invocation geometry if an aggregate exact-delta claim is later desired; merely comparing observed changed fields is not that proof. Existing expected-linear sampling assumptions remain unchanged only after exact final graphs, IDs/order and RNG trajectory are established.

No production tuning, new runner framework, build, test, disassembly, benchmark or performance claim is part of this preparation.
