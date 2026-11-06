# Independent review of the complexity investigation

Reviewed 5 November 2026. This review independently reads the Lean statements,
proof scripts, compiler output, operation-count witness, and hot-set replay
semantics. It does not recompile during the timing campaign and does not certify
that the laptop was idle.

## Lean statements and recorded checking

The final standalone Lake build reports success for `KKTRecurrence` and
`ExpectedWork`. Its ten printed theorem dependency lists contain only
`propext`, `Classical.choice`, and `Quot.sound`. The source has no custom axiom,
admitted goal, native-evaluation tactic, or compiler-trust override. The pinned
project uses Lean 4.24.0 and mathlib commit
`f897ebcf72cd16f89ab4577d0c826cd14afaafc7`. See the
[final build output](../../lean/kkt_recurrence/verification-2026-11-05/project-build.stdout)
and [validation receipt](../../lean/kkt_recurrence/verification-2026-11-05/VALIDATION.json).
All five final source/dependency-file hashes and twelve retained evidence hashes
match that receipt; all ten final axiom reports were checked explicitly.

The initial source did not compile: two eighth-sampling goals required rational
normalization before `linarith`. Its retained failed output includes `sorryAx`
for that incomplete declaration; it is not the successful proof receipt. The
successful final build's axiom lists exclude `sorryAx`.

The mathematical scope is sound but narrower than implementation verification:

- `affine_expected_work_bound` is a complete strong induction over the finite
  recursive model. Every child must have strictly fewer vertices, preventing
  an unbounded recursive branch. The theorem explicitly assumes local linear
  cost and the four expected child-size bounds. Correlated children are allowed.
- The model carries finite nonnegative normalized outcome weights. Normalization
  is not used by the final inequality proof; it is needed for the interpretation
  as a probability distribution. The algebraic theorem does not establish that
  any graph sampler realizes the supplied distribution or size bounds. A KKT
  instantiation must state `0<p<1` even though the more general algebra lemma
  needs only its explicit numerical hypotheses.
- Terminal states are handled by the same local-cost premise. When `m+n=0`,
  that premise requires zero charged local work. The documented separate charge
  for public empty-call overhead is necessary. No base-case off-by-one error or
  contradictory premise was identified.
- `collision_chain_traversals` gives the exact triangular count;
  `collision_work_not_uniform_linear` establishes the lack of a uniform linear
  bound for that unbounded natural-number model. Neither theorem claims to
  formalize libc++ or to ignore the actual fixed-width ID limit.
- The finite-seed theorem is a cardinality statement: a deterministic 32-bit
  seed cannot cover every 33-bit outcome. Connecting it to ideal independent
  Bernoulli draws requires the full-support argument. It does not prove that
  the actual PRNG causes superlinear work or fails on the measured inputs.
- The operation-cost lemmas correctly require a uniform upper bound rather
  than identical costs. Their finite set must index operation occurrences, not
  operation kinds, so repeated executions are counted separately. Cache-cost
  variation alone does not disprove an asymptotically linear operation bound.

The graph, sampling lemma, verifier amortization, actual local-work accounting,
and C++ correspondence remain unproved. Calling the result a complete proof of
this C++ implementation would be incorrect.

## Output-collision witness

The [witness](../../benchmark/complexity_witness/README.md) instruments only the
two unique-insertion traversal loops in a temporary copy of the installed SDK
header. It leaves the SDK and production source intact. This counts node visits
that equality-call instrumentation would miss because cached full hashes can
differ inside one bucket.

All sixteen retained cases satisfy the exact MST-ID oracle and the predicted
node-visit formula in both configurations. The control changes only edge IDs.
The report appropriately separates selected internal counters from a complete
instruction census, and explicitly states that sparse-ID collision behavior
does not explain the dense-ID timing curves. Attempt02 records build/run exits,
binary hashes, and participating source/header hashes.

This review was performed by the witness author; the Lean and hot-set source
reviews are independent of their respective authors. Root should retain that
distinction when describing independent validation.

## Hot-set replay semantics

Source and [protocol](../../benchmark/contraction_hotset_replay/PROTOCOL.md)
review found no blocking semantic error before timing:

- The remapping is a checked bijection; every remapped map read yields the same
  component value as the original endpoint. Edge order, weights, IDs, and input
  fingerprints are checked individually.
- Both layouts use the same allocated buffers and the same emitted map-only
  kernel. The decoded stream control has identical edge bytes in both arms.
- Four measured rounds balance kernel order and placement order. Warmups are
  identified separately. The checksum is supplemented by full input/oracle
  validation rather than treated as a collision-free proof.

Setup does not establish identical cache state: inverse-permutation reads,
endpoint encoding, and post-call validation touch auxiliary arrays differently.
The protocol records this limitation. The stream control can reveal broad
protocol effects, but it does not prove equivalent map residency or isolate
cache capacity, translation, prefetch, or physical cache indexing. Any accepted
result is an address-arrangement intervention under the stated preparation
protocol, not a pure cache-capacity measurement or an end-to-end KKT speedup.

Numerical timing validation and interpretation are root's separate task; no
timing conclusion is asserted by this source review.
