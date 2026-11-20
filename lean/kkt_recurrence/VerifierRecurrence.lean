import PropagationCost
import SampledRecurrence

/-! One forest per KKT call supplies BOTH the median and the search ledger.
A registration bound is charged per call. The price of an iteration and the
linear bound on the other operations remain explicit. -/
namespace KKTVerifierRecurrence

open KKTPropagationCost KKTImplementationWork KKTSampledRecurrence

structure VerifierForest where
  components : Finset ℕ
  width : ℕ → ℕ
  height : ℕ → ℕ
  trees : (i : ℕ) → InputTree (width i) (height i)

def VerifierForest.tables (f : VerifierForest) : TableForest :=
  ⟨f.components, f.height, fun i => shape (f.trees i)⟩

def VerifierForest.loops (f : VerifierForest) : ℕ :=
  ∑ i ∈ f.components, allLoops (f.trees i) 0

def VerifierForest.requests (f : VerifierForest) : ℕ :=
  ∑ i ∈ f.components, requestCount (f.trees i)

theorem forest_loop_bound (f : VerifierForest) :
    f.loops ≤ 2 * f.tables.leafCount + 2 * f.requests := by
  unfold VerifierForest.loops VerifierForest.requests TableForest.leafCount
  simp only [VerifierForest.tables, Finset.mul_sum]
  rw [← Finset.sum_add_distrib]
  exact Finset.sum_le_sum fun i _ => traversal_loops_le_linear (f.trees i)

/-- Combining the ideal sampler and explicit table/search ledgers leaves
the solver-to-model relation and the residual linear work bound as premises.
a = unit-cost upper charge for one loop body (including its table access);
r = units per item for all remaining costs outside both ledgers. -/
theorem expected_work_with_verifier_ledgers {State : Type} (M : KKTExpectedWork.Model State)
    (rounds : RoundSpec M) (F : State → VerifierForest) (rest : State → ℝ)
    (a r : ℝ) (ha : 0 ≤ a) (hr : 0 ≤ r)
    (leaves : ∀ g, (F g).tables.leafCount ≤ M.vertices g)
    (registrations : ∀ g, ((F g).requests : ℝ) ≤ 2 * M.edges g)
    (accounting : ∀ g, M.localWork g ≤
        rest g + a * (F g).loops + ((F g).tables.medianLedger : ℝ))
    (remainder : ∀ g, rest g ≤ r * (M.edges g + M.vertices g)) :
    ∀ g, KKTExpectedWork.expectedWork M g ≤
      (8 / 7 : ℝ) * (r + 4*a + 31) * M.edges g +
      (46 / 7 : ℝ) * (r + 4*a + 31) * M.vertices g := by
  apply expected_work_with_ideal_scan M rounds (fun g => (F g).tables)
    (fun g => rest g + a * (F g).loops) (r + 4*a) (by positivity) leaves accounting
  intro g
  have h : ((F g).loops : ℝ) ≤
      2 * ((F g).tables.leafCount : ℝ) + 2 * ((F g).requests : ℝ) := by
    exact_mod_cast forest_loop_bound (F g)
  have hn : ((F g).tables.leafCount : ℝ) ≤ M.vertices g := by exact_mod_cast leaves g
  have hvolume : ((F g).loops : ℝ) ≤ 4 * (M.edges g + M.vertices g) := by
    linarith [registrations g, Nat.cast_nonneg (α := ℝ) (M.vertices g)]
  have charged := mul_le_mul_of_nonneg_left hvolume ha
  linarith [remainder g]

end KKTVerifierRecurrence

#print axioms KKTVerifierRecurrence.forest_loop_bound
#print axioms KKTVerifierRecurrence.expected_work_with_verifier_ledgers
