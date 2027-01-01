import Std

/-!
Qualification of normalized histories under a fixed bound on variation
between replicas. All quantities below are resistances. H may include
inactive histories and labels with no tests. R is the replica type. The
cold contact, current normalization and finite order matrix are premises.
-/
namespace Fork.Spread
set_option maxHeartbeats 1700000

variable {R H : Type} [DecidableEq R]

structure Batch (R H : Type) where
  le : H → H → Prop
  active : H → Prop
  measured : R → H → Prop
  target : R → H → Prop
  lo : R → H → Rat
  hi : R → H → Rat
  cap : R → H → Rat
  err : R → H → Rat
  spread : Rat
  orderSlack : Rat
  nonnegative : 0 ≤ spread
  slackOK : 0 ≤ orderSlack
  validErr : ∀ i p, 0 ≤ err i p
  positive : ∀ i p, target i p → active p

variable (B : Batch R H)

def toll (i j : R) := if i = j then (0 : Rat) else B.spread

theorem triangle (i j k : R) : toll B i k ≤ toll B i j + toll B j k := by
  have h := B.nonnegative
  unfold toll
  split <;> split <;> split <;> grind

def Ordered (g : R → H → Rat) : Prop :=
  (∀ i p q, B.le p q → g i p ≤ g i q) ∧
  (∀ i p, 0 ≤ g i p) ∧ (∀ i p, ¬B.active p → g i p = 0)

def Close (f : R → H → Rat) : Prop :=
  ∀ i j p, f i p ≤ f j p + toll B i j

def Recorded (f : R → H → Rat) : Prop :=
  ∀ i p, B.measured i p → B.lo i p ≤ f i p ∧ f i p ≤ B.hi i p

def Reference (f : R → H → Rat) : Prop := Ordered B f ∧ Close B f ∧ Recorded B f

def Admissible (f : R → H → Rat) : Prop :=
  Close B f ∧ Recorded B f ∧ (∀ i p, ¬B.active p → f i p = 0) ∧
  ∃ g, Ordered B g ∧ ∀ i p, g i p ≤ f i p ∧ f i p ≤ g i p + B.orderSlack

structure Top (w : R → H → Rat) : Prop where
  fits : Reference B w
  anchor : ∀ i p, ∃ j q, B.le p q ∧ B.measured j q ∧ B.hi j q + toll B i j ≤ w i p
  earlier : ∀ i p, B.target i p → w i p ≤ B.cap i p

def Agree (buy : R → H → Prop) (y f : R → H → Rat) : Prop :=
  ∀ j p, buy j p → y j p - B.err j p ≤ f j p ∧ f j p ≤ y j p + B.err j p

def Protects (w : R → H → Rat) (buy : R → H → Prop) (i : R) (p : H) : Prop :=
  w i p + B.orderSlack ≤ B.cap i p ∨
  (∃ j, B.measured j p ∧ B.hi j p + toll B i j ≤ B.cap i p) ∨
  (∃ j, buy j p ∧ w j p + 2 * B.err j p + toll B i j ≤ B.cap i p)

def Service (buy : R → H → Prop) : Prop :=
  ∀ g f y, Reference B g → Admissible B f → Agree B buy y g → Agree B buy y f →
  ∀ i p, B.target i p → f i p ≤ B.cap i p

variable {w : R → H → Rat} {buy : R → H → Prop}

theorem sufficient (top : Top B w)
    (guard : ∀ i p, B.target i p → Protects B w buy i p) : Service B buy := by
  intro g f y ref adm ay bys i p used
  rcases guard i p used with budget | ⟨j, h, b⟩ | ⟨j, h, b⟩
  · obtain ⟨j,q,h,seen,bound⟩ := top.anchor i p
    have close := adm.1 i j q
    have old := (adm.2.1 j q seen).2
    obtain ⟨base,ord,fit⟩ := adm.2.2.2
    have hi := (fit i p).2
    have lo := (fit i q).1
    have step := ord.1 i p q h
    grind
  · have box := (adm.2.1 j p h).2
    have move := adm.1 i j p
    grind
  · obtain ⟨k,q,step,seen,bound⟩ := top.anchor j p
    have old := (ref.2.2 k q seen).2
    have grow := ref.1.1 j p q step
    have close := ref.2.1 j k q
    have low := (ay j p h).1
    have high := (bys j p h).2
    have transfer := adm.1 i j p
    grind

