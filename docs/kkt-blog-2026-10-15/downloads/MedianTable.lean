import Mathlib

/-!
A functional model of the repaired upper-median lookup table.  The bit masks
below are actual `Nat` bitwise expressions, not uninterpreted operations.
The list of set-bit positions is a specification; it is not computed by the
production algorithm.  The remaining C++/fixed-width/allocator refinement is
not claimed here.
-/

namespace KKTMedianTable

/-- Ascending set-bit positions below the word width. -/
def positions (width mask : Nat) : List Nat :=
  (List.range width).filter (mask.testBit ·)

/-- The precise two-AND expression used in `median_table.hpp`. -/
def inner (mask highest : Nat) : Nat :=
  (mask &&& (mask - 1)) &&& (2 ^ highest - 1)

/-- This is the data-dependency argument for an increasing-mask table fill. -/
theorem inner_lt {mask highest : Nat} (hm : 0 < mask) :
    inner mask highest < mask := by
  have ha : inner mask highest ≤ mask &&& (mask - 1) := Nat.and_le_left
  have hb : mask &&& (mask - 1) ≤ mask - 1 := Nat.and_le_right
  omega

@[simp] theorem positions_zero (width : Nat) : positions width 0 = [] := by
  simp [positions]

@[simp] theorem mem_positions {i width mask : Nat} :
    i ∈ positions width mask ↔ i < width ∧ mask.testBit i = true := by
  simp [positions]

/-- Expose the low bit, shifting every remaining position by one. -/
theorem positions_low (width mask : Nat) :
    positions (width + 1) mask =
      if mask.testBit 0 then 0 :: (positions width (mask / 2)).map Nat.succ
      else (positions width (mask / 2)).map Nat.succ := by
  simp [positions, List.range_succ_eq_map, List.filter_cons, List.filter_map,
    Nat.testBit_succ, Function.comp_def]

/-- Expose the high bit. -/
theorem positions_high (width mask : Nat) :
    positions (width + 1) mask =
      positions width mask ++ (if mask.testBit width then [width] else []) := by
  simp [positions, List.range_succ, List.filter_append, List.filter_cons]

/-- Clearing the low bit really removes the first set-bit position. -/
theorem clear_lowest_positions (width mask : Nat) :
    positions width (mask &&& (mask - 1)) = (positions width mask).tail := by
  induction width generalizing mask with
  | zero => simp [positions]
  | succ width ih =>
    have hz : (mask &&& (mask - 1)).testBit 0 = false := by
      rw [Nat.testBit_and, Nat.testBit_zero, Nat.testBit_zero]
      rcases Nat.mod_two_eq_zero_or_one mask with hm | hm
      · simp [hm]
      · have hp : (mask - 1) % 2 = 0 := by omega
        simp [hm, hp]
    rw [positions_low, hz]
    simp only [Bool.false_eq_true, ↓reduceIte, Nat.and_div_two]
    rcases Nat.mod_two_eq_zero_or_one mask with hm | hm
    · have hp : (mask - 1) / 2 = mask / 2 - 1 := by omega
      rw [hp, ih, positions_low]
      simp [Nat.testBit_zero, hm, List.map_tail]
    · have hp : (mask - 1) / 2 = mask / 2 := by omega
      rw [hp, Nat.and_self, positions_low]
      simp [Nat.testBit_zero, hm]

/-- AND with the mask below `highest` keeps exactly those lower positions. -/
theorem keep_below_positions (width mask highest : Nat) :
    positions width (mask &&& (2 ^ highest - 1)) =
      (positions width mask).filter (fun i => decide (i < highest)) := by
  simp only [positions, List.filter_filter, Nat.testBit_and,
    Nat.testBit_two_pow_sub_one]
  congr 1
  funext i
  exact Bool.and_comm _ _

/-- Exact bit-operation/list-specification bridge for the production expression. -/
theorem inner_positions (width mask highest : Nat) :
    positions width (inner mask highest) =
      ((positions width mask).tail).filter (fun i => decide (i < highest)) := by
  rw [inner, keep_below_positions, clear_lowest_positions]

/-- The upper median is the element at floor(length / 2). -/
def upperMedian (xs : List Nat) : Nat := xs[xs.length / 2]?.getD 0

