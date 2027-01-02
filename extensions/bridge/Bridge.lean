import Std

/-!
A bridge link with lower and upper limits gives two directed edges. An
edge from u to v of weight c means x v ≤ x u + c. A path may have negative
weight. An absent path supplies no bound. The inputs to the proof are a
shortest-path certificate and greatest feasible vectors V (full network)
and W (reference network with extra upper limits).

The action type indexes offered probes, so two probes at the same node
may have different errors. Lists allow the empty purchase and repeats.
-/
namespace Fork.Bridge

variable {N A : Type}

structure Network (N A : Type) where
  lo : N → Rat
  hi : N → Rat
  edge : N → N → Rat → Prop
  guard : N → Rat → Prop
  target : N → Rat → Prop
  node : A → N
  err : A → Rat
  nonnegative : ∀ j, 0 ≤ err j

variable (B : Network N A)

def Edges (x : N → Rat) : Prop :=
  ∀ u v c, B.edge u v c → x v ≤ x u + c

def Feasible (x : N → Rat) : Prop :=
  Edges B x ∧ ∀ v, B.lo v ≤ x v ∧ x v ≤ B.hi v

def Reference (x : N → Rat) : Prop :=
  Feasible B x ∧ ∀ v b, B.guard v b → x v ≤ b

def Safe (x : N → Rat) : Prop :=
  ∀ v b, B.target v b → x v ≤ b

structure Greatest (P : (N → Rat) → Prop) (x : N → Rat) : Prop where
  fits : P x
  bounds : ∀ y, P y → ∀ v, y v ≤ x v

inductive Walk (s : N) : N → Rat → Prop where
  | here : Walk s s 0
  | step {u v : N} {d c : Rat} : Walk s u d → B.edge u v c → Walk s v (d + c)

/-- Each finite entry is attained, and every walk has a finite entry
    no greater than its weight. Neither condition alone suffices. -/
structure Distances where
  dist : N → N → Option Rat
  attained : ∀ s v d, dist s v = some d → Walk B s v d
  shortest : ∀ s v c, Walk B s v c → ∃ d, dist s v = some d ∧ d ≤ c

theorem along_walk {x : N → Rat} (h : Edges B x) {s v : N} {d : Rat}
    (p : Walk B s v d) : x v ≤ x s + d := by
  induction p with
  | here => grind
  | step _ link ih =>
    have move := h _ _ _ link
    grind

def clip (x t : Rat) : Option Rat → Rat
  | none => x
  | some d => min x (t + d)

theorem clip_le (x t : Rat) (d : Option Rat) : clip x t d ≤ x := by
  cases d <;> unfold clip <;> grind

theorem clip_le_iff (x t b : Rat) (o : Option Rat) :
    clip x t o ≤ b ↔ x ≤ b ∨ ∃ d, o = some d ∧ t + d ≤ b := by
  cases o <;> simp [clip] <;> grind

variable (D : Distances B)

/-- Taking the minimum with a propagated upper limit respects every
    edge. If u is reachable from s, so is every successor of u. -/
theorem min_edges {x : N → Rat} (h : Edges B x) (s : N) (t : Rat) :
    Edges B (fun v => clip (x v) t (D.dist s v)) := by
  intro u v c edge
  change clip (x v) t (D.dist s v) ≤ clip (x u) t (D.dist s u) + c
  have base := h u v c edge
  have bound := clip_le (x v) t (D.dist s v)
  cases eq : D.dist s u with
  | none =>
    simp only [clip]
    grind
  | some d =>
    obtain ⟨p, ep, le⟩ := D.shortest _ _ _ (.step (D.attained s u d eq) edge)
    rw [ep]
    simp only [clip]
    grind

variable (V W : N → Rat)

def script (j : A) : Rat := W (B.node j) + B.err j

def ceiling (j : A) : Rat := W (B.node j) + 2 * B.err j

/-- The minimum of V and all reachable upper limits from paid probes. -/
def envelope : List A → N → Rat
  | [] => V
  | j :: js => fun v =>
    clip (envelope js v) (ceiling B W j) (D.dist (B.node j) v)

def Covered (paid : List A) (v : N) (b : Rat) : Prop :=
  V v ≤ b ∨ ∃ j ∈ paid, ∃ d, D.dist (B.node j) v = some d ∧ ceiling B W j + d ≤ b

