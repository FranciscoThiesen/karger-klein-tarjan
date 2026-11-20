import Mathlib

/-! A finite product of Bernoulli coins, exposed one edge at a time.  The input
list is the conceptual strictly increasing weight order used in the proof of
KKT's sampling lemma.  A label function represents the partition maintained by
Kruskal's sampled scan. This specification places no efficiency requirement on
computing the image of the label function. -/
namespace KKTSampling

/-- Average a statistic over all length-`n` tapes of independent Bernoulli(p) coins. -/
noncomputable def mean (p : ℝ) : ℕ → (List Bool → ℝ) → ℝ
  | 0, f => f []
  | n+1, f => p * mean p n (fun bs => f (true :: bs)) +
    (1-p) * mean p n (fun bs => f (false :: bs))

private theorem mean_one_add (p : ℝ) (n : ℕ) (f : List Bool → ℝ) :
    mean p n (fun bs => 1 + f bs) = 1 + mean p n f := by
  induction n generalizing f with
  | zero => rfl
  | succ n ih =>
    simp only [mean]
    rw [ih (fun bs => f (true :: bs)), ih (fun bs => f (false :: bs))]
    ring

private theorem mean_nonneg {p : ℝ} (hp : 0 ≤ p) (hp' : p ≤ 1)
    (n : ℕ) (f : List Bool → ℝ) (hf : ∀ bs, 0 ≤ f bs) : 0 ≤ mean p n f := by
  induction n generalizing f with
  | zero => exact hf []
  | succ n ih =>
    exact add_nonneg (mul_nonneg hp (ih _ fun bs => hf (true :: bs)))
      (mul_nonneg (sub_nonneg.mpr hp') (ih _ fun bs => hf (false :: bs)))

/-- Number of heads, including heads on edges whose endpoints already agree. -/
def sampled : List Bool → ℕ
  | [] => 0
  | b :: bs => if b then 1 + sampled bs else sampled bs

theorem expected_sample_size (p : ℝ) (n : ℕ) :
    mean p n (fun bs => (sampled bs : ℝ)) = p * n := by
  induction n with
  | zero => simp [mean,sampled]
  | succ n ih =>
    simp only [mean, sampled, if_true, Bool.false_eq_true, if_false,
      Nat.cast_add, Nat.cast_succ, Nat.cast_zero, zero_add]
    rw [mean_one_add, ih]
    ring

variable {V : Type} [Fintype V] [DecidableEq V]
abbrev Edge (V : Type) := V × V

def labels (c : V → V) : Finset V := Finset.univ.image c

/-- Merge the class containing the right endpoint into the left class. -/
def merge (c : V → V) (e : Edge V) (x : V) : V :=
  if c x = c e.2 then c e.1 else c x

theorem labels_merge (c : V → V) (e : Edge V) (h : c e.1 ≠ c e.2) :
    labels (merge c e) = (labels c).erase (c e.2) := by
  ext v
  simp only [labels, Finset.mem_erase, Finset.mem_image, Finset.mem_univ, true_and]
  constructor
  · rintro ⟨x,rfl⟩
    by_cases hx : c x = c e.2
    · exact ⟨by simpa [merge,hx] using h, e.1, by simp [merge,hx]⟩
    · exact ⟨by simp [merge,hx], x, by simp [merge,hx]⟩
  · rintro ⟨hv,x,rfl⟩
    exact ⟨x, by simp [merge,hv]⟩

theorem merge_spends_one_label (c : V → V) (e : Edge V) (h : c e.1 ≠ c e.2) :
    (labels (merge c e)).card + 1 = (labels c).card := by
  rw [labels_merge c e h]
  exact Finset.card_erase_add_one (Finset.mem_image_of_mem c (Finset.mem_univ e.2))

/-- Count edges tested while their endpoints are still in different components,
including a tested edge even if the coin rejects it. Also return final labels. -/
def scan : List (Edge V) → (V → V) → List Bool → ℕ × (V → V)
  | e :: es, c, b :: bs =>
    if c e.1 = c e.2 then scan es c bs
    else
      let tail := scan es (if b then merge c e else c) bs
      (1 + tail.1, tail.2)
  | _, c, _ => (0,c)

noncomputable def expectedEligible (p : ℝ) (es : List (Edge V)) (c : V → V) :=
  mean p es.length (fun bs => ((scan es c bs).1 : ℝ))

noncomputable def expectedLabels (p : ℝ) (es : List (Edge V)) (c : V → V) :=
  mean p es.length (fun bs => ((labels (scan es c bs).2).card : ℝ))

/-- Exact conservation law. Each eligible edge spends one component with
conditional probability p. Eligibility can depend on every earlier coin. -/
theorem sampling_balance (p : ℝ) (es : List (Edge V)) (c : V → V) :
    p * expectedEligible p es c + expectedLabels p es c = (labels c).card := by
  induction es generalizing c with
  | nil => simp [expectedEligible, expectedLabels, mean, scan]
  | cons e es ih =>
    by_cases h : c e.1 = c e.2
    · simpa [expectedEligible, expectedLabels, mean, scan, h, ← add_mul] using ih c
    · have spend : ((labels (merge c e)).card : ℝ) + 1 = (labels c).card := by
        exact_mod_cast merge_spends_one_label c e h
      have hit := ih (merge c e)
      have miss := ih c
      simp only [expectedEligible, expectedLabels] at *
      simp only [List.length_cons, mean, scan, h, if_false, if_true,
        Bool.false_eq_true, Nat.cast_add, Nat.cast_one, mean_one_add]
      linear_combination p * hit + (1 - p) * miss + p * spend

/-- For a fresh p-coin on each edge and singleton initial labels, the expected
number of prefix-crossing edges is at most |V|/p. Holds for every fixed edge
order, including repeated parallel endpoint pairs and disconnected graphs. -/
theorem expected_prefix_crossings_le (p : ℝ) (hp : 0 < p) (hp' : p ≤ 1)
    (es : List (Edge V)) : expectedEligible p es id ≤ Fintype.card V / p := by
  have bal := sampling_balance p es (id : V → V)
  have hn : 0 ≤ expectedLabels p es (id : V → V) :=
    mean_nonneg hp.le hp' _ _ (fun _ => Nat.cast_nonneg _)
  have hc : labels (id : V → V) = Finset.univ := by simp [labels]
  rw [hc, Finset.card_univ] at bal
  apply (le_div_iff₀ hp).mpr
  linarith

/-- Undirected connectivity, including the length-zero path, in an explicit
list of endpoint pairs. `EqvGen` closes the edge relation under reversal and
concatenation of paths. -/
def Connected (edges : List (Edge V)) (x y : V) : Prop :=
  Relation.EqvGen (fun a b => (a,b) ∈ edges) x y

def Represents (edges : List (Edge V)) (c : V → V) : Prop :=
  ∀ x y, Connected edges x y ↔ c x = c y

omit [Fintype V] [DecidableEq V] in
private theorem paths_respect_labels (edges : List (Edge V)) (c : V → V)
    (steps : ∀ a b, (a,b) ∈ edges → c a = c b) :
    ∀ x y, Connected edges x y → c x = c y := by
  intro x y path
  induction path with
  | rel a b he => exact steps a b he
  | refl => rfl
  | symm _ _ _ ih => exact ih.symm
  | trans _ _ _ _ _ hxy hyz => exact hxy.trans hyz

omit [Fintype V] [DecidableEq V] in
private theorem empty_represents : Represents ([] : List (Edge V)) id := by
  intro x y
  constructor
  · exact paths_respect_labels [] id (by simp) x y
  · intro h; change x = y at h; subst y; exact Relation.EqvGen.refl x

omit [Fintype V] in
/-- The concrete relabeling operation computes exactly the connectivity
relation after inserting the chosen edge, even with isolates and parallels. -/
theorem insert_represents (edges : List (Edge V)) (c : V → V) (r : Represents edges c)
    (e : Edge V) : Represents (e :: edges) (merge c e) := by
  have old (a b : V) (h : c a = c b) : Connected (e :: edges) a b :=
    Relation.EqvGen.mono (fun _ _ hmem => List.mem_cons_of_mem _ hmem) ((r a b).mpr h)
  have link : Connected (e :: edges) e.1 e.2 :=
    Relation.EqvGen.rel _ _ (by simp)
  intro x y
  constructor
  · apply paths_respect_labels
    intro a b hmem
    rcases List.mem_cons.mp hmem with hab | hab
    · cases e with
      | mk u v => cases hab; simp [merge]
    · have eq := (r a b).mp (Relation.EqvGen.rel _ _ hab)
      simp [merge,eq]
  · intro eq
    by_cases hx : c x = c e.2 <;> by_cases hy : c y = c e.2
    · exact old _ _ (hx.trans hy.symm)
    · simp [merge,hx,hy] at eq
      exact Relation.EqvGen.trans _ _ _ (old _ _ hx)
        (Relation.EqvGen.trans _ _ _ (Relation.EqvGen.symm _ _ link) (old _ _ eq))
    · simp [merge,hx,hy] at eq
      exact Relation.EqvGen.trans _ _ _ (old _ _ eq)
        (Relation.EqvGen.trans _ _ _ link (old _ _ hy.symm))
    · simp [merge,hx,hy] at eq
      exact old _ _ eq

/-- Kruskal's acceptance flags for the sampled graph, in the input's order. -/
def forestFlags : List (Edge V) → (V → V) → List Bool → List Bool
  | e :: es, c, b :: bs =>
    if c e.1 = c e.2 then false :: forestFlags es c bs
    else b :: forestFlags es (if b then merge c e else c) bs
  | _, _, _ => []

/-- Given fixed forest membership flags in increasing weight order, count
edges without a connecting path made of strictly earlier forest edges. This
is the F-light predicate for distinct weights. Connectivity is tested *before*
adding the current edge, so a selected edge counts as light. -/
noncomputable def lightCount (es : List (Edge V)) (flags : List Bool) (prior : List (Edge V)) : ℕ :=
  match es, flags with
  | e :: tail, b :: bs => by
    classical
    exact (if Connected prior e.1 e.2 then 0 else 1) +
      lightCount tail bs (if b then e :: prior else prior)
  | _, _ => 0

omit [Fintype V] in
theorem scan_counts_light (es prior : List (Edge V)) (c : V → V) (bs : List Bool)
    (r : Represents prior c) :
    (scan es c bs).1 = lightCount es (forestFlags es c bs) prior := by
  classical
  induction es generalizing prior c bs with
  | nil => simp [scan,lightCount]
  | cons e es ih =>
    cases bs with
    | nil => simp [scan,lightCount,forestFlags]
    | cons b bs =>
      by_cases h : c e.1 = c e.2
      · have path := (r _ _).mpr h
        simpa [scan,lightCount,forestFlags,h,path] using ih prior c bs r
      · have noPath : ¬ Connected prior e.1 e.2 := fun path => h ((r _ _).mp path)
        cases b with
        | false => simp [scan,lightCount,forestFlags,h,noPath,ih prior c bs r]
        | true => simp [scan,lightCount,forestFlags,h,noPath,
            ih (e :: prior) (merge c e) bs (insert_represents prior c r e)]

/-- The KKT expectation bound for the forest selected by *this formal sampled
Kruskal scan*, with lightness defined by a path of strictly lighter forest
edges. The hypothesis on strict weights is enforced by representing weight
ranks as the positions of the input list. -/
theorem expected_light_edges_le (p : ℝ) (hp : 0 < p) (hp' : p ≤ 1)
    (es : List (Edge V)) :
    mean p es.length (fun bs => (lightCount es (forestFlags es id bs) [] : ℝ)) ≤
      Fintype.card V / p := by
  simpa only [expectedEligible, fun bs => scan_counts_light es [] id bs empty_represents] using
    expected_prefix_crossings_le p hp hp' es

/-- Add the flagged edges among the first `k` ranks to a prefix graph. The
list stores newer edges first because undirected connectivity ignores order. -/
def prefixEdges : ℕ → List (Edge V) → List Bool → List (Edge V) → List (Edge V)
  | k+1, e :: es, b :: bs, prior => prefixEdges k es bs (if b then e :: prior else prior)
  | _, _, _, prior => prior

omit [Fintype V] in
private theorem prefix_represented (k : ℕ) (es : List (Edge V)) (bs : List Bool)
    (c : V → V) (forest sample : List (Edge V)) (rf : Represents forest c)
    (rs : Represents sample c) : ∃ d : V → V,
      Represents (prefixEdges k es (forestFlags es c bs) forest) d ∧
      Represents (prefixEdges k es bs sample) d := by
  induction k generalizing es bs c forest sample with
  | zero => exact ⟨c, rf, rs⟩
  | succ k ih =>
    cases es with
    | nil => exact ⟨c, rf, rs⟩
    | cons e es =>
      cases bs with
      | nil => exact ⟨c, rf, rs⟩
      | cons b bs =>
        by_cases h : c e.1 = c e.2
        · cases b with
          | false => simpa [forestFlags,h,prefixEdges] using ih es bs c forest sample rf rs
          | true =>
            have unchanged : merge c e = c := by
              funext x; simp only [merge,h]; split <;> simp_all
            have rs' := insert_represents sample c rs e
            rw [unchanged] at rs'
            simpa [forestFlags,h,prefixEdges] using ih es bs c forest (e :: sample) rf rs'
        · cases b with
          | false => simpa [forestFlags,h,prefixEdges] using ih es bs c forest sample rf rs
          | true =>
            simpa [forestFlags,h,prefixEdges] using
              ih es bs (merge c e) (e :: forest) (e :: sample)
                (insert_represents forest c rf e) (insert_represents sample c rs e)

omit [Fintype V] in
/-- At every threshold the accepted forest connects exactly the same pairs
as all sampled edges of those ranks. This is the prefix spanning property. -/
theorem forest_spans_each_prefix (k : ℕ) (es : List (Edge V)) (bs : List Bool) (x y : V) :
    Connected (prefixEdges k es (forestFlags es id bs) []) x y ↔
    Connected (prefixEdges k es bs []) x y := by
  obtain ⟨_, r₁, r₂⟩ := prefix_represented k es bs id [] [] empty_represents empty_represents
  exact (r₁ x y).trans (r₂ x y).symm

/-- The inductive cycle test for an undirected edge list: every selected
edge must join disconnected endpoints immediately before insertion. -/
def CycleFreeAdditions : List (Edge V) → List Bool → List (Edge V) → Prop
  | e :: es, true :: bs, prior => ¬ Connected prior e.1 e.2 ∧ CycleFreeAdditions es bs (e :: prior)
  | _ :: es, false :: bs, prior => CycleFreeAdditions es bs prior
  | _, _, _ => True

omit [Fintype V] in
theorem forest_cycle_free (es : List (Edge V)) (bs : List Bool) (prior : List (Edge V))
    (c : V → V) (r : Represents prior c) : CycleFreeAdditions es (forestFlags es c bs) prior := by
  induction es generalizing bs c prior with
  | nil => trivial
  | cons e es ih =>
    cases bs with
    | nil => trivial
    | cons b bs =>
      by_cases h : c e.1 = c e.2
      · simpa [forestFlags,h,CycleFreeAdditions] using ih bs prior c r
      · cases b with
        | false => simpa [forestFlags,h,CycleFreeAdditions] using ih bs prior c r
        | true =>
          have noPath : ¬ Connected prior e.1 e.2 := fun hp => h ((r _ _).mp hp)
          simpa [forestFlags,h,CycleFreeAdditions,noPath] using
            ih bs (e :: prior) (merge c e) (insert_represents prior c r e)

/-- In increasing weight order, the triangle's heaviest edge is ruled out
exactly when both earlier edges were sampled. This exercises accepted forest
paths, ignored cycle edges, and the eighth-sampling policy together. -/
theorem triangle_eighth :
    let es : List (Edge (Fin 3)) := [(0,1), (1,2), (0,2)]
    mean (1/8) es.length (fun bs => (lightCount es (forestFlags es id bs) [] : ℝ)) =
      191/64 := by
  dsimp only
  simp_rw [← scan_counts_light _ _ _ _ empty_represents]
  have h₂₁ : (2 : Fin 3) ≠ 1 := by decide
  have h₁₂ : (1 : Fin 3) ≠ 2 := by decide
  have h₀₂ : (0 : Fin 3) ≠ 2 := by decide
  norm_num [mean, scan, merge, h₂₁, h₁₂, h₀₂]

end KKTSampling

#print axioms KKTSampling.expected_sample_size
#print axioms KKTSampling.labels_merge
#print axioms KKTSampling.merge_spends_one_label
#print axioms KKTSampling.sampling_balance
#print axioms KKTSampling.expected_prefix_crossings_le

#print axioms KKTSampling.insert_represents
#print axioms KKTSampling.scan_counts_light
#print axioms KKTSampling.expected_light_edges_le

#print axioms KKTSampling.forest_spans_each_prefix
#print axioms KKTSampling.forest_cycle_free

#print axioms KKTSampling.triangle_eighth