/-- Removing one element at each end preserves the upper median when a
nonempty interior remains. No ordering hypothesis is needed for this identity. -/
theorem upperMedian_remove_extremes (lo hi : Nat) (xs : List Nat)
    (hne : xs ≠ []) : upperMedian (lo :: (xs ++ [hi])) = upperMedian xs := by
  have hlen : 0 < xs.length := List.length_pos_iff.mpr hne
  have hindex : (xs.length + 2) / 2 = xs.length / 2 + 1 := by omega
  have hlt : xs.length / 2 < xs.length := by omega
  simp only [upperMedian, List.length_cons, List.length_append, List.length_nil]
  rw [show xs.length + 1 + 1 = xs.length + 2 by omega, hindex,
    List.getElem?_cons_succ, List.getElem?_append_left hlt]

@[simp] theorem upperMedian_single (hi : Nat) : upperMedian [hi] = hi := by
  simp [upperMedian]

@[simp] theorem upperMedian_pair (lo hi : Nat) : upperMedian [lo, hi] = hi := by
  simp [upperMedian]

/-- Increasing the specification width beyond every set bit changes nothing. -/
theorem positions_width_stable {small large mask : Nat}
    (hw : small ≤ large) (hm : mask < 2 ^ small) :
    positions large mask = positions small mask := by
  induction large generalizing small with
  | zero =>
    have hs : small = 0 := by omega
    subst small
    rfl
  | succ large ih =>
    by_cases hs : small ≤ large
    · have hb : mask.testBit large = false := Nat.testBit_lt_two_pow
        (lt_of_lt_of_le hm (Nat.pow_le_pow_right (by decide) hs))
      rw [positions_high, hb]
      simpa using ih hs hm
    · have he : small = large + 1 := by omega
      subst small
      rfl

/-- The maintained highest-bit bounds determine the last set position. -/
theorem positions_highest {width mask highest : Nat}
    (hw : highest < width) (hlo : 2 ^ highest ≤ mask)
    (hhi : mask < 2 ^ (highest + 1)) :
    positions width mask = positions highest mask ++ [highest] := by
  have hp : 0 < 2 ^ highest := Nat.two_pow_pos highest
  have hd : mask / 2 ^ highest = 1 := by
    apply Nat.div_eq_of_lt_le
    · simpa using hlo
    · simpa [Nat.pow_succ, Nat.mul_comm] using hhi
  have hb : mask.testBit highest = true := by
    rw [Nat.testBit_eq_decide_div_mod_eq, hd]
    decide
  rw [positions_width_stable (by omega : highest + 1 ≤ width) hhi,
    positions_high, hb]
  rfl

/-- An in-range nonzero mask has a listed set position. -/
theorem positions_eq_nil_iff {width mask : Nat} (hm : mask < 2 ^ width) :
    positions width mask = [] ↔ mask = 0 := by
  constructor
  · intro he
    by_contra hn
    obtain ⟨i, hi⟩ := Nat.exists_testBit_of_ne_zero hn
    have hiw : i < width := by
      by_contra hnot
      have hp := Nat.pow_le_pow_right (n := 2) (by decide) (by omega : width ≤ i)
      have hib := Nat.ge_two_pow_of_testBit hi
      omega
    have hmem : i ∈ positions width mask := mem_positions.mpr ⟨hiw, hi⟩
    simp [he] at hmem
  · rintro rfl
    exact positions_zero width

