# Independent focused source review

SOURCE PASS for `focused_test.cpp` at SHA `2321eebba3a172bedb62ea06b2708a0a1e3fcfdd9877d5d35a61bf1cda707084`, bound to focused manifest `94cf73d2410c7710f93ba2d2d595014dc54e7c2334fe2eed9692a44310704d19`. This is a source/count audit, not native correctness evidence.

The expected two-round result comes from independent per-vertex argmin, an edge-position selection bitmap and selected-edge adjacency/BFS, followed by the same independent oracle on its own quotient. It does not derive expected maps or outputs from the fused implementation. It compares both ordered ID vectors, second-started state, complete final problem/Edge order and unchanged input. The current original helper is the additional fresh sequential comparator.

I rederived the four signed work adjustments from the reviewed allocation/scan sequence. Both comparator and candidate check every one of the 65 fields; the candidate's expected four differences are applied to independent baseline totals, with all other fields preserved. All 20 phase-call fields are checked, including the real second minimum scan on the first zero-crossing return. No assertion about unchanged exclusive phase time follows.

The source schedule reconciles `(6+4+4096+7*33)*3 = 13,011` retained cases, six additional cases, and `28*28 = 784` key comparisons. The new high/low cases have C1=8, k1=4, x1=3, C2=2 and x2=1; m=7 versus 27 gives nonterminal edge-visit changes −2 and +18. Both loss and saving branches are required. Empty, terminal, inactive-gap, disconnected, parallel, reversed/tied/extreme-cost and helper-only loop/repeated-ID cases remain represented. These do not enlarge the distinct-weight full-solver contract.

The exact origin/dependency hashes join. The production header supplies the shared WORK/PHASE types before the registry's identical copied work header is encountered; no policy-dependent duplicate class definition is introduced. No source changes, compiler, test, native process, experiment import or measurement was run during this review.
