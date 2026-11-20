import Sampling

/-! At each weight threshold, sampled Kruskal accepts at least as many
edges as any competing acyclic subset of the same sample. -/
namespace KKTSampling

variable {V : Type} [Fintype V] [DecidableEq V]

omit [Fintype V] [DecidableEq V] in
private theorem empty_partition : Represents ([] : List (Edge V)) id := by
  intro a b
  constructor
  · intro path
    induction path with
    | rel _ _ h => simp at h
    | refl => rfl
    | symm _ _ _ ih => exact ih.symm
    | trans _ _ _ _ _ h1 h2 => exact h1.trans h2
  · intro h; change a = b at h; subst b; exact Relation.EqvGen.refl a

/-- A subset of a tape may keep any of its heads. -/
def Submask (small large : List Bool) : Prop :=
  List.Forall₂ (fun a b => a = true → b = true) small large

omit [Fintype V] [DecidableEq V] in
private theorem prefix_subset (k : ℕ) (es : List (Edge V)) (small large : List Bool)
    (h : Submask small large) (xs ys : List (Edge V)) (hxy : xs ⊆ ys) :
    prefixEdges k es small xs ⊆ prefixEdges k es large ys := by
  induction k generalizing es small large xs ys with
  | zero => exact hxy
  | succ k ih =>
    cases es with
    | nil => exact hxy
    | cons e es =>
      cases h with
      | nil => exact hxy
      | @cons a b _ _ hb hrest =>
        cases a <;> cases b
        · exact ih es _ _ hrest _ _ hxy
        · exact ih es _ _ hrest _ _ (fun _ hmem => List.mem_cons_of_mem e (hxy hmem))
        · exact False.elim (Bool.noConfusion (hb rfl))
        · exact ih es _ _ hrest _ _ (List.cons_subset_cons _ hxy)

private theorem prefix_account (k : ℕ) (es : List (Edge V)) (bs : List Bool)
    (len : bs.length = es.length) (prior : List (Edge V)) (c : V → V)
    (repr : Represents prior c) (acyclic : CycleFreeAdditions es bs prior) :
    ∃ d : V → V, Represents (prefixEdges k es bs prior) d ∧
      (bs.take k).count true + (labels d).card = (labels c).card := by
  induction k generalizing es bs prior c with
  | zero => exact ⟨c,repr,by simp⟩
  | succ k ih =>
    cases es with
    | nil => cases bs with
      | nil => exact ⟨c,repr,by simp⟩
      | cons _ _ => simp at len
    | cons e es =>
      cases bs with
      | nil => simp at len
      | cons b bs =>
        simp only [List.length_cons,Nat.succ.injEq] at len
        cases b with
        | false =>
          obtain ⟨d,hd,hc⟩ := ih es bs len prior c repr acyclic
          exact ⟨d,hd,by simpa using hc⟩
        | true =>
          obtain ⟨noPath,next⟩ := acyclic
          have distinct : c e.1 ≠ c e.2 := fun h => noPath ((repr _ _).mpr h)
          obtain ⟨d,hd,hc⟩ := ih es bs len (e :: prior) (merge c e) (insert_represents prior c repr e) next
          refine ⟨d,hd,?_⟩
          simp only [List.take_succ_cons,List.count_cons_self]
          have spend := merge_spends_one_label c e distinct
          omega

omit [Fintype V] in
private theorem forest_length (es : List (Edge V)) (c : V → V) (bs : List Bool)
    (len : bs.length = es.length) : (forestFlags es c bs).length = es.length := by
  induction es generalizing bs c with
  | nil => simp [forestFlags]
  | cons e es ih =>
    cases bs with
    | nil => simp at len
    | cons b bs =>
      simp only [List.length_cons,Nat.succ.injEq] at len
      by_cases h : c e.1 = c e.2
      · simp [forestFlags,h,ih _ _ len]
      · simp [forestFlags,h,ih _ _ len]

private theorem coarser_card (c d : V → V) (h : ∀ x y, d x = d y → c x = c y) :
    (labels c).card ≤ (labels d).card := by
  classical
  let collapse (v : V) := if ex : ∃ x, d x = v then c ex.choose else v
  have hx (x : V) : collapse (d x) = c x := by
    have ex : ∃ y, d y = d x := ⟨x,rfl⟩
    exact (dif_pos ex).trans (h _ _ ex.choose_spec)
  have cover : labels c ⊆ (labels d).image collapse := by
    intro v hv
    obtain ⟨x,_,rfl⟩ := Finset.mem_image.mp hv
    exact Finset.mem_image.mpr ⟨d x, Finset.mem_image_of_mem d (Finset.mem_univ x), hx x⟩
  exact (Finset.card_le_card cover).trans Finset.card_image_le

