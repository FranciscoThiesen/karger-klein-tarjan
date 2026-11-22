import VerifierRecurrence

/-! Registration accounting for the measured compressed *depth-query* build.
Vertices are identified within component buckets. Equal request events from
parallel or duplicate input edges are kept with their full multiplicity.
The source loop groups by component, while this interpretation emits in
input order. Each component's own event sequence has the same order. -/
namespace KKTRegistration

open KKTPropagationCost KKTVerifierRecurrence

abbrev Edge := Nat × Nat
abbrev RowId := Nat × Nat  -- component, local endpoint
abbrev Event := RowId × Nat  -- row, requested ancestor depth

/-- Early exits; direct verification of a spanning tree; or the disconnected
forest path that remaps endpoints in same-component edges. A bucket is active
when its component has a sample-tree edge. Empty buckets never emit. -/
inductive Routing where
  | inactive
  | direct
  | partition (component localId : Nat → Nat) (hasTree : Nat → Bool)

def route (mode : Routing) (e : Edge) : Option (Nat × Edge) :=
  match mode with
  | .inactive => none
  | .direct => some (0, e)
  | .partition component localId hasTree =>
    let c := component e.1
    if c = component e.2 ∧ hasTree c then some (c, localId e.1, localId e.2)
    else none

/-- This count works for *any* LCA-depth answers. Their validity and the cost
of calculating them are separate obligations. The source calls LCA even on a
self-loop; this interpreter projects only the resulting registration events. -/
def emit (lcaDepth : Nat → Edge → Nat) : Option (Nat × Edge) → List Event
  | none => []
  | some (c, e) =>
    if e.1 = e.2 then [] else
      [((c, e.1), lcaDepth c e), ((c, e.2), lcaDepth c e)]

def events (mode : Routing) (lcaDepth : Nat → Edge → Nat) (edges : List Edge) :=
  edges.flatMap (fun e => emit lcaDepth (route mode e))

def eligible : Option (Nat × Edge) → Bool
  | none => false
  | some (_, e) => e.1 != e.2

private theorem emit_length (lcaDepth : Nat → Edge → Nat) (target : Option (Nat × Edge)) :
    (emit lcaDepth target).length = if eligible target then 2 else 0 := by
  cases target with
  | none => rfl
  | some t =>
    rcases t with ⟨c, u, v⟩
    by_cases h : u = v <;> simp [emit, eligible, h]

theorem events_length (mode : Routing) (depth : Nat → Edge → Nat) (edges : List Edge) :
    (events mode depth edges).length =
      2 * edges.countP (fun e => eligible (route mode e)) := by
  induction edges with
  | nil => rfl
  | cons e es ih =>
    simp only [events, List.flatMap_cons, List.length_append] at ih ⊢
    rw [emit_length, ih]
    cases h : eligible (route mode e) <;> simp [h]
    omega

theorem events_le_two_per_edge (mode : Routing) (depth : Nat → Edge → Nat) (edges : List Edge) :
    (events mode depth edges).length ≤ 2 * edges.length := by
  rw [events_length]
  exact Nat.mul_le_mul_left _ (List.countP_le_length ..)

/-- Rows in tree traversal order, retaining original depth multiplicities. -/
def treeRows {w : Nat} : {h : Nat} → InputTree w h → List (List Nat)
  | _, .leaf u => [u.requests.map Fin.val]
  | _, .branch u _ children =>
    u.requests.map Fin.val :: (List.ofFn (fun i => treeRows (children i))).flatten

theorem tree_row_sizes {w h : Nat} (t : InputTree w h) :
    ((treeRows t).map List.length).sum = requestCount t := by
  induction t with
  | leaf => simp [treeRows, requestCount]
  | branch u two children ih =>
    simp [treeRows, requestCount, List.map_ofFn, List.sum_ofFn,
      Function.comp_def, ih]

noncomputable def forestRows (f : VerifierForest) : List (List Nat) :=
  (f.components.toList.map (fun i => treeRows (f.trees i))).flatten

theorem forest_row_sizes (f : VerifierForest) :
    ((forestRows f).map List.length).sum = f.requests := by
  simp [forestRows, Function.comp_def, tree_row_sizes, VerifierForest.requests]

/-- Each leaf or internal row gets the depths of events with its own address. -/
def depthsAt (es : List Event) (key : RowId) : List Nat :=
  (es.filter (fun e => decide (e.1 = key))).map Prod.snd

