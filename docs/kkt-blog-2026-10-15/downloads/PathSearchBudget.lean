import FullBranchingCost

/-!
# A finite linear budget for the verifier's median searches

This module isolates the arithmetic amortization needed by
`compressed_tree_path_maxima::visit`. It does not identify a C++ bit mask with
its abstract candidate set. The remaining correspondence obligations are:

* `down(A,B)` is a strict-successor projection, hence has at most `|A|` bits;
* `init` propagates exactly descendant requests to proper ancestor depths;
* requests reaching different vertices on one level have disjoint origins;
* the median masks make each loop branch retain at most `ceil(k/2)` candidates;
* every visited vertex is charged once, with bounded RAM work outside the loop.

Here a level is measured upward from the leaves: `i = height - depth(v)`,
not from the root. Fixed call/initial/final-search work is charged separately
once per visited tree vertex; the final theorem bounds the loop iterations.
Given these facts and full-branching level populations, no logarithmic factor
survives. The proof uses finite dyadic sums, not a fitted curve or Jensen's
inequality. `HalvingSearch` is a cardinality-level execution trace; it is not
Lean execution cost or a verified C++ trace.
-/

namespace KKTPathSearch

/-- Each nonterminal search step retains at most the upper half of the set. -/
inductive HalvingSearch : ℕ → ℕ → Prop
  | stop (candidates : ℕ) (small : candidates ≤ 1) : HalvingSearch candidates 0
  | step {candidates next steps : ℕ} (large : 2 ≤ candidates)
      (half : next ≤ (candidates + 1) / 2) (rest : HalvingSearch next steps) :
      HalvingSearch candidates (steps + 1)

theorem halving_search_steps_le_clog {candidates steps : ℕ}
    (trace : HalvingSearch candidates steps) : steps ≤ Nat.clog 2 candidates := by
  induction trace with
  | stop candidates small => omega
  | @step candidates next steps large half rest ih =>
    have mono := Nat.clog_monotone 2 half
    have recurrence := Nat.clog_of_two_le (by omega : 1 < 2) large
    have shape : candidates + 2 - 1 = candidates + 1 := by omega
    rw [shape] at recurrence
    omega

/-- An elementary dyadic envelope for the ceiling logarithm. It permits a
different envelope on each tree level without any analytic concavity lemma. -/
theorem clog_le_level_plus_quotient (candidates level : ℕ) :
    Nat.clog 2 (candidates + 1) ≤ level + candidates / 2 ^ level := by
  apply (Nat.clog_le_iff_le_pow (by omega : 1 < 2)).2
  have hp : 0 < 2 ^ level := pow_pos (by omega) _
  have hrem := Nat.mod_lt candidates hp
  have hsplit := Nat.mod_add_div candidates (2 ^ level)
  have hnext : candidates + 1 ≤ (candidates / 2 ^ level + 1) * 2 ^ level := by
    nlinarith
  have hexp : candidates / 2 ^ level + 1 ≤ 2 ^ (candidates / 2 ^ level) :=
    Nat.succ_le_of_lt Nat.lt_two_pow_self
  calc
    candidates + 1 ≤ (candidates / 2 ^ level + 1) * 2 ^ level := hnext
    _ ≤ 2 ^ (candidates / 2 ^ level) * 2 ^ level :=
      Nat.mul_le_mul_right _ hexp
    _ = 2 ^ (level + candidates / 2 ^ level) := by rw [← pow_add, Nat.add_comm]

theorem scaled_clog_bound (candidates level : ℕ) :
    2 ^ level * Nat.clog 2 (candidates + 1) ≤ level * 2 ^ level + candidates := by
  have h := Nat.mul_le_mul_left (2 ^ level)
    (clog_le_level_plus_quotient candidates level)
  have hdiv := Nat.div_mul_le_self candidates (2 ^ level)
  nlinarith

/-- Full-branching trees give the population bound; disjoint request origins
give the mass bound. This lemma does not assume the desired linear search sum. -/
theorem level_search_budget {Vertex : Type} [DecidableEq Vertex]
    (vertices : Finset Vertex) (candidates steps : Vertex → ℕ)
    (level leaves requests : ℕ)
    (population : 2 ^ level * vertices.card ≤ leaves)
    (mass : (∑ v ∈ vertices, candidates v) ≤ requests)
    (traces : ∀ v ∈ vertices, HalvingSearch (candidates v) (steps v)) :
    2 ^ level * (∑ v ∈ vertices, steps v) ≤ level * leaves + requests := by
  have each : ∀ v ∈ vertices,
      2 ^ level * steps v ≤ level * 2 ^ level + candidates v := by
    intro v hv
    have hs := halving_search_steps_le_clog (traces v hv)
    have hm := Nat.clog_monotone 2 (Nat.le_succ (candidates v))
    exact le_trans (Nat.mul_le_mul_left _ (le_trans hs hm))
      (scaled_clog_bound (candidates v) level)
  have total := Finset.sum_le_sum each
  simp only [← Finset.mul_sum, Finset.sum_add_distrib, Finset.sum_const,
    smul_eq_mul] at total
  have hp := Nat.mul_le_mul_left level population
  nlinarith