theorem envelope_le_iff (paid : List A) (v : N) (b : Rat) :
    envelope B D V W paid v ≤ b ↔ Covered B D V W paid v b := by
  unfold Covered
  induction paid with
  | nil => simp [envelope]
  | cons j js ih =>
    rw [envelope, clip_le_iff, ih]
    simp only [List.mem_cons]
    grind

variable {V W}

theorem envelope_edges (full : Greatest (Feasible B) V) (W : N → Rat) (paid : List A) :
    Edges B (envelope B D V W paid) := by
  induction paid with
  | nil => exact full.fits.1
  | cons j js ih => exact min_edges B D ih (B.node j) (ceiling B W j)

theorem below_envelope (full : Greatest (Feasible B) V) {x : N → Rat}
    (valid : Feasible B x) {paid : List A}
    (limits : ∀ j ∈ paid, x (B.node j) ≤ ceiling B W j) (v : N) :
    x v ≤ envelope B D V W paid v := by
  have active := (envelope_le_iff B D V W paid v _).mp Rat.le_refl
  rcases active with old | ⟨j, buy, d, eq, upper⟩
  · exact Rat.le_trans (full.bounds x valid v) old
  · have cap := limits j buy
    have path := along_walk B valid.1 (D.attained _ _ _ eq)
    grind

theorem sandwich (full : Greatest (Feasible B) V) (ref : Reference B W)
    (paid : List A) (v : N) :
    W v ≤ envelope B D V W paid v ∧ envelope B D V W paid v ≤ V v := by
  refine ⟨below_envelope B D full ref.1 ?_ v, (envelope_le_iff B D V W paid v _).mpr
    (.inl Rat.le_refl)⟩
  intro j _
  have e := B.nonnegative j
  unfold ceiling
  grind

theorem envelope_fits (full : Greatest (Feasible B) V) (ref : Reference B W)
    (paid : List A) : Feasible B (envelope B D V W paid) := by
  refine ⟨envelope_edges B D full W paid, ?_⟩
  intro v
  have h := sandwich B D full ref paid v
  exact ⟨Rat.le_trans (ref.1.2 v).1 h.1, Rat.le_trans h.2 (full.fits.2 v).2⟩

def Reports (paid : List A) (y : A → Rat) (x : N → Rat) : Prop :=
  ∀ j ∈ paid, y j - B.err j ≤ x (B.node j) ∧ x (B.node j) ≤ y j + B.err j

theorem script_fits (W : N → Rat) (paid : List A) : Reports B paid (script B W) W := by
  intro j _
  have h := B.nonnegative j
  unfold script
  grind

theorem script_shared (full : Greatest (Feasible B) V) (ref : Reference B W)
    (paid : List A) : Reports B paid (script B W) (envelope B D V W paid) := by
  intro j buy
  have low := (sandwich B D full ref paid (B.node j)).1
  obtain ⟨d, eq, nonpos⟩ := D.shortest (B.node j) _ _ .here
  have high := (envelope_le_iff B D V W paid (B.node j) (ceiling B W j)).mpr
    (.inr ⟨j, buy, d, eq, by grind⟩)
  unfold ceiling at high
  unfold script
  grind

/-- The same alternative dominates all alternatives that can agree with
    any reference, even if the actual reports differ from the script. -/
theorem dominates (full : Greatest (Feasible B) V) (top : Greatest (Reference B) W)
    {paid : List A} {g x : N → Rat} {y : A → Rat}
    (ref : Reference B g) (valid : Feasible B x)
    (a : Reports B paid y g) (b : Reports B paid y x) :
    ∀ v, x v ≤ envelope B D V W paid v := by
  apply below_envelope B D full valid
  intro j buy
  have base := top.bounds g ref (B.node j)
  have low := (a j buy).1
  have high := (b j buy).2
  unfold ceiling
  grind

theorem greatest_compatible (full : Greatest (Feasible B) V) (ref : Reference B W)
    (paid : List A) :
    Greatest (fun x => Feasible B x ∧ Reports B paid (script B W) x)
      (envelope B D V W paid) := by
  refine ⟨⟨envelope_fits B D full ref paid, script_shared B D full ref paid⟩, ?_⟩
  intro x ok
  apply below_envelope B D full ok.1
  intro j buy
  have high := (ok.2 j buy).2
  unfold script at high
  unfold ceiling
  grind

