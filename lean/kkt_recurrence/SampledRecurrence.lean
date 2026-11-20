import SamplingMinimality
import ImplementationWork

/-! Connect one ideal coin tape per quotient to the finite recursive cost model.
Both children use the SAME tape. The distribution equality is a refinement
obligation about the implementation; the expected child bounds are conclusions. -/
namespace KKTSampledRecurrence

open KKTSampling

theorem mean_const (p : ℝ) (n : ℕ) (x : ℝ) : mean p n (fun _ => x) = x := by
  induction n with
  | zero => rfl
  | succ n ih => simp only [mean, ih]; ring

theorem mean_mono_on_length {p : ℝ} (hp : 0 ≤ p) (h1 : p ≤ 1)
    (n : ℕ) (f g : List Bool → ℝ)
    (h : ∀ bs, bs.length = n → f bs ≤ g bs) : mean p n f ≤ mean p n g := by
  induction n generalizing f g with
  | zero => exact h [] rfl
  | succ n ih =>
    apply add_le_add
    · exact mul_le_mul_of_nonneg_left (ih _ _ fun bs hb => h (true :: bs) (by simp [hb])) hp
    · exact mul_le_mul_of_nonneg_left (ih _ _ fun bs hb => h (false :: bs) (by simp [hb])) (sub_nonneg.mpr h1)

/-- A tape-to-children refinement contract. The cost and correctness of the actual
C++ code producing these children are open. For terminal calls the distribution
identity and child-size requirements need not hold. -/
structure RoundSpec {State : Type} (M : KKTExpectedWork.Model State) where
  q : State → ℕ
  orderedEdges : (g : State) → List (Edge (Fin (q g)))
  children : State → List Bool → State × State
  price : State → ℕ → ℝ
  strictOrder : ∀ g, StrictMono (price g)
  selected : State → List Bool → List Bool
  minimum : ∀ g bs, bs.length = (orderedEdges g).length →
    IsSampleMSF (orderedEdges g) bs (price g) (selected g bs)
  quarter : ∀ g, 4 * q g ≤ M.vertices g
  contraction : ∀ g, ((orderedEdges g).length : ℝ) ≤ M.edges g
  law : ∀ g, (M.outcomes g).Nonempty → ∀ f : State × State → ℝ,
    (∑ o ∈ M.outcomes g, M.weight g o * f o) =
    mean (1/8) (orderedEdges g).length (fun bs => f (children g bs))
  sizes : ∀ g, (M.outcomes g).Nonempty → ∀ bs, bs.length = (orderedEdges g).length →
    M.edges (children g bs).1 ≤ sampled bs ∧
    M.edges (children g bs).2 ≤ lightCount (orderedEdges g) (selected g bs) [] ∧
    M.vertices (children g bs).1 ≤ q g ∧ M.vertices (children g bs).2 ≤ q g

private theorem expected_child_bound {State : Type} {M : KKTExpectedWork.Model State}
    (R : RoundSpec M) (g : State) (f : State × State → ℝ) (cap : ℝ) (hcap : 0 ≤ cap)
    (budget : List Bool → ℝ)
    (refines : ∀ bs, (M.outcomes g).Nonempty → bs.length = (R.orderedEdges g).length →
      f (R.children g bs) ≤ budget bs)
    (bound : mean (1/8) (R.orderedEdges g).length budget ≤ cap) :
    (∑ o ∈ M.outcomes g, M.weight g o * f o) ≤ cap := by
  by_cases h : (M.outcomes g).Nonempty
  · rw [R.law g h f]
    exact (mean_mono_on_length (by norm_num) (by norm_num) _ _ _ (fun bs hl => refines bs h hl)).trans bound
  · simpa [Finset.not_nonempty_iff_eq_empty.mp h] using hcap

/-- Derive both expected edge budgets and both vertex budgets from the same
tape and the pointwise sizes. Reuse the checked median ledger and well-founded
recurrence. r bounds charged local work per item outside the median ledger. -/
theorem expected_work_with_ideal_scan {State : Type} (M : KKTExpectedWork.Model State)
    (R : RoundSpec M) (forest : State → KKTImplementationWork.TableForest)
    (rest : State → ℝ) (r : ℝ) (hr : 0 ≤ r)
    (leaf_budget : ∀ g, (forest g).leafCount ≤ M.vertices g)
    (decomposition : ∀ g, M.localWork g ≤ rest g + ((forest g).medianLedger : ℝ))
    (rest_bound : ∀ g, rest g ≤ r * (M.edges g + M.vertices g)) :
    ∀ g, KKTExpectedWork.expectedWork M g ≤
      (8 / 7 : ℝ) * (r + 31) * M.edges g +
      (46 / 7 : ℝ) * (r + 31) * M.vertices g := by
  have hm (g : State) : 0 ≤ M.edges g := (Nat.cast_nonneg _).trans (R.contraction g)
  have hq (g : State) : 4 * (R.q g : ℝ) ≤ M.vertices g := by exact_mod_cast R.quarter g
  apply KKTImplementationWork.eighth_expected_work_with_median_ledger M forest rest r hr
    hm leaf_budget decomposition rest_bound
  · intro g
    apply expected_child_bound R g (fun o => M.edges o.1) _ (by have := hm g; positivity)
      (fun bs => (sampled bs : ℝ)) (fun bs h hl => (R.sizes g h bs hl).1)
    rw [expected_sample_size]
    linarith [R.contraction g]
  · intro g
    apply expected_child_bound R g (fun o => M.edges o.2) _ (by positivity)
      (fun bs => (lightCount (R.orderedEdges g) (R.selected g bs) [] : ℝ))
      (fun bs h hl => (R.sizes g h bs hl).2.1)
    have he := expected_light_edges_of_msf (1/8) (by norm_num) (by norm_num) (R.orderedEdges g)
      (R.price g) (R.strictOrder g) (R.selected g) (R.minimum g)
    simp only [Fintype.card_fin] at he
    linarith [hq g]
  · intro g
    apply expected_child_bound R g (fun o => (M.vertices o.1 : ℝ)) _ (by positivity)
      (fun _ => (R.q g : ℝ)) (fun bs h hl => Nat.cast_le.mpr (R.sizes g h bs hl).2.2.1)
    rw [mean_const]
    linarith [hq g]
  · intro g
    apply expected_child_bound R g (fun o => (M.vertices o.2 : ℝ)) _ (by positivity)
      (fun _ => (R.q g : ℝ)) (fun bs h hl => Nat.cast_le.mpr (R.sizes g h bs hl).2.2.2)
    rw [mean_const]
    linarith [hq g]

end KKTSampledRecurrence

#print axioms KKTSampledRecurrence.mean_mono_on_length
#print axioms KKTSampledRecurrence.expected_work_with_ideal_scan