private theorem dyadic_sum_identity (height : ℕ) :
    (∑ i ∈ Finset.range height, (1 : ℚ) / 2 ^ i) + 2 / 2 ^ height = 2 := by
  induction height with
  | zero => norm_num
  | succ height ih =>
    rw [Finset.sum_range_succ, pow_succ]
    have hp : (2 : ℚ) ^ height ≠ 0 := pow_ne_zero _ (by norm_num)
    field_simp at ih ⊢
    nlinarith

private theorem weighted_dyadic_sum_identity (height : ℕ) :
    (∑ i ∈ Finset.range height, (i : ℚ) / 2 ^ i) +
      (2 * (height : ℚ) + 2) / 2 ^ height = 2 := by
  induction height with
  | zero => norm_num
  | succ height ih =>
    rw [Finset.sum_range_succ, pow_succ]
    push_cast
    have hp : (2 : ℚ) ^ height ≠ 0 := pow_ne_zero _ (by norm_num)
    field_simp at ih ⊢
    nlinarith

/-- `height` here is the number of indexed levels. A tree whose maximum depth
is `H` has `H+1` such levels; alternatively its zero-work root may be omitted. -/
theorem dyadic_level_budget (height leaves requests : ℕ) (work : ℕ → ℕ)
    (level_bound : ∀ i < height, 2 ^ i * work i ≤ i * leaves + requests) :
    (∑ i ∈ Finset.range height, work i) ≤ 2 * leaves + 2 * requests := by
  have each : ∀ i ∈ Finset.range height,
      (work i : ℚ) ≤ ((i : ℚ) * leaves + requests) / 2 ^ i := by
    intro i hi
    have bound : (2 : ℚ) ^ i * work i ≤ (i : ℚ) * leaves + requests := by
      exact_mod_cast level_bound i (Finset.mem_range.mp hi)
    apply (le_div_iff₀ (pow_pos (by norm_num : (0 : ℚ) < 2) i)).2
    simpa [mul_comm] using bound
  have total := Finset.sum_le_sum each
  have distribute :
      (∑ i ∈ Finset.range height, ((i : ℚ) * leaves + requests) / 2 ^ i) =
      (leaves : ℚ) * (∑ i ∈ Finset.range height, (i : ℚ) / 2 ^ i) +
      (requests : ℚ) * (∑ i ∈ Finset.range height, (1 : ℚ) / 2 ^ i) := by
    simp only [Finset.mul_sum, ← Finset.sum_add_distrib]
    apply Finset.sum_congr rfl
    intro i _
    ring
  rw [distribute] at total
  have plain := dyadic_sum_identity height
  have weighted := weighted_dyadic_sum_identity height
  have hplain : (∑ i ∈ Finset.range height, (1 : ℚ) / 2 ^ i) ≤ 2 := by
    have : (0 : ℚ) ≤ 2 / 2 ^ height := by positivity
    linarith
  have hweighted : (∑ i ∈ Finset.range height, (i : ℚ) / 2 ^ i) ≤ 2 := by
    have : (0 : ℚ) ≤ (2 * (height : ℚ) + 2) / 2 ^ height := by positivity
    linarith
  have result : (∑ i ∈ Finset.range height, (work i : ℚ)) ≤
      2 * (leaves : ℚ) + 2 * (requests : ℚ) := by
    have hl := mul_le_mul_of_nonneg_left hweighted (Nat.cast_nonneg leaves : (0 : ℚ) ≤ _)
    have hr := mul_le_mul_of_nonneg_left hplain (Nat.cast_nonneg requests : (0 : ℚ) ≤ _)
    linarith
  exact_mod_cast result

