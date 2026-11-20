import MedianTable
import PathSearchBudget

/-! Cost of the bit-mask median search in `compressed_tree_path_maxima::visit`.
The mask fits in `width` bits. The C++ weight comparison selects either branch,
so we parameterize its Boolean value. The returned search index and the `down`
and request-propagation steps are outside this loop-count model. -/
namespace KKTSearchRefinement
open KKTMedianTable

private theorem split_at_index (xs : List Nat) (sorted : xs.Pairwise (· < ·))
    (i : Nat) (hi : i < xs.length) :
    (xs.filter (fun x => decide (x < xs[i]))).length = i ∧
    (xs.filter (fun x => decide (xs[i] ≤ x))).length = xs.length - i := by
  induction xs generalizing i with
  | nil => simp at hi
  | cons a xs ih =>
    obtain ⟨head, tail⟩ := List.pairwise_cons.mp sorted
    cases i with
    | zero =>
      have lower : xs.filter (fun x => decide (x < a)) = [] := by
        apply List.filter_eq_nil_iff.mpr
        intro x hx
        simpa using (not_lt_of_gt (head x hx))
      have upper : xs.filter (fun x => decide (a ≤ x)) = xs := by
        apply List.filter_eq_self.mpr
        intro x hx
        simpa using (le_of_lt (head x hx))
      simp [lower, upper]
    | succ i =>
      have hi' : i < xs.length := by simpa using hi
      have hlt := head xs[i] (List.getElem_mem hi')
      obtain ⟨left, right⟩ := ih tail i hi'
      simp [hlt, not_le_of_gt hlt, left, right,
        Nat.succ_sub_succ_eq_sub]

/-- Actual array lookup in the completed upper-median table. -/
def pivot (width bits : Nat) : Nat :=
  (fill width (2 ^ width - 1)).values[bits]?.getD 0

/-- Low branch keeps positions strictly below the pivot. High branch uses
the width-bit complement of the same low mask and retains the pivot itself. -/
def update (width bits middle : Nat) (high : Bool) : Nat :=
  let low := 2 ^ middle - 1
  bits &&& (if high then (2 ^ width - 1) ^^^ low else low)

theorem update_le (width bits middle : Nat) (high : Bool) :
    update width bits middle high ≤ bits := Nat.and_le_left

private theorem positions_high_branch (width bits middle : Nat) :
    positions width (update width bits middle true) =
      (positions width bits).filter (fun i => decide (middle ≤ i)) := by
  simp only [update, ↓reduceIte, positions, List.filter_filter]
  apply List.filter_congr
  intro i hi
  have hw : i < width := List.mem_range.mp hi
  simp only [Nat.testBit_and, Nat.testBit_xor, Nat.testBit_two_pow_sub_one,
    decide_eq_true hw]
  by_cases hm : i < middle <;> by_cases hb : bits.testBit i <;> simp_all

/-- The exact sizes of both branches for a nonempty in-range mask. -/
theorem update_card (width bits : Nat) (hb : bits < 2 ^ width) (hn : bits ≠ 0)
    (high : Bool) :
    let xs := positions width bits
    let mid := pivot width bits
    (positions width (update width bits mid high)).length =
      if high then xs.length - xs.length / 2 else xs.length / 2 := by
  dsimp only
  let xs := positions width bits
  have hne : xs ≠ [] := fun h => hn ((positions_eq_nil_iff hb).mp h)
  have hlen := List.length_pos_iff.mpr hne
  have hidx : xs.length / 2 < xs.length := by omega
  have hsort : xs.Pairwise (· < ·) := List.pairwise_lt_range.filter _
  have hmid : pivot width bits = xs[xs.length / 2] := by
    rw [pivot, full_table_correct width bits hb]
    change xs[xs.length / 2]?.getD 0 = _
    rw [List.getElem?_eq_getElem hidx]; rfl
  obtain ⟨lo, up⟩ := split_at_index xs hsort _ hidx
  cases high with
  | false =>
    rw [hmid]
    simpa only [update, Bool.false_eq_true, ↓reduceIte, keep_below_positions] using lo
  | true =>
    rw [hmid, positions_high_branch]
    exact up

private theorem singleton_iff {width bits : Nat} (hb : bits < 2 ^ width)
    :
    bits = 2 ^ pivot width bits ↔ (positions width bits).length = 1 := by
  constructor
  · intro eq
    let j := pivot width bits
    have hpow : bits = 2 ^ j := eq
    have hj : j < width := by
      by_contra! h
      exact (not_le_of_gt hb) (hpow ▸ Nat.pow_le_pow_right (by decide) h)
    rw [hpow, positions_highest hj (by omega) (by
      have := Nat.two_pow_pos j; rw [Nat.pow_succ]; omega)]
    have hempty : positions j (2^j) = [] := by
      apply List.filter_eq_nil_iff.mpr
      intro i hi
      have il := List.mem_range.mp hi
      simp [Nat.ne_of_gt il]
    simp [hempty]
  · intro one
    obtain ⟨j, he⟩ := List.length_eq_one_iff.mp one
    have hp : pivot width bits = j := by
      simp [pivot, full_table_correct width bits hb, he]
    rw [hp]
    apply Nat.eq_of_testBit_eq
    intro i
    rw [Nat.testBit_two_pow]
    by_cases hij : j = i
    · subst i
      have hmem : j ∈ positions width bits := by simp [he]
      simpa using (mem_positions.mp hmem).2
    · have hno : bits.testBit i = false := by
        by_contra! hi
        have hwidth : i < width := by
          by_contra! h
          exact hi (Nat.testBit_lt_two_pow
            (lt_of_lt_of_le hb (Nat.pow_le_pow_right (by decide) h)))
        have hmem := mem_positions.mpr ⟨hwidth, eq_true_of_ne_false hi⟩
        rw [he, List.mem_singleton] at hmem
        exact hij hmem.symm
      simp [hij,hno]


abbrev Mask (width : Nat) := Fin (2 ^ width)

def candidates {width : Nat} (bits : Mask width) : Nat :=
  (positions width bits.val).length

/-- The source's empty-set return and singleton-loop exit. -/
def finished {width : Nat} (bits : Mask width) : Prop :=
  bits.val = 0 ∨ bits.val = 2 ^ pivot width bits.val

instance {width : Nat} (bits : Mask width) : Decidable (finished bits) :=
  inferInstanceAs (Decidable (_ ∨ _))

theorem finished_iff {width : Nat} (bits : Mask width) :
    finished bits ↔ candidates bits ≤ 1 := by
  unfold finished candidates
  have hz := positions_eq_nil_iff bits.isLt
  have hs := singleton_iff bits.isLt
  rw [← List.length_eq_zero_iff] at hz
  omega

/-- One choice of the comparison branch, staying inside the table. -/
def nextMask {width : Nat} (bits : Mask width) (high : Bool) : Mask width :=
  ⟨update width bits.val (pivot width bits.val) high, lt_of_le_of_lt (update_le ..) bits.isLt⟩

theorem next_card_bound {width : Nat} {bits : Mask width} (run : ¬ finished bits)
    (high : Bool) :
    0 < candidates (nextMask bits high) ∧
    candidates (nextMask bits high) ≤ (candidates bits + 1) / 2 := by
  have many : 2 ≤ candidates bits := Nat.lt_of_not_ge (fun small => run ((finished_iff bits).mpr small))
  have existsBit : bits.val ≠ 0 := fun he => run (Or.inl he)
  have exactSize := update_card width bits.val bits.isLt existsBit high
  change (positions width bits.val).length ≥ 2 at many
  unfold candidates nextMask
  dsimp only
  cases high <;> simp only [Bool.false_eq_true, ↓reduceIte] at exactSize <;> omega

/-- Counts loop-body visits using the two source guards, lookup and bit update.
`choose j` stands for `weight_[path_[j]] > weight` during this invocation.
This mathematical execution recomputes the extensional lookup table in `pivot`.
Production builds it once. The theorem counts iterations, not Lean runtime. -/
def iterations {width : Nat} (choose : Nat → Bool) (bits : Mask width) : Nat :=
  if h : finished bits then 0
  else iterations choose (nextMask bits (choose (pivot width bits.val))) + 1
termination_by candidates bits
decreasing_by
  have hhalf := (next_card_bound h (choose (pivot width bits.val))).2
  have hmany : 2 ≤ candidates bits := Nat.lt_of_not_ge (fun small => h ((finished_iff bits).mpr small))
  omega

/-- The real bit-update model realizes the formerly assumed halving trace. -/
theorem realizes_halving {width : Nat} (choose : Nat → Bool) (bits : Mask width) :
    KKTPathSearch.HalvingSearch (candidates bits) (iterations choose bits) := by
  rw [iterations]
  split
  next small => exact .stop _ ((finished_iff bits).mp small)
  next large =>
    have many : 2 ≤ candidates bits := Nat.lt_of_not_ge (fun small => large ((finished_iff bits).mpr small))
    have half := (next_card_bound large (choose (pivot width bits.val))).2
    exact .step many half (realizes_halving choose _)
termination_by candidates bits
decreasing_by
  omega

theorem iterations_le_clog {width : Nat} (choose : Nat → Bool) (bits : Mask width) :
    iterations choose bits ≤ Nat.clog 2 (candidates bits) :=
  KKTPathSearch.halving_search_steps_le_clog (realizes_halving choose bits)

/-- For these concrete mask searches, no per-vertex halving hypothesis remains.
The C++ construction of the indexed levels and their request-mass bound still
need their own refinement and proofs. The constant counts loop bodies only. -/
theorem tree_iterations_le_linear {Vertex : Type} [DecidableEq Vertex]
    {height width : Nat} (tree : KKTFullBranching.EqualDepthTree height)
    (requests : Nat) (vertices : Nat → Finset Vertex)
    (bits : Nat → Vertex → Mask width) (choose : Nat → Vertex → Nat → Bool)
    (levelCard : ∀ i < height + 1,
      (vertices i).card = KKTFullBranching.levelNodes tree i)
    (requestMass : ∀ i < height + 1,
      (∑ v ∈ vertices i, candidates (bits i v)) ≤ requests) :
    (∑ i ∈ Finset.range (height + 1),
      ∑ v ∈ vertices i, iterations (choose i v) (bits i v)) ≤
      2 * KKTFullBranching.leaves tree + 2 * requests :=
  KKTPathSearch.tree_search_steps_le_linear tree requests vertices
    (fun i v => candidates (bits i v)) (fun i v => iterations (choose i v) (bits i v))
    levelCard requestMass (fun i _ v _ => realizes_halving (choose i v) (bits i v))

end KKTSearchRefinement

#print axioms KKTSearchRefinement.update_card
#print axioms KKTSearchRefinement.finished_iff
#print axioms KKTSearchRefinement.realizes_halving
#print axioms KKTSearchRefinement.iterations_le_clog
#print axioms KKTSearchRefinement.tree_iterations_le_linear
