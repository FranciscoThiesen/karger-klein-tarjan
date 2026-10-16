# Independent source review

2026-10-16, reviewer `/root/packed_implementation`.

**PASS for prospective source/design.** No compiler, test, import, native
workload, or rendering was run. This is not a runtime gate and does not
authorize installation or capture. No current worktree source was changed.

Reviewed SHA-256:

| File | SHA-256 |
|---|---|
| `after/common/lca_branch_diagnostic.hpp` | `aea874a073c9f7c264da03b31c1310e3090016439bfdfbf818756c1a74c3ecc4` |
| `after/verifier/experimental_depth_queries.hpp` | `0ab792b470de2b42579f63e3e92a9b5f0cfb9e8e770e6bb3c1c53253152fc2b0` |
| `DESIGN.md` | `ec07f1f89c5804e4700ab280e939bf43ee1f7b9cdef4284aa9ac8f08c55bc0ee` |
| `diagnostic.patch` | `32f62c83c46d609361bc1f61d98bf8cb70867fa3132941deb59c86cda0cb48f6` |

One review finding was corrected before this verdict: both macro-on hooks
previously returned silently without a recorder. They now reject that state,
and the design requires scopes around every instrumented call, including
warmups. Macro-off callers incur no hook or missing-recorder requirement.
The final version also explicitly rejects an empty Euler sequence, matching
the design's stated positive-domain checks.

Checked from source:

- After first-visit ordering, same block, adjacent blocks, and a nonempty
  middle interval are exhaustive and disjoint. Every valid successful query
  observes exactly one branch; the actual unchanged middle logarithm result
  is recorded. The returned depth expressions are unchanged.
- Construction observes the completed structure. Its sparse cell formula
  `B * (floor(log2(B)) + 1)` agrees with the current WorkStats charge. There is
  no object registry, added object field, or move/copy identity dependence.
- Macro-off preprocessing removes the new include, observer calls, and
  adjacent-case `else`; only a braced existing same-block return remains.
  This is semantic source parity, not proof of identical object code.
- The payload is 32 buckets times 48 uint64 fields, or 12 KiB. Valid positive
  32-bit signed vertex counts use indices 0 through 30. Actual sparse levels
  fit the 32-bin histogram. All additions use checked unsigned arithmetic;
  sparse multiplication is checked. On the declared arm64 host, size_t fits
  uint64_t without truncation.
- Invalid branch values, middle levels outside the histogram, and a supplied
  level on a non-middle branch throw. Actual per-tree level correctness still
  requires the planned independent branch oracle. Positive-domain and recorder
  checks precede relevant indexing.
  The scope rejects nesting and restores its previous pointer during stack
  unwinding; copying is disabled. C++17 inline thread-local state gives the
  same-thread recorder to both main and verifier translation units.
- Only the verifier TU may define the instrumented private depth class in a
  production diagnostic executable. The main may include the recorder helper
  alone. Focused paired tests must use distinct renamed classes or otherwise
  avoid two differing macro definitions of depth_lca in one program.
- Existing WorkStats statements and schema remain unchanged. Later capture
  must reconcile construction sums and query sums to all 65 original fields,
  alongside exact solver results and positional verifier correctness.

An overflow or other exception can leave a partial recorder because additions
are not transactional. The entire failed child/artifact must be discarded;
this does not compromise a successful capture. Missing-recorder failure also
requires an actual instrumented hook; a no-LCA input alone cannot prove
dispatch, so the future gate needs positive-LCA coverage.

The diagnostic recomputes size strata and sparse-cell counts using shift
loops. This adds logarithmic work per query and is deliberately outside the
original solver's work schema. Its timing must never enter performance or
complexity conclusions. Native/sanitizer oracle tests, a complete bounded
runner, real dispatch/codegen checks, and artifact validation remain pending.