def Service (paid : List A) : Prop :=
  ∀ g x y, Reference B g → Feasible B x → Reports B paid y g → Reports B paid y x → Safe B x

def Covers (V W : N → Rat) (paid : List A) : Prop :=
  ∀ v b, B.target v b → Covered B D V W paid v b

/-- The fixed script witnesses strict breaches at *all* uncovered
    targets simultaneously. Equality at the limit counts as covered. -/
theorem breaches (full : Greatest (Feasible B) V) (ref : Reference B W)
    (paid : List A) :
    ∃ x, Feasible B x ∧ Reports B paid (script B W) W ∧ Reports B paid (script B W) x ∧
      ∀ v b, ¬Covered B D V W paid v b ↔ b < x v := by
  refine ⟨envelope B D V W paid, envelope_fits B D full ref paid, script_fits B W paid,
    script_shared B D full ref paid, ?_⟩
  intro v b
  rw [← envelope_le_iff, Rat.not_le]

theorem characterization (full : Greatest (Feasible B) V) (top : Greatest (Reference B) W)
    (paid : List A) : Service B paid ↔ Covers B D V W paid := by
  constructor
  · intro service v b target
    have h := greatest_compatible B D full top.fits paid
    exact (envelope_le_iff B D V W paid v b).mp
      (service W _ _ top.fits h.fits.1 (script_fits B W paid) h.fits.2 v b target)
  · intro covers g x y ref valid a b v limit target
    exact Rat.le_trans (dominates B D full top ref valid a b v)
      ((envelope_le_iff B D V W paid v limit).mpr (covers v limit target))

/-! ## Worst-case cost

A deterministic decision tree can choose its next action and stopping
time from past reports. A true verdict certifies the targets. The false
verdict makes no assertion. A run uses a single fixed state throughout,
but a repeated probe can return a different admissible reading.
-/

inductive Plan (A : Type) where
  | stop (pass : Bool)
  | ask (j : A) (next : Rat → Plan A)

variable (cost : A → Nat)

def price : List A → Nat
  | [] => 0
  | j :: js => cost j + price js

def Reading (x : N → Rat) (j : A) (y : Rat) : Prop :=
  y - B.err j ≤ x (B.node j) ∧ x (B.node j) ≤ y + B.err j

inductive Run (x : N → Rat) : Plan A → Nat → Bool → Prop where
  | stop (pass : Bool) : Run x (.stop pass) 0 pass
  | ask {j : A} {next : Rat → Plan A} {n : Nat} {pass : Bool} (y : Rat) :
      Reading B x j y → Run x (next y) n pass → Run x (.ask j next) (cost j + n) pass

def Valid (budget : Nat) (plan : Plan A) : Prop :=
  ∀ x, Feasible B x → ∀ n pass, Run B cost x plan n pass →
    n ≤ budget ∧ (Reference B x → pass = true) ∧ (pass = true → Safe B x)

/-- Every state fitting a fixed script along its branch reaches the
    same verdict and pays the same price. -/
theorem common_branch (plan : Plan A) (y : A → Rat) :
    ∃ paid pass, ∀ x, Reports B paid y x → Run B cost x plan (price cost paid) pass := by
  induction plan with
  | stop pass => exact ⟨[], pass, fun _ _ => .stop pass⟩
  | ask j next ih =>
    obtain ⟨js, pass, follows⟩ := ih (y j)
    refine ⟨j :: js, pass, ?_⟩
    intro x reports
    exact .ask (y j) (reports j (by simp))
      (follows x (fun i hi => reports i (List.mem_cons_of_mem _ hi)))

/-- A fixed panel accepts exactly when some reference fits its history.
    The predicate P records the constraints from earlier reports. -/
noncomputable def panel : List A → ((N → Rat) → Prop) → Plan A
  | [], P => by
    classical
    exact .stop (decide (∃ g, Reference B g ∧ P g))
  | j :: js, P => .ask j (fun y => panel js (fun g => P g ∧ Reading B g j y))