/-- Correctness of one production table entry, with earlier entries already
correct. The highest-bit bounds are the ordinary loop invariant. -/
theorem entry_correct {width mask highest : Nat} (table : Nat → Nat)
    (hm : mask < 2 ^ width) (hlo : 2 ^ highest ≤ mask)
    (hhi : mask < 2 ^ (highest + 1))
    (previous : ∀ j < mask, table j = upperMedian (positions width j)) :
    (if inner mask highest = 0 then highest else table (inner mask highest)) =
      upperMedian (positions width mask) := by
  have hp : 0 < mask := lt_of_lt_of_le (Nat.two_pow_pos highest) hlo
  have hw : highest < width := by
    by_contra hn
    have hpow := Nat.pow_le_pow_right (n := 2) (by decide) (by omega : width ≤ highest)
    omega
  have hbits := positions_highest hw hlo hhi
  have hinbound : inner mask highest < 2 ^ width := lt_trans (inner_lt hp) hm
  cases he : positions highest mask with
  | nil =>
    have hinbits : positions width (inner mask highest) = [] := by
      rw [inner_positions, hbits, he]
      simp
    have hin : inner mask highest = 0 := (positions_eq_nil_iff hinbound).mp hinbits
    simp [hin, hbits, he]
  | cons lo xs =>
    have hall : ∀ i ∈ xs, i < highest := by
      intro i hi
      have hmem : i ∈ positions highest mask := by simp [he, hi]
      exact (mem_positions.mp hmem).1
    have hinbits : positions width (inner mask highest) = xs := by
      rw [inner_positions, hbits, he]
      have hf : xs.filter (fun i => decide (i < highest)) = xs := by
        apply List.filter_eq_self.mpr
        intro i hi
        simpa using hall i hi
      simp [List.filter_append, hf]
    by_cases hx : xs = []
    · have hin : inner mask highest = 0 := (positions_eq_nil_iff hinbound).mp (hinbits.trans hx)
      simp [hin, hbits, he, hx]
    · have hin : inner mask highest ≠ 0 := by
        intro hz
        have := hinbits
        rw [hz, positions_zero] at this
        exact hx this.symm
      rw [if_neg hin, previous _ (inner_lt hp), hinbits, hbits, he]
      exact (upperMedian_remove_extremes lo highest xs hx).symm

/-- The highest-index update in the C++ ascending loop. -/
def advanceHighest (mask highest : Nat) : Nat :=
  if mask = 2 ^ (highest + 1) then highest + 1 else highest

/-- The update preserves its power-of-two interval when the mask increments. -/
theorem advanceHighest_bounds {mask highest : Nat}
    (hlo : 2 ^ highest ≤ mask) (hhi : mask < 2 ^ (highest + 1)) :
    2 ^ advanceHighest (mask + 1) highest ≤ mask + 1 ∧
      mask + 1 < 2 ^ (advanceHighest (mask + 1) highest + 1) := by
  unfold advanceHighest
  split_ifs with he
  · constructor
    · omega
    · rw [he, Nat.pow_succ]
      have hp := Nat.two_pow_pos (highest + 1)
      omega
  · constructor <;> omega

/-- Preallocated array state. `wordOps` is the explicit RAM ledger below;
it is not a claim about Lean's runtime or the C++ compiler's instruction count. -/
structure TableState where
  values : Array Nat
  highestBit : Nat
  highestIndex : Nat
  iterations : Nat
  wordOps : Nat

def nextIndex (s : TableState) (mask : Nat) : Nat :=
  if mask = s.highestBit * 2 then s.highestIndex + 1 else s.highestIndex

def nextBit (s : TableState) (mask : Nat) : Nat :=
  if mask = s.highestBit * 2 then mask else s.highestBit

def childMask (s : TableState) (mask : Nat) : Nat :=
  (mask &&& (mask - 1)) &&& (nextBit s mask - 1)

/-- The concrete child address precedes the current write address, independently
of whether the highest-bit invariant holds. -/
theorem childMask_lt (s : TableState) {mask : Nat} (hm : 0 < mask) :
    childMask s mask < mask := by
  have ha : childMask s mask ≤ mask &&& (mask - 1) := Nat.and_le_left
  have hb : mask &&& (mask - 1) ≤ mask - 1 := Nat.and_le_right
  omega

def entryValue (s : TableState) (mask : Nat) : Nat :=
  if childMask s mask = 0 then nextIndex s mask
  else s.values[childMask s mask]?.getD 0

/-- A source-shaped word-RAM ledger. The ten fixed units are the loop guard,
threshold multiply/comparison, two subtractions, two ANDs, zero comparison,
array write, and mask increment. A boundary adds three units (highest-bit
assignment, index increment, index assignment); a nonzero child adds one
indexed read. Register/field access and branch dispatch are not charged
separately. Changing that convention changes the constant, not the bound.
All arithmetic values/indices must fit a word, and indexed access must have
unit cost. Allocation, C++ semantics and compiler execution are not refined. -/
def stepCharge (s : TableState) (mask : Nat) : Nat :=
  10 + (if mask = s.highestBit * 2 then 3 else 0) +
    (if childMask s mask = 0 then 0 else 1)