/-- Total loop work. `height` counts levels, so use `H+1` for a tree of depth H.
The O(number of vertices) initial/final search work is charged separately. -/
theorem total_search_steps_le_linear {Vertex : Type} [DecidableEq Vertex]
    (height leaves requests : ℕ) (vertices : ℕ → Finset Vertex)
    (candidates steps : ℕ → Vertex → ℕ)
    (population : ∀ i < height, 2 ^ i * (vertices i).card ≤ leaves)
    (mass : ∀ i < height, (∑ v ∈ vertices i, candidates i v) ≤ requests)
    (traces : ∀ i < height, ∀ v ∈ vertices i,
      HalvingSearch (candidates i v) (steps i v)) :
    (∑ i ∈ Finset.range height, ∑ v ∈ vertices i, steps i v) ≤
      2 * leaves + 2 * requests := by
  apply dyadic_level_budget
  intro i hi
  exact level_search_budget (vertices i) (candidates i) (steps i) i leaves requests
    (population i hi) (mass i hi) (traces i hi)

/-- Instantiation with a constructive full-branching tree discharges the level
population bound. Cardinality correspondence, request mass and search traces
remain explicit; no theorem here extracts them from C++ execution. -/
theorem tree_search_steps_le_linear {Vertex : Type} [DecidableEq Vertex]
    {height : ℕ} (tree : KKTFullBranching.EqualDepthTree height)
    (requests : ℕ) (vertices : ℕ → Finset Vertex)
    (candidates steps : ℕ → Vertex → ℕ)
    (level_card : ∀ i < height + 1,
      (vertices i).card = KKTFullBranching.levelNodes tree i)
    (mass : ∀ i < height + 1, (∑ v ∈ vertices i, candidates i v) ≤ requests)
    (traces : ∀ i < height + 1, ∀ v ∈ vertices i,
      HalvingSearch (candidates i v) (steps i v)) :
    (∑ i ∈ Finset.range (height + 1), ∑ v ∈ vertices i, steps i v) ≤
      2 * KKTFullBranching.leaves tree + 2 * requests := by
  apply total_search_steps_le_linear (height + 1) (KKTFullBranching.leaves tree)
    requests vertices candidates steps _ mass traces
  intro i hi
  rw [level_card i hi, Nat.mul_comm]
  exact KKTFullBranching.level_nodes_mul_pow_le_leaves tree i

/-- Charge fixed search setup/final work once per vertex as well as the loop
bodies. The inclusive level count is proved to equal the tree's node count. -/
theorem tree_search_work_le_linear {Vertex : Type} [DecidableEq Vertex]
    {height : ℕ} (tree : KKTFullBranching.EqualDepthTree height)
    (requests fixedCost loopCost : ℕ) (vertices : ℕ → Finset Vertex)
    (candidates steps : ℕ → Vertex → ℕ)
    (level_card : ∀ i < height + 1,
      (vertices i).card = KKTFullBranching.levelNodes tree i)
    (mass : ∀ i < height + 1, (∑ v ∈ vertices i, candidates i v) ≤ requests)
    (traces : ∀ i < height + 1, ∀ v ∈ vertices i,
      HalvingSearch (candidates i v) (steps i v)) :
    fixedCost * (∑ i ∈ Finset.range (height + 1), (vertices i).card) +
      loopCost * (∑ i ∈ Finset.range (height + 1), ∑ v ∈ vertices i, steps i v) ≤
      2 * (fixedCost + loopCost) * KKTFullBranching.leaves tree +
        2 * loopCost * requests := by
  have calls : (∑ i ∈ Finset.range (height + 1), (vertices i).card) =
      KKTFullBranching.nodes tree := by
    calc
      _ = ∑ i ∈ Finset.range (height + 1), KKTFullBranching.levelNodes tree i :=
        Finset.sum_congr rfl (fun i hi => level_card i (Finset.mem_range.mp hi))
      _ = KKTFullBranching.nodes tree := KKTFullBranching.sum_level_nodes_eq_nodes tree
  rw [calls]
  have loop_bound := Nat.mul_le_mul_left loopCost
    (tree_search_steps_le_linear tree requests vertices candidates steps level_card mass traces)
  have fixed_bound := Nat.mul_le_mul_left fixedCost
    (le_of_lt (KKTFullBranching.nodes_lt_twice_leaves tree))
  nlinarith

end KKTPathSearch

#print axioms KKTPathSearch.halving_search_steps_le_clog
#print axioms KKTPathSearch.clog_le_level_plus_quotient
#print axioms KKTPathSearch.level_search_budget
#print axioms KKTPathSearch.dyadic_level_budget
#print axioms KKTPathSearch.total_search_steps_le_linear
#print axioms KKTPathSearch.tree_search_steps_le_linear
#print axioms KKTPathSearch.tree_search_work_le_linear
