# Conditional KKT recurrence arithmetic

Status: source prepared, **not elaborated or kernel-checked**. No Lean or Lake executable was found in PATH or the inspected standard installation/project locations on 1 November 2026. Nothing was installed or fetched into this workspace.

`KKTRecurrence.lean` contains three ordinary proof scripts, with no admitted goals, custom axiom declarations, native-evaluation tactic, compiler trust override or custom metaprogramming. They state only the intended affine arithmetic step after explicit expected-size and inductive-cost bounds have been supplied. They do not prove the sampling lemma, the induction, verifier complexity or C++ refinement. The full scope and remaining obligations are in [LEAN_FEASIBILITY.md](../../docs/causal-scaling/LEAN_FEASIBILITY.md).

The file imports Mathlib, but no Lean/mathlib toolchain has been selected or installed here. The recorded follow-up attempt to reach an official release failed with `Could not resolve host: github.com`; the in-app browser was unavailable and the browser inventory was empty. These are availability limitations, not an authorization requirement. No bootstrap or dependency download completed. Once a pinned environment is available, record its versions and dependency hashes, then run from that environment:

```sh
lake env lean /Users/random_person/Desktop/kkt-fused-boruvka-rounds/lean/kkt_recurrence/KKTRecurrence.lean
```

Retain stdout, stderr and exit status. All three `#print axioms` outputs must exclude `sorryAx`, custom assumptions and native-evaluation axioms; ordinary Lean logical axioms such as `propext`, `Classical.choice`, and `Quot.sound` are not hidden KKT assumptions. Independently read the theorem statements: successful checking would establish these conditional inequalities, not make their hypotheses true for KKT. If elaboration requires a repair, preserve this source and record the exact delta before claiming a checked artifact.

The latest online Lean reference and mathlib master toolchain read during preparation identify `v4.36.0-rc2`; that is an observation of moving upstream documentation, **not** a selected or installed dependency version.
