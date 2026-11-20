import DownRefinement

/-! Whole-tree accounting for the compressed verifier's search loops. -/
namespace KKTPropagationCost
open KKTMedianTable KKTSearchRefinement KKTDownRefinement KKTFullBranching

def bitCount {w : Nat} (x : BitVec w) : Nat := (positions w x.toNat).length

private theorem op_counts {w : Nat} (x y : BitVec w) (k : Nat) :
    (positions k (x ||| y).toNat).length ≤
      (positions k x.toNat).length + (positions k y.toNat).length ∧
    (positions k (x &&& y).toNat).length ≤ (positions k x.toNat).length := by
  induction k with
  | zero => simp [positions]
  | succ k ih =>
    simp only [positions_high, List.length_append]
    change (positions k (x ||| y).toNat).length +
        (if (x ||| y).getLsbD k then [k] else []).length ≤
      (positions k x.toNat).length + (if x.getLsbD k then [k] else []).length +
      ((positions k y.toNat).length + (if y.getLsbD k then [k] else []).length) ∧
      (positions k (x &&& y).toNat).length + (if (x &&& y).getLsbD k then [k] else []).length ≤
      (positions k x.toNat).length + (if x.getLsbD k then [k] else []).length
    simp only [BitVec.toNat_or, BitVec.toNat_and] at ih
    cases hx : x.getLsbD k <;> cases hy : y.getLsbD k <;> simp [hx,hy] <;> omega

/-- Union of a list of bit masks, beginning with a given initial mask. -/
def joinWords {w : Nat} (base : BitVec w) (xs : List (BitVec w)) : BitVec w :=
  xs.foldr (· ||| ·) base

private theorem join_budget {w : Nat} (base : BitVec w) (xs : List (BitVec w)) :
    bitCount (joinWords base xs) ≤ bitCount base + (xs.map bitCount).sum := by
  induction xs with
  | nil => simp [joinWords]
  | cons a l ih =>
    have h := (op_counts a (joinWords base l) w).1
    change bitCount (a ||| joinWords base l) ≤ bitCount a + bitCount (joinWords base l) at h
    change bitCount (a ||| joinWords base l) ≤ _
    simp only [List.map_cons, List.sum_cons]
    omega

def oneRequest {w : Nat} (depth : Fin w) : BitVec w := BitVec.ofNat w (2^depth.val)

private theorem one_count {w : Nat} (d : Fin w) : bitCount (oneRequest d) = 1 := by
  have hlt : 2^d.val < 2^w := Nat.pow_lt_pow_right (by decide) d.isLt
  have hempty : positions d.val (2^d.val) = [] := by
    apply List.filter_eq_nil_iff.mpr
    intro i hi
    have il := List.mem_range.mp hi
    simp [Nat.ne_of_gt il]
  simp only [bitCount, oneRequest, BitVec.toNat_ofNat, Nat.mod_eq_of_lt hlt]
  rw [positions_highest d.isLt (by omega) (by
    have := Nat.two_pow_pos d.val; rw [Nat.pow_succ]; omega), hempty]
  rfl

/-- Local requests may repeat, just as two calls can request the same depth. -/
structure Inputs (w : Nat) where
  requests : List (Fin w)
  state : BitVec w
  above : Nat → Bool

def localMask {w : Nat} (u : Inputs w) := joinWords 0 (u.requests.map oneRequest)

private theorem local_budget {w : Nat} (u : Inputs w) :
    bitCount (localMask u) ≤ u.requests.length := by
  have h := join_budget (0 : BitVec w) (u.requests.map oneRequest)
  have hz : bitCount (0 : BitVec w) = 0 := by simp [bitCount]
  rw [hz, Nat.zero_add] at h
  simpa [localMask, List.map_map, Function.comp_def, one_count] using h

/-- Same full-branching shape as the verifier's tree, with data on every
vertex. Children form disjoint subtrees by the inductive type. -/
inductive InputTree (w : Nat) : Nat → Type
  | leaf (u : Inputs w) : InputTree w 0
  | branch {h arity : Nat} (u : Inputs w) (two : 2 ≤ arity)
      (children : Fin arity → InputTree w h) : InputTree w (h+1)

def shape {w : Nat} : {h : Nat} → InputTree w h → EqualDepthTree h
  | _, .leaf _ => .leaf
  | _, .branch _ two children => .branch two (fun i => shape (children i))

def input {w : Nat} : {h : Nat} → InputTree w h → Inputs w
  | _, .leaf u => u
  | _, .branch u _ _ => u

def requestCount {w : Nat} : {h : Nat} → InputTree w h → Nat
  | _, .leaf u => u.requests.length
  | _, .branch u _ children => u.requests.length + ∑ i, requestCount (children i)

/-- Postorder propagation with the source's clear-at-parent-depth transition. -/
def propagated {w : Nat} : {h : Nat} → InputTree w h → Nat → BitVec w
  | _, .leaf u, _ => localMask u
  | _, .branch u _ children, depth => joinWords (localMask u) (List.ofFn fun i =>
      propagated (children i) (depth+1) &&& ~~~((1 : BitVec w) <<< depth))