theorem panel_result {x : N → Rat} (paid : List A) (P : (N → Rat) → Prop)
    {n : Nat} {pass : Bool} (run : Run B cost x (panel B paid P) n pass) :
    n = price cost paid ∧ (Reference B x → P x → pass = true) ∧
    (pass = true → ∃ g, Reference B g ∧ P g ∧
      ∀ j ∈ paid, x (B.node j) ≤ g (B.node j) + 2 * B.err j) := by
  induction paid generalizing P n pass with
  | nil =>
    classical
    rw [panel] at run
    cases run
    refine ⟨rfl, ?_, ?_⟩
    · intro ref kept
      exact decide_eq_true ⟨x, ref, kept⟩
    · intro accepted
      obtain ⟨g, ref, kept⟩ := of_decide_eq_true accepted
      exact ⟨g, ref, kept, by simp⟩
  | cons j js ih =>
    rw [panel] at run
    cases run with
    | ask y fit rest =>
      obtain ⟨bill, accept, sound⟩ := ih _ rest
      refine ⟨congrArg (Nat.add (cost j)) bill, fun ref kept => accept ref ⟨kept, fit⟩, ?_⟩
      intro accepted
      obtain ⟨g, ref, ⟨kept, other⟩, tail⟩ := sound accepted
      refine ⟨g, ref, kept, ?_⟩
      intro i hi
      rcases List.mem_cons.mp hi with same | member
      · subst i
        unfold Reading at fit other
        grind
      · exact tail i member

theorem remove_repeats (paid : List A) :
    ∃ js, js.Nodup ∧ price cost js ≤ price cost paid ∧ ∀ j, j ∈ paid → j ∈ js := by
  classical
  induction paid with
  | nil => exact ⟨[], by simp, by simp, by simp⟩
  | cons j paid ih =>
    obtain ⟨js, unique, bill, kept⟩ := ih
    by_cases member : j ∈ js
    · refine ⟨js, unique, ?_, ?_⟩
      · rw [price]
        omega
      · intro i hi
        exact (List.mem_cons.mp hi).elim (fun eq => eq.symm ▸ member) (kept i)
    · refine ⟨j :: js, List.nodup_cons.mpr ⟨member, unique⟩, Nat.add_le_add_left bill _, ?_⟩
      intro i hi
      exact List.mem_cons.mpr ((List.mem_cons.mp hi).imp_right (kept i))

/-- Exact budget equivalence. Even a tree with repeated probes and
    report-dependent stopping needs a fixed, duplicate-free cover within
    the same budget. Conversely a cover yields a valid fixed panel. -/
theorem adaptive_iff (full : Greatest (Feasible B) V) (top : Greatest (Reference B) W)
    (budget : Nat) :
    (∃ plan, Valid B cost budget plan) ↔
      ∃ paid, paid.Nodup ∧ price cost paid ≤ budget ∧ Covers B D V W paid := by
  constructor
  · rintro ⟨plan, ok⟩
    obtain ⟨paid, pass, follows⟩ := common_branch B cost plan (script B W)
    have good := ok W top.fits.1 _ _ (follows W (script_fits B W paid))
    have h := greatest_compatible B D full top.fits paid
    have safe := (ok _ h.fits.1 _ _ (follows _ h.fits.2)).2.2 (good.2.1 top.fits)
    obtain ⟨js, unique, bill, kept⟩ := remove_repeats cost paid
    refine ⟨js, unique, Nat.le_trans bill good.1, ?_⟩
    intro v b target
    rcases (envelope_le_iff B D V W paid v b).mp (safe v b target) with old | ⟨j, buy, bound⟩
    · exact .inl old
    · exact .inr ⟨j, kept j buy, bound⟩
  · rintro ⟨paid, _, bill, covers⟩
    refine ⟨panel B paid (fun _ => True), ?_⟩
    intro x valid n pass run
    obtain ⟨amount, accept, sound⟩ := panel_result B cost paid _ run
    refine ⟨amount.symm ▸ bill, fun ref => accept ref trivial, ?_⟩
    intro accepted v b target
    obtain ⟨g, ref, _, near⟩ := sound accepted
    refine Rat.le_trans (below_envelope B D full valid ?_ v)
      ((envelope_le_iff B D V W paid v b).mpr (covers v b target))
    intro j buy
    have close := near j buy
    have upper := top.bounds g ref (B.node j)
    unfold ceiling
    grind

#print axioms min_edges
#print axioms greatest_compatible
#print axioms breaches
#print axioms characterization
#print axioms adaptive_iff

end Fork.Bridge