/-- For every rank prefix and every cycle-free competitor drawn from the same
sample, Kruskal has selected at least as many edges of that prefix. -/
theorem sampled_forest_prefix_dominance (es : List (Edge V)) (bs cand : List Bool)
    (hl : bs.length = es.length) (sub : Submask cand bs)
    (acyclic : CycleFreeAdditions es cand []) (k : ℕ) :
    (cand.take k).count true ≤ ((forestFlags es id bs).take k).count true := by
  obtain ⟨f,rf,nf⟩ := prefix_account k es (forestFlags es id bs) (forest_length es id bs hl)
    [] id empty_partition (forest_cycle_free es bs [] id empty_partition)
  obtain ⟨a,ra,na⟩ := prefix_account k es cand (sub.length_eq.trans hl) [] id empty_partition acyclic
  have inclusion := prefix_subset k es cand bs sub [] [] (List.Subset.refl _)
  have h (x y : V) (hxy : a x = a y) : f x = f y := by
    apply (rf _ _).mp
    apply (forest_spans_each_prefix k es bs x y).mpr
    exact Relation.EqvGen.mono (fun _ _ hm => inclusion hm) ((ra _ _).mpr hxy)
  have hc := coarser_card f a h
  omega

/-- Add the numerical weights of selected ranks, including signed real weights. -/
noncomputable def weightSum (w : ℕ → ℝ) : List Bool → ℝ
  | [] => 0
  | b :: tail => (if b then w 0 else 0) + weightSum (fun i => w (i+1)) tail

/-- Summation by parts in list form: each surviving edge beyond a price
threshold pays the next price increment. -/
private noncomputable def gapSum (w : ℕ → ℝ) : List Bool → ℝ
  | [] => 0
  | _ :: tail => (w 1 - w 0) * tail.count true + gapSum (fun i => w (i+1)) tail

private theorem weightSum_gaps (w : ℕ → ℝ) (bs : List Bool) :
    weightSum w bs = w 0 * bs.count true + gapSum w bs := by
  induction bs generalizing w with
  | nil => simp [weightSum, gapSum]
  | cons b bs ih =>
    cases b <;> simp [weightSum,gapSum,ih] <;> ring

private theorem gapSum_mono (a b : List Bool) (hl : a.length = b.length)
    (tails : ∀ k, (a.drop k).count true ≤ (b.drop k).count true)
    (w : ℕ → ℝ) (hw : Monotone w) : gapSum w a ≤ gapSum w b := by
  induction a generalizing b w with
  | nil => cases b <;> simp_all [gapSum]
  | cons a as ih =>
    cases b with
    | nil => simp at hl
    | cons b bs =>
      apply add_le_add
      · apply mul_le_mul_of_nonneg_left _ (sub_nonneg.mpr (hw (by omega : 0 ≤ 1)))
        exact_mod_cast tails 1
      · apply ih bs (Nat.succ.inj hl) (fun k => tails (k+1))
        exact fun _ _ hij => hw (Nat.succ_le_succ hij)

/-- All cycle-free spanning subforests of this sample have the same total
cardinality as the greedy solution, by counting merges in the final partition. -/
private theorem full_count_eq (es : List (Edge V)) (bs cand : List Bool)
    (hl : bs.length = es.length) (cl : cand.length = es.length)
    (acyclic : CycleFreeAdditions es cand [])
    (span : ∀ x y, Connected (prefixEdges es.length es cand []) x y ↔
                 Connected (prefixEdges es.length es bs []) x y) :
    cand.count true = (forestFlags es id bs).count true := by
  let m := es.length
  have fl := forest_length es id bs hl
  obtain ⟨f,rf,nf⟩ := prefix_account m es (forestFlags es id bs) fl
    [] id empty_partition (forest_cycle_free es bs [] id empty_partition)
  obtain ⟨a,ra,na⟩ := prefix_account m es cand cl [] id empty_partition acyclic
  have h (x y : V) : f x = f y ↔ a x = a y :=
    (rf _ _).symm.trans ((forest_spans_each_prefix m es bs x y).trans ((span _ _).symm.trans (ra _ _)))
  have hfa := coarser_card f a (fun x y => (h x y).mpr)
  have haf := coarser_card a f (fun x y => (h x y).mp)
  rw [List.take_of_length_le (show (forestFlags es id bs).length ≤ m from fl.le)] at nf
  rw [List.take_of_length_le (show cand.length ≤ m from cl.le)] at na
  omega