def reports (w : R → H → Rat) (i : R) (p : H) := w i p + B.err i p

omit [DecidableEq R] in
theorem common (w : R → H → Rat) (buy : R → H → Prop) : Agree B buy (reports B w) w := by
  intro i p _
  have h := B.validErr i p
  unfold reports
  grind

variable [DecidableEq H]

def lift (w : R → H → Rat) (i : R) (p : H) (v : Rat) (j : R) (q : H) :=
  if q = p then max (w j q) (v - toll B i j) else w j q

theorem lift_close (top : Top B w) (i : R) (p : H) (v : Rat) :
    Close B (lift B w i p v) := by
  intro j k q
  have prev := top.fits.2.1 j k q
  have t := triangle B i j k
  unfold lift
  split <;> grind

/-- Every queried prefix with a different history keeps its response, even
    when it belongs to the same physical replica. -/
theorem indistinguishable (top : Top B w) (i : R) (p : H) (v : Rat)
    (wanted : B.target i p) (breach : B.cap i p < v)
    (residual : v ≤ w i p + B.orderSlack)
    (old : ∀ j, B.measured j p → v ≤ B.hi j p + toll B i j)
    (test : ∀ j, buy j p → v ≤ w j p + 2*B.err j p + toll B i j) :
    ∃ f, Admissible B f ∧ Agree B buy (reports B w) f ∧ B.cap i p < f i p ∧
         ∀ k q, q ≠ p → f k q = w k q := by
  refine ⟨lift B w i p v, ⟨lift_close B top i p v, ?_, ?_, w, top.fits.1, ?_⟩, ?_, ?_, ?_⟩
  · intro j q h
    have box := top.fits.2.2 j q h
    by_cases eq : q = p
    · subst q
      have room := old j h
      simp only [lift, ite_true]
      grind
    · simp only [lift, eq, ite_false]
      exact box
  · intro j q inactive
    have active := B.positive i p wanted
    have n : q ≠ p := by grind
    simp [lift, n, top.fits.1.2.2 j q inactive]
  · intro j q
    have nn := B.slackOK
    have near := top.fits.2.1 i j p
    unfold lift
    split <;> grind
  · intro j q h
    have nn := B.validErr j q
    by_cases eq : q = p
    · subst q
      have gap := test j h
      simp [reports, lift]
      grind
    · simp only [lift, eq, ite_false]
      exact common B w buy j q h
  · simp [lift, toll]
    grind
  · intro j q other
    simp [lift, other]

/-- Find a strict gap below every endpoint in a finite list, so that a
    missing upper certificate implies an actual alternative. -/
theorem finite_gap (A : Type) (xs : List A) (b t : Rat) (bound : A → Rat)
    (start : b < t) (above : ∀ i, b < bound i) :
    ∃ v, b < v ∧ v ≤ t ∧ ∀ i ∈ xs, v ≤ bound i := by
  induction xs generalizing t with
  | nil => exact ⟨t,start,by grind,by simp⟩
  | cons i xs ih =>
    obtain ⟨v,yes,below,tail⟩ := ih (min t (bound i)) (by have hh := above i; grind)
    refine ⟨v,yes,by grind,?_⟩
    intro j h
    simp only [List.mem_cons] at h
    rcases h with e | member
    · subst j
      grind
    · exact tail j member