private theorem row_sizes_eq (keys : Finset RowId) (es : List Event)
    (cover : ∀ e ∈ es, e.1 ∈ keys) :
    ∑ k ∈ keys, (depthsAt es k).length = es.length := by
  induction es with
  | nil => simp [depthsAt]
  | cons e es ih =>
    have one (k : RowId) : (depthsAt (e :: es) k).length =
        (if e.1 = k then 1 else 0) + (depthsAt es k).length := by
      by_cases h : e.1 = k <;> simp [depthsAt, h, Nat.add_comm]
    simp_rw [one]
    rw [Finset.sum_add_distrib, Finset.sum_ite_eq, if_pos (cover e (by simp)),
      ih (fun x hx => cover x (List.mem_cons_of_mem _ hx))]
    simp [Nat.add_comm]

/-- A row-level correspondence the caller must establish from its tree arrays:
each listed row represents a distinct (component, vertex) address and has
the emitted depths at that address. This also allows unused empty rows. -/
structure Represents (f : VerifierForest) (es : List Event) where
  keys : List RowId
  distinct : keys.Nodup
  cover : ∀ e ∈ es, e.1 ∈ keys
  rows : forestRows f = keys.map (depthsAt es)

theorem forest_registrations_eq (f : VerifierForest) (es : List Event)
    (h : Represents f es) : f.requests = es.length := by
  rw [← forest_row_sizes, h.rows, List.map_map]
  change (h.keys.map (fun k => (depthsAt es k).length)).sum = _
  rw [← List.sum_toFinset _ h.distinct]
  exact row_sizes_eq _ _ (fun e he => List.mem_toFinset.mpr (h.cover e he))

theorem forest_registrations_le (f : VerifierForest) (mode : Routing)
    (depth : Nat → Edge → Nat) (edges : List Edge)
    (h : Represents f (events mode depth edges)) : f.requests ≤ 2 * edges.length := by
  rw [forest_registrations_eq _ _ h]
  exact events_le_two_per_edge ..

/-- Source-register accounting can discharge the registration hypothesis in
the previous recurrence once the *per-row*, multiplicity-preserving relation
and the bound on the contracted verifier input have been established. -/
theorem expected_work_with_registered_rows {State : Type} (M : KKTExpectedWork.Model State)
    (rounds : KKTSampledRecurrence.RoundSpec M) (F : State → VerifierForest)
    (mode : State → Routing) (depth : State → Nat → Edge → Nat) (edges : State → List Edge)
    (rows : ∀ g, Represents (F g) (events (mode g) (depth g) (edges g)))
    (edgeVolume : ∀ g, ((edges g).length : ℝ) ≤ M.edges g)
    (rest : State → ℝ) (a r : ℝ) (ha : 0 ≤ a) (hr : 0 ≤ r)
    (leaves : ∀ g, (F g).tables.leafCount ≤ M.vertices g)
    (accounting : ∀ g, M.localWork g ≤
        rest g + a * (F g).loops + ((F g).tables.medianLedger : ℝ))
    (remainder : ∀ g, rest g ≤ r * (M.edges g + M.vertices g)) :
    ∀ g, KKTExpectedWork.expectedWork M g ≤
      (8 / 7 : ℝ) * (r + 4*a + 31) * M.edges g +
      (46 / 7 : ℝ) * (r + 4*a + 31) * M.vertices g := by
  apply expected_work_with_verifier_ledgers M rounds F rest a r ha hr leaves _ accounting remainder
  intro g
  have h : ((F g).requests : ℝ) ≤ 2 * (edges g).length := by
    exact_mod_cast forest_registrations_le _ _ _ _ (rows g)
  linarith [edgeVolume g]

/-- Duplicate edges, a self-loop, a crossing edge, and an inactive component. -/
example : events (.partition (· / 4) (· % 4) (· == 0)) (fun _ _ => 1)
    [(0,1),(0,1),(2,2),(0,4),(4,5)] =
    [((0,0),1), ((0,1),1), ((0,0),1), ((0,1),1)] := by decide

end KKTRegistration

#print axioms KKTRegistration.events_length
#print axioms KKTRegistration.events_le_two_per_edge
#print axioms KKTRegistration.tree_row_sizes
#print axioms KKTRegistration.forest_row_sizes
#print axioms KKTRegistration.forest_registrations_eq
#print axioms KKTRegistration.forest_registrations_le
#print axioms KKTRegistration.expected_work_with_registered_rows