private theorem optimal_tail_counts (es : List (Edge V)) (bs cand : List Bool)
    (hl : bs.length = es.length) (sub : Submask cand bs)
    (acyclic : CycleFreeAdditions es cand [])
    (total : cand.count true = (forestFlags es id bs).count true) (k : ℕ) :
    ((forestFlags es id bs).drop k).count true ≤ (cand.drop k).count true := by
  have join (s : List Bool) : (s.take k).count true + (s.drop k).count true = s.count true := by
    rw [← List.count_append, List.take_append_drop]
  have dom := sampled_forest_prefix_dominance es bs cand hl sub acyclic k
  have f := join (forestFlags es id bs)
  have a := join cand
  omega

/-- The formal sampled forest minimizes the sum of original numerical weights
over all acyclic spanning subsets of the sample. A nondecreasing weight
assignment to list positions permits arbitrary magnitudes and equal weights. -/
theorem sampled_forest_minimum_weight (es : List (Edge V)) (bs cand : List Bool)
    (hl : bs.length = es.length) (sub : Submask cand bs)
    (acyclic : CycleFreeAdditions es cand [])
    (span : ∀ x y, Connected (prefixEdges es.length es cand []) x y ↔
                 Connected (prefixEdges es.length es bs []) x y)
    (w : ℕ → ℝ) (hw : Monotone w) :
    weightSum w (forestFlags es id bs) ≤ weightSum w cand := by
  have cl := sub.length_eq.trans hl
  have total := full_count_eq es bs cand hl cl acyclic span
  have fl := forest_length es id bs hl
  have tails := optimal_tail_counts es bs cand hl sub acyclic total
  rw [weightSum_gaps,weightSum_gaps,total]
  exact add_le_add_left (gapSum_mono _ _ (fl.trans cl.symm) tails w hw) _

omit [Fintype V] in
/-- For a complete tape, no unsampled edge can enter the canonical forest. -/
theorem forest_is_submask (es : List (Edge V)) (c : V → V) (bs : List Bool)
    (hl : bs.length = es.length) : Submask (forestFlags es c bs) bs := by
  induction es generalizing c bs with
  | nil => cases bs with
    | nil => exact .nil
    | cons _ _ => simp at hl
  | cons e es ih =>
    cases bs with
    | nil => simp at hl
    | cons b bs =>
      simp only [List.length_cons,Nat.succ.injEq] at hl
      by_cases h : c e.1 = c e.2
      · simp only [forestFlags,h,if_true]; exact .cons (by simp) (ih _ _ hl)
      · simp only [forestFlags,h,if_false]; exact .cons (fun h => h) (ih _ _ hl)

private theorem mask_unique (a b : List Bool) (hl : a.length = b.length)
    (total : a.count true = b.count true)
    (tails : ∀ k, (a.drop k).count true ≤ (b.drop k).count true)
    (w : ℕ → ℝ) (hw : StrictMono w) (cost : gapSum w a = gapSum w b) : a = b := by
  induction a generalizing b w with
  | nil => cases b <;> simp_all
  | cons u as ih =>
    cases b with
    | nil => simp at hl
    | cons v bs =>
      let shifted (i : ℕ) := w (i+1)
      have shiftMono : StrictMono shifted := fun _ _ hij => hw (Nat.succ_lt_succ hij)
      have tails' (k : ℕ) : (as.drop k).count true ≤ (bs.drop k).count true := tails (k+1)
      have next := gapSum_mono as bs (Nat.succ.inj hl) tails' shifted shiftMono.monotone
      have cap : (as.count true : ℝ) ≤ (bs.count true : ℝ) := by exact_mod_cast tails 1
      have step : 0 < w 1 - w 0 := sub_pos.mpr (hw (by omega : 0 < 1))
      change (w 1 - w 0) * (as.count true : ℝ) + gapSum shifted as =
        (w 1 - w 0) * (bs.count true : ℝ) + gapSum shifted bs at cost
      have equal : as.count true = bs.count true := by
        by_contra hne
        have lt : (as.count true : ℝ) < (bs.count true : ℝ) := lt_of_le_of_ne cap (by exact_mod_cast hne)
        linarith [mul_lt_mul_of_pos_left lt step]
      rw [equal,add_right_inj] at cost
      have sameTail := ih bs (Nat.succ.inj hl) equal tails' shifted shiftMono cost
      subst bs
      cases u <;> cases v <;> simp_all