theorem characterization (replicas : List R) (all : ∀ i, i ∈ replicas) (top : Top B w) :
    Service B buy ↔ ∀ i p, B.target i p → Protects B w buy i p := by
  classical
  constructor
  · intro success i p wanted
    apply Classical.byContradiction
    intro gap
    let t := w i p + B.orderSlack
    have ht : B.cap i p < t := by
      unfold t
      unfold Protects at gap
      grind
    let past := fun j => if B.measured j p then B.hi j p + toll B i j else t
    let paid := fun j => if buy j p then w j p + 2*B.err j p + toll B i j else t
    have p1 : ∀ j, B.cap i p < past j := by
      intro j
      unfold past
      unfold Protects at gap
      split <;> grind
    have p2 : ∀ j, B.cap i p < paid j := by
      intro j
      unfold paid
      unfold Protects at gap
      split <;> grind
    obtain ⟨u,hu,below,hist⟩ := finite_gap R replicas (B.cap i p) t past ht p1
    obtain ⟨v,hv,bound,charges⟩ := finite_gap R replicas (B.cap i p) u paid hu p2
    have residual : v ≤ w i p + B.orderSlack := by unfold t at below; grind
    have old : ∀ j, B.measured j p → v ≤ B.hi j p + toll B i j := by
      intro j h
      have step := hist j (all j)
      simp only [past,h,ite_true] at step
      grind
    have fresh : ∀ j, buy j p → v ≤ w j p + 2*B.err j p + toll B i j := by
      intro j h
      have step := charges j (all j)
      simpa [paid,h] using step
    obtain ⟨f,adm,identical,fail,_⟩ :=
      indistinguishable B top i p v wanted hv residual old fresh
    have valid := success w f (reports B w) top.fits adm (common B w buy) identical i p wanted
    grind
  · exact sufficient B top

omit [DecidableEq R] [DecidableEq H] in
/-- Reduction used by the price calculation. In a successful set of
    purchases, the selected test with the smallest upper endpoint can
    replace every transfer from another job. Self matches remain special. -/
theorem necessary_self (upper cap : R → Rat) (chosen needed : R → Prop)
    (s : Rat) (leader : R) (best : ∀ j, chosen j → upper leader ≤ upper j)
    (valid : ∀ i, needed i → ∃ j, chosen j ∧
      ((j = i ∧ upper j ≤ cap i) ∨ upper j + s ≤ cap i)) (i : R) (need : needed i)
    (outside : cap i < upper leader + s) : chosen i ∧ upper i ≤ cap i := by
  obtain ⟨j,sel,ok⟩ := valid i need
  have cheapest := best j sel
  rcases ok with ⟨eq,safe⟩ | other
  · subst j
    exact ⟨sel,safe⟩
  · grind

/-- Transport a lower reading through a dominating history and a change
    of replica. Identical histories incur no residual penalty. -/
theorem lower_report {f : R → H → Rat} (valid : Admissible B f)
    (i j : R) (p q : H) (paid : B.measured j q) (earlier : B.le q p) :
    B.lo j q - toll B j i - (if p = q then 0 else B.orderSlack) ≤ f i p := by
  have recorded := (valid.2.1 j q paid).1
  have near := valid.1 j i q
  obtain ⟨g, rule, boxes⟩ := valid.2.2.2
  have a := boxes i q
  have b := boxes i p
  have order := rule.1 i q p earlier
  split <;> grind

/-- A paid lower bound that exceeds one frozen cap rules out every
    joint pass there, even if more observations become available. -/
theorem forced {f : R → H → Rat} (valid : Admissible B f)
    (i j : R) (p q : H) (paid : B.measured j q) (earlier : B.le q p)
    (breach : B.cap i p < B.lo j q - toll B j i - (if p = q then 0 else B.orderSlack)) :
    B.cap i p < f i p := by
  have step := lower_report B valid i j p q paid earlier
  grind

#print axioms lower_report
#print axioms forced

#print axioms triangle
#print axioms sufficient
#print axioms common
#print axioms lift_close
#print axioms indistinguishable
#print axioms finite_gap
#print axioms characterization
#print axioms necessary_self

end Fork.Spread