theorem stepCharge_le (s : TableState) (mask : Nat) : stepCharge s mask ≤ 14 := by
  unfold stepCharge
  split_ifs <;> omega

/-- One preallocated array write; all specification lists are absent. -/
def step (s : TableState) (mask : Nat) : TableState where
  values := s.values.setIfInBounds mask (entryValue s mask)
  highestBit := nextBit s mask
  highestIndex := nextIndex s mask
  iterations := s.iterations + 1
  wordOps := s.wordOps + stepCharge s mask

/-- Fill masks 1 through `count` in increasing order. The intended domain is
`count < 2^width`; the theorem below proves every access stays in range there.
The array is zero-initialized once, exactly as in the production routine. -/
def fill (width : Nat) : Nat → TableState
  | 0 => ⟨Array.replicate (2 ^ width) 0, 1, 0, 0, 0⟩
  | count + 1 => step (fill width count) (count + 1)

/-- The two maintained fields implement the power-of-two invariant without
evaluating `log2`, set-bit lists, or exponentiation inside the fill step. -/
theorem next_bounds {s : TableState} {mask : Nat}
    (hbit : s.highestBit = 2 ^ s.highestIndex)
    (hlo : 2 ^ s.highestIndex ≤ mask)
    (hhi : mask ≤ 2 ^ (s.highestIndex + 1)) :
    nextBit s mask = 2 ^ nextIndex s mask ∧
      2 ^ nextIndex s mask ≤ mask ∧ mask < 2 ^ (nextIndex s mask + 1) := by
  by_cases he : mask = s.highestBit * 2
  · have hpow : mask = 2 ^ (s.highestIndex + 1) := by
      simpa [hbit, Nat.pow_succ] using he
    simp only [nextBit, nextIndex, if_pos he]
    refine ⟨hpow, ?_, ?_⟩
    · omega
    · rw [hpow, Nat.pow_succ]
      have hp := Nat.two_pow_pos (s.highestIndex + 1)
      omega
  · have hne : mask ≠ 2 ^ (s.highestIndex + 1) := by
      simpa [hbit, Nat.pow_succ] using he
    simp only [nextBit, nextIndex, if_neg he]
    exact ⟨hbit, hlo, by omega⟩

theorem step_prefix_correct {width mask : Nat} {s : TableState}
    (hsize : s.values.size = 2 ^ width)
    (hm : mask < 2 ^ width)
    (hb : nextBit s mask = 2 ^ nextIndex s mask)
    (hlo : 2 ^ nextIndex s mask ≤ mask)
    (hhi : mask < 2 ^ (nextIndex s mask + 1))
    (previous : ∀ j < mask, s.values[j]?.getD 0 = upperMedian (positions width j)) :
    ∀ j ≤ mask, (step s mask).values[j]?.getD 0 = upperMedian (positions width j) := by
  have hv : entryValue s mask = upperMedian (positions width mask) := by
    unfold entryValue childMask
    rw [hb]
    exact entry_correct (fun j => s.values[j]?.getD 0) hm hlo hhi previous
  intro j hj
  by_cases he : mask = j
  · subst j
    simpa [step, Array.getD_getElem?_setIfInBounds, hsize, hm] using hv
  · have hjm : j < mask := by omega
    simpa [step, Array.getElem?_setIfInBounds_ne he] using previous j hjm