/-- Under strictly increasing weights, every acyclic spanning sampled candidate
with the same minimum cost has the identical selection mask at every rank. -/
theorem sampled_forest_unique (es : List (Edge V)) (bs cand : List Bool)
    (hl : bs.length = es.length) (sub : Submask cand bs)
    (acyclic : CycleFreeAdditions es cand [])
    (span : ∀ x y, Connected (prefixEdges es.length es cand []) x y ↔
                 Connected (prefixEdges es.length es bs []) x y)
    (w : ℕ → ℝ) (hw : StrictMono w)
    (cost : weightSum w (forestFlags es id bs) = weightSum w cand) :
    forestFlags es id bs = cand := by
  have cl := sub.length_eq.trans hl
  have total := full_count_eq es bs cand hl cl acyclic span
  have fl := forest_length es id bs hl
  have tails := optimal_tail_counts es bs cand hl sub acyclic total
  rw [weightSum_gaps,weightSum_gaps,total,add_right_inj] at cost
  exact mask_unique _ _ (fl.trans cl.symm) total.symm tails w hw cost

/-- Extensional MSF specification on the sampled graph. The competitor in the
optimality clause may be any feasible spanning forest of this particular sample. -/
structure IsSampleMSF (es : List (Edge V)) (bs : List Bool)
    (w : ℕ → ℝ) (flags : List Bool) : Prop where
  sampledOnly : Submask flags bs
  acyclic : CycleFreeAdditions es flags []
  spans : ∀ x y, Connected (prefixEdges es.length es flags []) x y ↔
                 Connected (prefixEdges es.length es bs []) x y
  minimum : ∀ other, Submask other bs → CycleFreeAdditions es other [] →
    (∀ x y, Connected (prefixEdges es.length es other []) x y ↔
            Connected (prefixEdges es.length es bs []) x y) → weightSum w flags ≤ weightSum w other

theorem canonical_is_msf (es : List (Edge V)) (bs : List Bool) (hl : bs.length = es.length)
    (w : ℕ → ℝ) (hw : Monotone w) : IsSampleMSF es bs w (forestFlags es id bs) where
  sampledOnly := forest_is_submask es id bs hl
  acyclic := forest_cycle_free es bs [] id empty_partition
  spans := forest_spans_each_prefix es.length es bs
  minimum other ho ha hs := sampled_forest_minimum_weight es bs other hl ho ha hs w hw

private theorem mean_congr_length (p : ℝ) (n : ℕ) (f g : List Bool → ℝ)
    (eq : ∀ bs, bs.length = n → f bs = g bs) : mean p n f = mean p n g := by
  induction n generalizing f g with
  | zero => exact eq [] rfl
  | succ n ih =>
    simp only [mean]
    rw [ih (fun bs => f (true :: bs)) (fun bs => g (true :: bs)) (fun bs hl => eq _ (by simp [hl])),
        ih (fun bs => f (false :: bs)) (fun bs => g (false :: bs)) (fun bs hl => eq _ (by simp [hl]))]

/-- KKT's first-moment sampling lemma with an arbitrary procedure that returns
an MSF by the numerical optimization specification, independently of how the
procedure constructs the forest. The edge list supplies the strict weight order. -/
theorem expected_light_edges_of_msf (p : ℝ) (hp : 0 < p) (hp' : p ≤ 1)
    (es : List (Edge V)) (w : ℕ → ℝ) (hw : StrictMono w) (solve : List Bool → List Bool)
    (correct : ∀ bs, bs.length = es.length → IsSampleMSF es bs w (solve bs)) :
    mean p es.length (fun bs => (lightCount es (solve bs) [] : ℝ)) ≤ Fintype.card V / p := by
  apply Eq.trans_le _ (expected_light_edges_le p hp hp' es)
  apply mean_congr_length
  intro bs hl
  have C := correct bs hl
  have F := canonical_is_msf es bs hl w hw.monotone
  have costs := le_antisymm (F.minimum _ C.sampledOnly C.acyclic C.spans)
    (C.minimum _ F.sampledOnly F.acyclic F.spans)
  rw [sampled_forest_unique es bs _ hl C.sampledOnly C.acyclic C.spans w hw costs]

end KKTSampling

#print axioms KKTSampling.sampled_forest_prefix_dominance

#print axioms KKTSampling.sampled_forest_minimum_weight

#print axioms KKTSampling.forest_is_submask
#print axioms KKTSampling.sampled_forest_unique

#print axioms KKTSampling.canonical_is_msf
#print axioms KKTSampling.expected_light_edges_of_msf
