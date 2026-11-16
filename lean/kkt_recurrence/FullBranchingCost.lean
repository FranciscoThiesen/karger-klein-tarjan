import Mathlib

/-!
# Full-branching trees and the median-table RAM budget

`fbt_reduction` in `verifier/verifier_v2.cpp` creates fresh parents in rounds.
The intended invariant is that all active roots in round `h` represent trees
whose original leaves are exactly `h` edges below the root. Every new parent
groups at least two active roots. `EqualDepthTree` represents that invariant
constructively; the exponential leaf bound is proved, not supplied as a field.

This file does not verify that the C++ graph/DFS construction establishes that
invariant, nor that its integer arithmetic is overflow-free. It also does not
prove the path-query verifier's amortized work bound. The cost ledger below
charges all table initialization and one bounded-cost body per nonzero mask.
Interpreting a body as constant-cost operations assumes the RAM word/address
domain and the bit-operation/array correspondence described by the caller.
-/

namespace KKTFullBranching

/-- Every leaf is at the indexed depth. Internal nodes have at least two
children, with arbitrary (not merely binary) branching permitted. -/
inductive EqualDepthTree : ℕ → Type
  | leaf : EqualDepthTree 0
  | branch {height arity : ℕ} (two_le : 2 ≤ arity)
      (children : Fin arity → EqualDepthTree height) : EqualDepthTree (height + 1)

def leaves : {height : ℕ} → EqualDepthTree height → ℕ
  | _, .leaf => 1
  | _, .branch _ children => ∑ i, leaves (children i)

def nodes : {height : ℕ} → EqualDepthTree height → ℕ
  | _, .leaf => 1
  | _, .branch _ children => 1 + ∑ i, nodes (children i)

/-- The branching and equal-depth invariant imply the leaf inequality. -/
theorem pow_height_le_leaves {height : ℕ} (tree : EqualDepthTree height) :
    2 ^ height ≤ leaves tree := by
  induction tree with
  | leaf => simp [leaves]
  | @branch height arity two_le children ih =>
    calc
      2 ^ (height + 1) = 2 * 2 ^ height := by simp [pow_succ, Nat.mul_comm]
      _ ≤ arity * 2 ^ height := Nat.mul_le_mul_right _ two_le
      _ = ∑ _i : Fin arity, 2 ^ height := by simp
      _ ≤ ∑ i : Fin arity, leaves (children i) :=
        Finset.sum_le_sum (fun i _ => ih i)
      _ = leaves (.branch two_le children) := rfl

theorem leaves_pos {height : ℕ} (tree : EqualDepthTree height) :
    0 < leaves tree :=
  lt_of_lt_of_le (pow_pos (by omega) _) (pow_height_le_leaves tree)

/-- The strict `nodes < 2 * leaves` capacity invariant needs full branching,
but no bound on the arity of an internal node. -/
theorem nodes_add_one_le_twice_leaves {height : ℕ} (tree : EqualDepthTree height) :
    nodes tree + 1 ≤ 2 * leaves tree := by
  induction tree with
  | leaf => simp [nodes, leaves]
  | @branch height arity two_le children ih =>
    have hsum : (∑ i : Fin arity, (nodes (children i) + 1)) ≤
        ∑ i : Fin arity, 2 * leaves (children i) :=
      Finset.sum_le_sum (fun i _ => ih i)
    simp only [Finset.sum_add_distrib, Finset.sum_const, Finset.card_univ,
      Fintype.card_fin, smul_eq_mul, mul_one, ← Finset.mul_sum] at hsum
    simp only [nodes, leaves]
    omega

theorem nodes_lt_twice_leaves {height : ℕ} (tree : EqualDepthTree height) :
    nodes tree < 2 * leaves tree := by
  have := nodes_add_one_le_twice_leaves tree
  omega

/-- Number of nodes at a given height above the leaves. Equal leaf depth makes
this a level partition; the parameter is not depth below the root. -/
def levelNodes : {height : ℕ} → EqualDepthTree height → ℕ → ℕ
  | 0, .leaf, level => if level = 0 then 1 else 0
  | height + 1, .branch _ children, level =>
      if level = height + 1 then 1 else ∑ i, levelNodes (children i) level

/-- Disjoint subtrees at a level each contain at least `2^level` leaves. -/
theorem level_nodes_mul_pow_le_leaves {height : ℕ} (tree : EqualDepthTree height)
    (level : ℕ) : levelNodes tree level * 2 ^ level ≤ leaves tree := by
  induction tree with
  | leaf =>
    by_cases h : level = 0 <;> simp [levelNodes, leaves, h]
  | @branch height arity two_le children ih =>
    by_cases h : level = height + 1
    · subst level
      simpa [levelNodes] using pow_height_le_leaves (.branch two_le children)
    · simpa [levelNodes, h, Finset.sum_mul, leaves] using
        Finset.sum_le_sum (fun i (_ : i ∈ (Finset.univ : Finset (Fin arity))) => ih i)