/-- Full ascending-array correctness and highest-bit invariants. This theorem
contains no assumption that a previously filled table is already correct. -/
theorem fill_invariant (width count : Nat) (hc : count < 2 ^ width) :
    (fill width count).values.size = 2 ^ width ∧
    (fill width count).highestBit = 2 ^ (fill width count).highestIndex ∧
    2 ^ (fill width count).highestIndex ≤ max 1 count ∧
    max 1 count < 2 ^ ((fill width count).highestIndex + 1) ∧
    ∀ j ≤ count, (fill width count).values[j]?.getD 0 = upperMedian (positions width j) := by
  induction count with
  | zero =>
    simp only [fill, Array.size_replicate, Nat.pow_zero, Nat.zero_add,
      Nat.max_eq_left (by omega : 0 ≤ 1)]
    refine ⟨trivial, trivial, by omega, by decide, ?_⟩
    intro j hj
    have hjz : j = 0 := by omega
    subst j
    simp [positions, upperMedian]
  | succ count ih =>
    have hc0 : count < 2 ^ width := by omega
    obtain ⟨hsize, hbit, hlo, hhi, htable⟩ := ih hc0
    have hlo' : 2 ^ (fill width count).highestIndex ≤ count + 1 := by omega
    have hhi' : count + 1 ≤ 2 ^ ((fill width count).highestIndex + 1) := by omega
    obtain ⟨hb, hl, hh⟩ := next_bounds hbit hlo' hhi'
    refine ⟨?_, hb, ?_, ?_, ?_⟩
    · simpa [fill, step] using hsize
    · simpa [fill, step, Nat.max_eq_right (by omega : 1 ≤ count + 1)] using hl
    · simpa [fill, step, Nat.max_eq_right (by omega : 1 ≤ count + 1)] using hh
    · apply step_prefix_correct hsize hc hb hl hh
      intro j hj
      exact htable j (by omega)

/-- One body invocation for each nonzero mask, not recursive evaluation of
the median of each mask. -/
theorem fill_iterations (width count : Nat) : (fill width count).iterations = count := by
  induction count with
  | zero => rfl
  | succ count ih => simpa [fill, step] using congrArg Nat.succ ih

/-- Every table write and possible indexed read is in range in an intended
fill step. The read additionally targets an already completed entry. -/
theorem fill_accesses_in_bounds (width count : Nat) (hc : count + 1 < 2 ^ width) :
    count + 1 < (fill width count).values.size ∧
    childMask (fill width count) (count + 1) < count + 1 ∧
    childMask (fill width count) (count + 1) < (fill width count).values.size := by
  have hs := (fill_invariant width count (by omega : count < 2 ^ width)).1
  have hl := childMask_lt (fill width count) (by omega : 0 < count + 1)
  rw [hs]
  exact ⟨hc, hl, lt_trans hl hc⟩

theorem fill_wordOps_le (width count : Nat) : (fill width count).wordOps ≤ 14 * count := by
  induction count with
  | zero => simp [fill]
  | succ count ih =>
    have hs := stepCharge_le (fill width count) (count + 1)
    simp only [fill, step]
    omega

/-- The completed table has the specified upper median at every in-range mask. -/
theorem full_table_correct (width mask : Nat) (hm : mask < 2 ^ width) :
    (fill width (2 ^ width - 1)).values[mask]?.getD 0 =
      upperMedian (positions width mask) := by
  have hp := Nat.two_pow_pos width
  have hc : 2 ^ width - 1 < 2 ^ width := by omega
  exact (fill_invariant width (2 ^ width - 1) hc).2.2.2.2 mask (by omega)

/-- One final failed loop guard, one initialization write per slot, and the
explicit body ledger. Fixed pre-loop setup (length computation, initial
highest-bit/index assignments, vector bookkeeping) and allocation are outside
this ledger; they must be charged separately when embedding this component. -/
def fullWordCost (width : Nat) : Nat :=
  1 + 2 ^ width + (fill width (2 ^ width - 1)).wordOps

theorem fullWordCost_le (width : Nat) : fullWordCost width ≤ 1 + 15 * 2 ^ width := by
  have hw := fill_wordOps_le width (2 ^ width - 1)
  unfold fullWordCost
  omega

end KKTMedianTable

#print axioms KKTMedianTable.inner_lt
#print axioms KKTMedianTable.clear_lowest_positions
#print axioms KKTMedianTable.inner_positions
#print axioms KKTMedianTable.upperMedian_remove_extremes
#print axioms KKTMedianTable.entry_correct
#print axioms KKTMedianTable.next_bounds
#print axioms KKTMedianTable.fill_invariant
#print axioms KKTMedianTable.fill_iterations
#print axioms KKTMedianTable.fill_accesses_in_bounds
#print axioms KKTMedianTable.full_table_correct
#print axioms KKTMedianTable.fill_wordOps_le
#print axioms KKTMedianTable.fullWordCost_le
