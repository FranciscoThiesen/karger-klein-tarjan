import ExpectedWork
import FullBranchingCost
import MedianTable

/-!
# Discharging the median-table part of the local-work premise

This composition uses actual proved bounds for the table ledger on equal-depth
full-branching trees. It replaces an assumed bound on *all* local work with an
explicit split: the table ledger, plus a bound on the remaining operations.

The C++ tree-construction correspondence, the per-operation RAM charge, and the
bound on the remainder are still obligations. In particular this file does not
prove that the query search loop or component-query partitioning is linear.
The sampling inequalities and strict recursion decrease are also still supplied
by the caller. No wall-clock assertion is made.
-/

namespace KKTImplementationWork

open KKTFullBranching

structure TableForest where
  components : Finset ℕ
  height : ℕ → ℕ
  trees : (i : ℕ) → EqualDepthTree (height i)

def TableForest.leafCount (forest : TableForest) : ℕ :=
  ∑ i ∈ forest.components, leaves (forest.trees i)

def TableForest.work (forest : TableForest) (setup init body : ℕ) : ℕ :=
  ∑ i ∈ forest.components, tableWork (forest.height i) setup init body

theorem table_forest_work_bound (forest : TableForest) (setup init body : ℕ) :
    forest.work setup init body ≤ (setup + 2 * (init + body)) * forest.leafCount :=
  forest_table_work_le_linear forest.components forest.height forest.trees setup init body

/-- The executable median model's charged work fits the structural ledger.
Fixed setup, allocation and all other work are charged to `rest` below. -/
theorem median_ledger_le_table_work (height : ℕ) :
    KKTMedianTable.fullWordCost (height + 1) ≤ tableWork height 1 1 14 := by
  have h := KKTMedianTable.fill_wordOps_le (height + 1) (2 ^ (height + 1) - 1)
  simpa [KKTMedianTable.fullWordCost, tableWork, tableEntries] using
    Nat.add_le_add_left h (1 + 2 ^ (height + 1))

theorem median_ledger_le_leaves {height : ℕ} (tree : EqualDepthTree height) :
    KKTMedianTable.fullWordCost (height + 1) ≤ 31 * leaves tree := by
  calc
    _ ≤ tableWork height 1 1 14 := median_ledger_le_table_work height
    _ ≤ 31 * leaves tree := table_work_le_linear tree 1 1 14

def TableForest.medianLedger (forest : TableForest) : ℕ :=
  ∑ i ∈ forest.components, KKTMedianTable.fullWordCost (forest.height i + 1)

theorem forest_median_ledger_le_work (forest : TableForest) :
    forest.medianLedger ≤ forest.work 1 1 14 :=
  Finset.sum_le_sum (fun i _ => median_ledger_le_table_work (forest.height i))

/-- Tree structure discharges the table contribution. The remaining local
work and the total number of represented leaves are explicit obligations. -/
theorem local_work_bound {State : Type} (M : KKTExpectedWork.Model State)
    (forest : State → TableForest) (rest : State → ℝ)
    (setup init body : ℕ) (r : ℝ)
    (edges_nonneg : ∀ g, 0 ≤ M.edges g)
    (leaf_budget : ∀ g, (forest g).leafCount ≤ M.vertices g)
    (decomposition : ∀ g, M.localWork g ≤ rest g +
      ((forest g).work setup init body : ℝ))
    (rest_bound : ∀ g, rest g ≤ r * (M.edges g + M.vertices g)) :
    ∀ g, M.localWork g ≤
      (r + (setup + 2 * (init + body) : ℕ)) * (M.edges g + M.vertices g) := by
  intro g
  have hn : (forest g).work setup init body ≤
      (setup + 2 * (init + body)) * M.vertices g :=
    le_trans (table_forest_work_bound (forest g) setup init body)
      (Nat.mul_le_mul_left _ (leaf_budget g))
  have ht : ((forest g).work setup init body : ℝ) ≤
      (setup + 2 * (init + body) : ℕ) * (M.vertices g : ℝ) := by
    exact_mod_cast hn
  have hk : (0 : ℝ) ≤ (setup + 2 * (init + body) : ℕ) := Nat.cast_nonneg _
  have hm := mul_nonneg hk (edges_nonneg g)
  have hd := decomposition g
  have hr := rest_bound g
  nlinarith

/-- The new local result plugs into the already checked complete recursion.
This is a composition theorem, not a verified C++ end-to-end bound. -/
theorem eighth_expected_work_with_median_ledger {State : Type}
    (M : KKTExpectedWork.Model State)
    (forest : State → TableForest) (rest : State → ℝ)
    (r : ℝ) (hr : 0 ≤ r)
    (edges_nonneg : ∀ g, 0 ≤ M.edges g)
    (leaf_budget : ∀ g, (forest g).leafCount ≤ M.vertices g)
    (decomposition : ∀ g, M.localWork g ≤ rest g +
      ((forest g).medianLedger : ℝ))
    (rest_bound : ∀ g, rest g ≤ r * (M.edges g + M.vertices g))
    (sample_edges : ∀ g, (∑ o ∈ M.outcomes g, M.weight g o * M.edges o.1)
      ≤ M.edges g / 8)
    (light_edges : ∀ g, (∑ o ∈ M.outcomes g, M.weight g o * M.edges o.2)
      ≤ 2 * M.vertices g)
    (sample_vertices : ∀ g, (∑ o ∈ M.outcomes g, M.weight g o * M.vertices o.1)
      ≤ (M.vertices g : ℝ) / 4)
    (light_vertices : ∀ g, (∑ o ∈ M.outcomes g, M.weight g o * M.vertices o.2)
      ≤ (M.vertices g : ℝ) / 4) :
    ∀ g, KKTExpectedWork.expectedWork M g ≤
      (8 / 7 : ℝ) * (r + 31) * M.edges g +
      (46 / 7 : ℝ) * (r + 31) * M.vertices g := by
  let c : ℝ := r + 31
  have hc : 0 ≤ c := by dsimp [c]; positivity
  have decomposition' : ∀ g, M.localWork g ≤ rest g +
      ((forest g).work 1 1 14 : ℝ) := by
    intro g
    have h : ((forest g).medianLedger : ℝ) ≤ ((forest g).work 1 1 14 : ℝ) := by
      exact_mod_cast forest_median_ledger_le_work (forest g)
    exact le_trans (decomposition g) (add_le_add_left h _)
  apply KKTExpectedWork.affine_expected_work_bound M
    (c := c) (p := (1 / 8 : ℝ))
  · positivity
  · positivity
  · exact edges_nonneg
  · simpa [c] using local_work_bound M forest rest 1 1 14 r edges_nonneg
      leaf_budget decomposition' rest_bound
  · intro g
    convert sample_edges g using 1
    ring
  · intro g
    convert light_edges g using 1
    ring
  · exact sample_vertices
  · exact light_vertices
  · change c + (8 / 7 : ℝ) * c * (1 / 8) ≤ (8 / 7 : ℝ) * c
    nlinarith
  · change c + (8 / 7 : ℝ) * c / (4 * (1 / 8)) + (46 / 7 : ℝ) * c / 2 ≤
      (46 / 7 : ℝ) * c
    norm_num
    nlinarith

end KKTImplementationWork

#print axioms KKTImplementationWork.table_forest_work_bound
#print axioms KKTImplementationWork.median_ledger_le_table_work
#print axioms KKTImplementationWork.median_ledger_le_leaves
#print axioms KKTImplementationWork.forest_median_ledger_le_work
#print axioms KKTImplementationWork.local_work_bound
#print axioms KKTImplementationWork.eighth_expected_work_with_median_ledger