theorem level_nodes_le_div {height : ℕ} (tree : EqualDepthTree height) (level : ℕ) :
    levelNodes tree level ≤ leaves tree / 2 ^ level := by
  exact (Nat.le_div_iff_mul_le (Nat.two_pow_pos level)).mpr
    (level_nodes_mul_pow_le_leaves tree level)

/-- The levels `0,...,height`, inclusive, count every tree node exactly once. -/
theorem sum_level_nodes_eq_nodes {height : ℕ} (tree : EqualDepthTree height) :
    (∑ level ∈ Finset.range (height + 1), levelNodes tree level) = nodes tree := by
  induction tree with
  | leaf => simp [levelNodes, nodes]
  | @branch height arity two_le children ih =>
    have below : (∑ level ∈ Finset.range (height + 1),
        levelNodes (.branch two_le children) level) = ∑ i, nodes (children i) := by
      calc
        _ = ∑ level ∈ Finset.range (height + 1), ∑ i, levelNodes (children i) level := by
          apply Finset.sum_congr rfl
          intro level hlevel
          simp [levelNodes, Nat.ne_of_lt (Finset.mem_range.mp hlevel)]
        _ = ∑ i, ∑ level ∈ Finset.range (height + 1), levelNodes (children i) level :=
          Finset.sum_comm
        _ = ∑ i, nodes (children i) := Finset.sum_congr rfl (fun i _ => ih i)
    rw [Finset.sum_range_succ, below]
    simp [levelNodes, nodes, Nat.add_comm]

/-- Production allocates masks for depth positions `0,...,height`, inclusive. -/
def tableEntries (height : ℕ) : ℕ := 2 ^ (height + 1)

theorem table_entries_le_twice_leaves {height : ℕ} (tree : EqualDepthTree height) :
    tableEntries height ≤ 2 * leaves tree := by
  unfold tableEntries
  rw [pow_succ, Nat.mul_comm]
  exact Nat.mul_le_mul_left 2 (pow_height_le_leaves tree)

/-- Zero initialization visits all entries; the loop visits all nonzero masks.
`entryCost` must include the loop condition/increment, bit operations, extrema
maintenance, lookup/branch, and write. `setupCost` includes fixed call overhead.
This is a declared unit-RAM ledger, not Lean's evaluation/runtime complexity. -/
def tableWork (height setupCost initCost entryCost : ℕ) : ℕ :=
  setupCost + initCost * tableEntries height + entryCost * (tableEntries height - 1)

theorem table_work_le_linear {height : ℕ} (tree : EqualDepthTree height)
    (setupCost initCost entryCost : ℕ) :
    tableWork height setupCost initCost entryCost ≤
      (setupCost + 2 * (initCost + entryCost)) * leaves tree := by
  have hsize := table_entries_le_twice_leaves tree
  have hinit := Nat.mul_le_mul_left initCost hsize
  have hentries : tableEntries height - 1 ≤ 2 * leaves tree :=
    le_trans (Nat.sub_le _ _) hsize
  have hbody := Nat.mul_le_mul_left entryCost hentries
  have hsetup : setupCost ≤ setupCost * leaves tree := by
    have := Nat.mul_le_mul_left setupCost (Nat.succ_le_of_lt (leaves_pos tree))
    simpa using this
  unfold tableWork
  nlinarith

/-- Separate tables for disjoint components remain linear in the total leaf
count, even if the component heights differ. -/
theorem forest_table_work_le_linear {Index : Type} [DecidableEq Index]
    (components : Finset Index) (height : Index → ℕ)
    (trees : (i : Index) → EqualDepthTree (height i))
    (setupCost initCost entryCost : ℕ) :
    (∑ i ∈ components, tableWork (height i) setupCost initCost entryCost) ≤
      (setupCost + 2 * (initCost + entryCost)) *
        ∑ i ∈ components, leaves (trees i) := by
  calc
    _ ≤ ∑ i ∈ components,
        (setupCost + 2 * (initCost + entryCost)) * leaves (trees i) :=
      Finset.sum_le_sum (fun i _ => table_work_le_linear (trees i) _ _ _)
    _ = _ := by rw [Finset.mul_sum]

end KKTFullBranching

#print axioms KKTFullBranching.pow_height_le_leaves
#print axioms KKTFullBranching.nodes_add_one_le_twice_leaves
#print axioms KKTFullBranching.level_nodes_mul_pow_le_leaves
#print axioms KKTFullBranching.level_nodes_le_div
#print axioms KKTFullBranching.sum_level_nodes_eq_nodes
#print axioms KKTFullBranching.table_entries_le_twice_leaves
#print axioms KKTFullBranching.table_work_le_linear
#print axioms KKTFullBranching.forest_table_work_le_linear