theorem propagated_le_requests {w h : Nat} (tree : InputTree w h) (depth : Nat) :
    bitCount (propagated tree depth) ≤ requestCount tree := by
  induction tree generalizing depth with
  | leaf u => exact local_budget u
  | @branch h a u two children ih =>
    unfold propagated requestCount
    apply le_trans (join_budget ..)
    apply Nat.add_le_add (local_budget _) _
    rw [List.map_ofFn, List.sum_ofFn]
    apply Finset.sum_le_sum
    intro i _
    exact le_trans (op_counts _ _ w).2 (ih i _)

/-- A single visit uses the propagated requests and given path state. -/
def visitLoops {w h : Nat} (tree : InputTree w h) (depth : Nat) : Nat :=
  iterations (input tree).above (asMask (down (propagated tree depth) (input tree).state))

private theorem scaled_visit {w h : Nat} (tree : InputTree w h) (depth : Nat) :
    2^h * visitLoops tree depth ≤ h * leaves (shape tree) + requestCount tree := by
  let bits := asMask (down (propagated tree depth) (input tree).state)
  have hm : candidates bits ≤ requestCount tree :=
    le_trans (down_length_le _ _) (propagated_le_requests tree depth)
  have steps := iterations_le_clog (input tree).above bits
  have mono := Nat.clog_monotone 2 (Nat.le_succ (candidates bits))
  have hs := Nat.mul_le_mul_left (2 ^ h) (le_trans steps mono)
  have envelope := KKTPathSearch.scaled_clog_bound (candidates bits) h
  have hl := Nat.mul_le_mul_left h (pow_height_le_leaves (shape tree))
  change 2^h * iterations (input tree).above bits ≤ _
  exact le_trans hs (le_trans envelope (Nat.add_le_add hl hm))

/-- Total loop iterations at one level above the leaves, evaluated by
descending actual children. This requires no external level enumeration. -/
def levelLoops {w : Nat} : {h : Nat} → InputTree w h → Nat → Nat → Nat
  | 0, .leaf u, depth, i => if i = 0 then visitLoops (.leaf u) depth else 0
  | h+1, .branch u two children, depth, i =>
      if i = h+1 then visitLoops (.branch u two children) depth
      else ∑ j, levelLoops (children j) (depth+1) i

theorem level_budget {w h : Nat} (tree : InputTree w h) (depth i : Nat) :
    2^i * levelLoops tree depth i ≤ i * leaves (shape tree) + requestCount tree := by
  induction tree generalizing depth with
  | leaf u =>
    by_cases hi : i = 0
    · subst i; simpa only [levelLoops, if_true] using scaled_visit (.leaf u) depth
    · simp [levelLoops, hi]
  | @branch h a u two children ih =>
    by_cases hi : i = h+1
    · subst i; simpa only [levelLoops, if_true] using scaled_visit (.branch u two children) depth
    · simp only [levelLoops, if_neg hi, shape, leaves, requestCount, Finset.mul_sum]
      have s := Finset.sum_le_sum (fun (j : Fin a) (_ : j ∈ Finset.univ) => ih j (depth+1))
      simp only [Finset.sum_add_distrib] at s
      omega

theorem total_loops_le_linear {w h : Nat} (tree : InputTree w h) :
    (∑ i ∈ Finset.range (h+1), levelLoops tree 0 i) ≤
      2 * leaves (shape tree) + 2 * requestCount tree :=
  KKTPathSearch.dyadic_level_budget (h+1) _ _ _ (fun i _ => level_budget tree 0 i)

/-- One visit of the root, then recursively one visit of each child. -/
def allLoops {w : Nat} : {h : Nat} → InputTree w h → Nat → Nat
  | _, .leaf u, depth => visitLoops (.leaf u) depth
  | _, .branch u two children, depth => visitLoops (.branch u two children) depth +
      ∑ j, allLoops (children j) (depth+1)

theorem levels_count_all {w h : Nat} (tree : InputTree w h) (depth : Nat) :
    (∑ i ∈ Finset.range (h+1), levelLoops tree depth i) = allLoops tree depth := by
  induction tree generalizing depth with
  | leaf u => simp [levelLoops, allLoops]
  | @branch h a u two children ih =>
    rw [Finset.sum_range_succ]
    have below : (∑ i ∈ Finset.range (h+1), levelLoops (.branch u two children) depth i) =
        ∑ i ∈ Finset.range (h+1), ∑ j, levelLoops (children j) (depth+1) i := by
      apply Finset.sum_congr rfl
      intro i hi
      simp [levelLoops, Nat.ne_of_lt (Finset.mem_range.mp hi)]
    rw [below, Finset.sum_comm]
    simp only [ih, levelLoops, ↓reduceIte, allLoops, Nat.add_comm]

/-- Counts every binary-search loop iteration in a direct traversal, for
arbitrary per-visit path states and comparison outcomes at each bit position.
R counts the original request list lengths, including duplicate depths. -/
theorem traversal_loops_le_linear {w h : Nat} (tree : InputTree w h) :
    allLoops tree 0 ≤ 2 * leaves (shape tree) + 2 * requestCount tree := by
  rw [← levels_count_all]
  exact total_loops_le_linear tree

end KKTPropagationCost

#print axioms KKTPropagationCost.propagated_le_requests
#print axioms KKTPropagationCost.level_budget
#print axioms KKTPropagationCost.total_loops_le_linear

#print axioms KKTPropagationCost.levels_count_all
#print axioms KKTPropagationCost.traversal_loops_le_linear
