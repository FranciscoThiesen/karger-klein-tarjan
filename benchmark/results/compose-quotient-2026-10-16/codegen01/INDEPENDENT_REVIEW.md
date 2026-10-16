# Independent composed-map dispatch and emitted-loop review

2026-10-16. Reviewer: `/root/packed_review`. **PASS for the six required source
and codegen checks.** I inspected the three existing ARM64 disassemblies,
relocations, owned receipts, build metadata and production source. I launched
no compiler, objdump or solver. Small stdlib text comparisons corroborated the
manual review. This is not a native correctness or performance result.

The accepted parent is `4f5773081e427f98aca41fb094c9e7800ecb288f`.
The reviewed build record is `.build/compose-quotient/build01/build.json`,
SHA-256 `75df4378f8a0699dc4f7e185babe0f5c7bce4d5d1246d53a1f3e4e031aba5c5a`.
Its three uninstrumented variants use the same arm64 Clang C++17/O3/native
configuration and retain-parallel, edge-view, compressed, eighth, depth and
packed flags. Only the composed KKT TU adds COMPOSE. Object maps confirm that
only kkt.o differs; the other solver and driver object contents agree. The old
control's KKT source/header come from the bound parent snapshot. These records
are evidence to be revalidated by the gate, not a substitute for that reload.

## Six required checks

1. **`packed_body_preserved`** — The entire original
   `retain_parallel_step_policy<Packed>` template is byte-identical to the
   parent snapshot. The new helper is a separate function, and the shared
   false-policy wrapper remains unchanged. The current header hash is
   `68ad802cfdffbd45e1cac3f9aba919222be729405a9b0b266c454ed638d857f0`;
   the accepted header is
   `67848070e9732aeedea6a437c3a8023897245432db06b9d1032c4766a41911bb`.

2. **`both_kkt_calls_select_policy`** — In all three objects, KKT's two calls
   are at `0x1904` and `0x1940`. Both relocations in composed-reference name
   `retain_parallel_step_compose_quotient_map`; both in reference-reference and
   old_packed-reference name `retain_parallel_step_policy<true>`. The argument
   setup identifies the first original problem and then the first quotient;
   the existing empty-quotient guard remains between calls. This verifies
   actual emitted dispatch, not merely the presence of a candidate symbol.

3. **`packed_minimum_scan_preserved`** — The 26 instruction words from
   reference `0x22bc` through `0x2320` are exactly equal to the candidate words
   at addresses +12 bytes (`0x22c8` through `0x232c`). They construct the signed
   cost/index key, read each endpoint's packed minimum, compare unsigned, and
   conditionally store the key. No old-edge-weight indirection is reintroduced.
   Surrounding code is not byte-identical: candidate stack frame is 0x100
   rather than 0xf0 bytes, with changed register allocation/spills and block
   placement. Those differences and the old control must remain visible in
   performance interpretation; identical scan words do not imply identical
   runtime or cache behavior.

4. **`composition_after_compact_map_and_reserve`** — The candidate's component
   numbering/degree work precedes compact-ID assignment at `0x2834..0x2858`.
   Exact crossing-count output allocation is at `0x287c`, after the count-size
   guard, with the zero-crossing allocation bypass at `0x28a4`. Both routes
   reach the new pass. At `0x28c8..0x28ec`, four old vertex-component entries
   are loaded, mapped through x24 and stored back through x22; this is a
   four-vertex unroll, not SIMD gather. `0x2900..0x2910` handles the remaining
   vertices one at a time. Bounds are floor(n/4)*4 plus the n remainder, so
   each vertex is rewritten once. The <=1-component early return precedes
   this entire region (`0x26fc..0x270c`). Reference/control go directly from
   reserve to the edge scan and have no corresponding composition pass.

5. **`output_has_no_component_to_compact_lookup`** — Reference output at
   `0x28cc`/`0x28d4` loads vertex-to-component IDs; after the crossing check,
   `0x28e0` loads the second map pointer and `0x28e4`/`0x28e8` load compact IDs
   through those component IDs. Candidate output at `0x2948`/`0x2954` reads
   already compact vertex IDs directly from x22, with no x24 map lookup in the
   output loop. The equality check, min/max endpoint order, original cost/ID
   pointers, vector emplace and 16-byte input-edge progression remain present
   (`0x295c..0x2984`). The source invariant is necessary here: inactive
   components may share compact zero, but no crossing edge touches them, so
   this equality test neither creates nor deletes a crossing edge.

6. **`only_eligible_vertex_visit_charge_added`** — Source review finds exactly
   one additional `KKT_WORK_ADD(contraction_vertex_visits, n)` immediately
   before the new n-pass, after the terminal return and output reserve. All
   other logical event charges and their conditions are unchanged. These
   uninstrumented objects intentionally contain no work counters, so this
   check is a source conclusion corroborated by the emitted eligible pass,
   not a claim that uninstrumented assembly proves a counter value. The
   focused exact n-or-zero oracle and full-solver 64-equal/one-bounded-delta
   gate remain required before timing.

## Old-source control and evidence binding

The old/current-reference instruction maps each contain 3,480 words and differ
only at `0xafc` and `0x1f48`, the assertion source-line immediates (103 to 106,
377 to 384). Their relocation lines are identical. Thus their hot contraction
bodies and KKT call dispatch are equal at object-code level. Object contents
and paths are still different; linked layout, execution variability and a
control timing comparison are not eliminated by this observation.

All three archived codegen receipts report actual exit 0, empty owned groups
and no possibly running native process. Their stdout hashes were recomputed
and matched; stderr is empty. Each stdout identifies Mach-O arm64 and its
corresponding object. The gate must retain exact object/binary/tool/receipt
bindings in its review artifact and independently reload them.

| Variant | Object SHA-256 | Reviewed stdout SHA-256 |
|---|---|---|
| old_packed-reference | `a82409060a963bfd64709b3ea9b1ef526b2174b4a9c988fff133898ad1cd134c` | `3f25e35b257cceab773ef6086a81b4fc075ca52ee7a0d22a24e342ee73662045` |
| reference-reference | `1dd8a3da011cb3dea5911973f616257e42e47ad555d0d272945cfb0f3c9c052a` | `7649318bfc52c24955edc7c17ada4b43b7abb85cd8473cda4b1007c742eaa9ef` |
| composed-reference | `ab7be8eb75c343f6464f5183eb86972537a1fa089bcdefdc3e6fc479f7482076` | `5acd7939d81a025613c21c061b4477ac6397ee7e8500460bc293c3610861dbd8` |

No claim is made about a fixed instruction-count speedup, cache-miss cause,
full-solver correctness, a flatter complexity curve or superiority to Boruvka.
Those require the subsequent, separately bounded experiments.
