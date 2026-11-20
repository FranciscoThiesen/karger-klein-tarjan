import SearchRefinement
import Init.Data.BitVec.Bitblast

/-! Bound the number of candidates produced by the verifier's word operation.
The bit-level argument works for arbitrary positive word sizes, and width zero.
The two inputs are operands in the order used by the production `down` helper.
-/
namespace KKTDownRefinement
open KKTMedianTable KKTSearchRefinement

/-- `b & (~(a | b) ^ (a + (a | ~b)))` in fixed-width arithmetic. -/
def down {w : Nat} (a b : BitVec w) : BitVec w :=
  b &&& (~~~(a ||| b) ^^^ (a + (a ||| ~~~b)))

/-- Carry into bit `i` of the only addition in `down`. -/
def pending {w : Nat} (a b : BitVec w) (i : Nat) : Bool :=
  BitVec.carry i a (a ||| ~~~b) false

theorem down_bit {w i : Nat} (a b : BitVec w) (hi : i < w) :
    (down a b).getLsbD i = (b.getLsbD i && pending a b i) := by
  simp only [down, BitVec.getLsbD_and, BitVec.getLsbD_xor,
    BitVec.getLsbD_add hi, BitVec.getLsbD_not, decide_eq_true hi, Bool.true_and,
    BitVec.getLsbD_or, pending]
  cases a.getLsbD i <;> cases b.getLsbD i <;> cases BitVec.carry i a (a ||| ~~~b) false <;> rfl

theorem pending_succ {w i : Nat} (a b : BitVec w) (hi : i < w) :
    pending a b (i + 1) = (a.getLsbD i || (!b.getLsbD i && pending a b i)) := by
  simp only [pending, BitVec.carry_succ, BitVec.getLsbD_or, BitVec.getLsbD_not,
    decide_eq_true hi, Bool.true_and]
  cases a.getLsbD i <;> cases b.getLsbD i <;> cases BitVec.carry i a (a ||| ~~~b) false <;> rfl

/-- The number emitted plus one outstanding carry never exceeds the number of
input requests seen. The prefix counts use the same set-bit specification as
the checked upper-median table. -/
theorem prefix_payment {w : Nat} (a b : BitVec w) (i : Nat) (hi : i ≤ w) :
    (positions i (down a b).toNat).length + (pending a b i).toNat ≤
      (positions i a.toNat).length := by
  induction i with
  | zero => simp [positions, pending]
  | succ i ih =>
    have prev := ih (by omega)
    have hi' : i < w := by omega
    rw [positions_high, positions_high, List.length_append, List.length_append,
      pending_succ a b hi']
    change (positions i (down a b).toNat).length +
      (if (down a b).getLsbD i then [i] else []).length +
      (a.getLsbD i || (!b.getLsbD i && pending a b i)).toNat ≤
      (positions i a.toNat).length + (if a.getLsbD i then [i] else []).length
    rw [down_bit a b hi']
    cases h₁ : a.getLsbD i <;> cases h₂ : b.getLsbD i <;> cases h₃ : pending a b i <;>
      simp [h₃] at prev ⊢ <;> omega

/-- No assumption about the cardinality of the output of `down` is necessary. -/
theorem down_length_le {w : Nat} (a b : BitVec w) :
    (positions w (down a b).toNat).length ≤ (positions w a.toNat).length :=
  le_trans (Nat.le_add_right ..) (prefix_payment a b w le_rfl)

def asMask {w : Nat} (x : BitVec w) : Mask w := ⟨x.toNat, x.isLt⟩

/-- For a full-branching tree, it suffices to bound propagated request bits per
level. This theorem covers any incoming path state and any comparison outcomes. -/
theorem tree_down_search_steps_le_linear {Vertex : Type} [DecidableEq Vertex]
    {height width : Nat} (tree : KKTFullBranching.EqualDepthTree height)
    (requests : Nat) (vertices : Nat → Finset Vertex)
    (propagated state : Nat → Vertex → BitVec width)
    (choose : Nat → Vertex → Nat → Bool)
    (levelCard : ∀ i < height + 1,
      (vertices i).card = KKTFullBranching.levelNodes tree i)
    (propagatedMass : ∀ i < height + 1,
      (∑ v ∈ vertices i, (positions width (propagated i v).toNat).length) ≤ requests) :
    (∑ i ∈ Finset.range (height + 1), ∑ v ∈ vertices i,
      iterations (choose i v) (asMask (down (propagated i v) (state i v)))) ≤
      2 * KKTFullBranching.leaves tree + 2 * requests := by
  apply tree_iterations_le_linear tree requests vertices _ choose levelCard
  intro i hi
  exact le_trans (Finset.sum_le_sum (fun v _ => down_length_le (propagated i v) (state i v)))
    (propagatedMass i hi)

end KKTDownRefinement

#print axioms KKTDownRefinement.down_bit
#print axioms KKTDownRefinement.pending_succ
#print axioms KKTDownRefinement.prefix_payment
#print axioms KKTDownRefinement.down_length_le
#print axioms KKTDownRefinement.tree_down_search_steps_le_linear
