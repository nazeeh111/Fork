import Std

/-!
A finite observation scenario on normalized histories. There is one
permitted precision per query site. Repeated old boxes at a site have
already been intersected. The caller supplies a top ordered response W
attaining all target upper bounds together. Slacks and errors have been
divided by the current. This file does not formalize a circuit or parser.
-/
namespace Fork.OrderMargin

set_option maxHeartbeats 1700000
variable {H : Type}

structure Job (H : Type) where
  le : H → H → Prop
  active : H → Prop
  target : H → Prop
  measured : H → Prop
  lo : H → Rat
  hi : H → Rat
  cap : H → Rat
  err : H → Rat
  pos : ∀ i, 0 ≤ err i
  use : ∀ i, target i → active i

variable (J : Job H)

def Base (g : H → Rat) : Prop :=
  (∀ i j, J.le i j → g i ≤ g j) ∧
  (∀ i, 0 ≤ g i) ∧ (∀ i, ¬J.active i → g i = 0)

def Fits (r : H → Rat) : Prop :=
  ∀ i, J.measured i → J.lo i ≤ r i ∧ r i ≤ J.hi i

/-- Upper observations transfer to the base even if its lower observations
    need not hold. The supplied W must also fit all lower observations. -/
structure Top (W : H → Rat) : Prop where
  base : Base J W
  fits : Fits J W
  bounds : ∀ g, Base J g → (∀ i, J.measured i → g i ≤ J.hi i) →
    ∀ i, J.target i → g i ≤ W i
  passed : ∀ i, J.target i → W i ≤ J.cap i

/-- A measured upper endpoint at a dominating site certifies each
    claimed maximum. The witnesses can be different for each target. -/
theorem upper_witnesses {W : H → Rat}
    (base : Base J W) (fits : Fits J W)
    (pass : ∀ i, J.target i → W i ≤ J.cap i)
    (witness : ∀ i, J.target i → ∃ j, J.measured j ∧ J.le i j ∧ J.hi j ≤ W i) :
    Top J W := by
  refine ⟨base, fits, ?_, pass⟩
  intro g h old i target
  obtain ⟨j, seen, order, ceiling⟩ := witness i target
  have cmp := h.1 i j order
  have meter := old j seen
  grind

def Perturbed (d : Rat) (r : H → Rat) : Prop :=
  Fits J r ∧ ∃ g, Base J g ∧
    (∀ i, g i ≤ r i ∧ r i ≤ g i + d) ∧ (∀ i, ¬J.active i → r i = 0)

def Reports (query : H → Prop) (r y : H → Rat) : Prop :=
  ∀ i, query i → y i - J.err i ≤ r i ∧ r i ≤ y i + J.err i

def Protected (W : H → Rat) (d : Rat) (query : H → Prop) (x : H) : Prop :=
  (J.measured x ∧ J.hi x ≤ J.cap x) ∨ W x + d ≤ J.cap x ∨
    (query x ∧ W x + 2 * J.err x ≤ J.cap x)

def Service (d : Rat) (query : H → Prop) : Prop :=
  ∀ ref r y, Base J ref → Fits J ref → Perturbed J d r →
    Reports J query ref y → Reports J query r y →
    ∀ x, J.target x → r x ≤ J.cap x

theorem sufficient {W : H → Rat} {d : Rat} {query : H → Prop}
    (top : Top J W) (coverage : ∀ x, J.target x → Protected J W d query x) :
    Service J d query := by
  intro ref r y refbase refold valid reported consistent x hx
  obtain ⟨fits, g, base, bounded, _⟩ := valid
  have bound := top.bounds g base (by
    intro i h
    have p := bounded i
    have q := fits i h
    grind) x hx
  have below := top.bounds ref refbase (fun i h => (refold i h).2) x hx
  rcases coverage x hx with old | small | direct
  · have p := fits x old.1
    grind
  · have step := (bounded x).2
    grind
  · obtain ⟨ask, enough⟩ := direct
    have a := reported x ask
    have b := consistent x ask
    grind

def Script (W : H → Rat) (i : H) := W i + J.err i

theorem script_fits (W : H → Rat) (query : H → Prop) :
    Reports J query W (Script J W) := by
  intro i _
  have sign := J.pos i
  unfold Script
  grind

/-- The same ordered response and same reports work for every omitted
    history. Only the alternative at the exposed site needs to change. -/
theorem one_site {W : H → Rat} {d : Rat} {query : H → Prop} {x : H}
    (top : Top J W) (nonneg : 0 ≤ d) (hx : J.target x)
    (gap : ¬Protected J W d query x) :
    ∃ r, Perturbed J d r ∧ Reports J query r (Script J W) ∧
      J.cap x < r x ∧ ∀ i, i ≠ x → r i = W i := by
  classical
  have pass := top.passed x hx
  have act := J.use x hx
  let u := if J.measured x then min (J.hi x) (W x+d) else W x+d
  have hu : J.cap x < u ∧ u ≤ W x+d ∧ (J.measured x → u ≤ J.hi x) := by
    unfold Protected at gap
    unfold u
    split <;> grind
  let v := if query x then min u (W x+2*J.err x) else u
  have hv : J.cap x < v ∧ v ≤ u ∧ (query x → v ≤ W x+2*J.err x) := by
    unfold Protected at gap
    unfold v
    split <;> grind
  let r := fun i => if i = x then v else W i
  have same : ∀ i, i ≠ x → r i = W i := by
    intro i hn
    simp [r, hn]
  have atx : r x = v := by simp [r]
  refine ⟨r, ⟨?_, W, top.base, ?_, ?_⟩, ?_, ?_, same⟩
  · intro i h
    have f := top.fits i h
    by_cases e : i = x
    · subst i
      have old := hu.2.2 h
      grind
    · rw [same i e]
      exact f
  · intro i
    by_cases e : i = x
    · subst i
      grind
    · rw [same i e]
      grind
  · intro i h
    have other : i ≠ x := by grind
    rw [same i other]
    exact top.base.2.2 i h
  · intro i h
    by_cases e : i = x
    · subst i
      have bound := hv.2.2 h
      unfold Script
      grind
    · rw [same i e]
      exact script_fits J W query i h
  · rw [atx]
    exact hv.1

/-- Exact characterization. Necessity uses just the single common
    transcript above, so an adaptive procedure must pay for all exposed
    sites on the path it takes on that transcript. -/
theorem classification {W : H → Rat} {d : Rat} (query : H → Prop)
    (top : Top J W) (nonneg : 0 ≤ d) :
    Service J d query ↔ ∀ x, J.target x → Protected J W d query x := by
  constructor
  · intro guarantee x hx
    apply Classical.byContradiction
    intro gap
    obtain ⟨r, valid, shown, fail, _⟩ := one_site J top nonneg hx gap
    have safe := guarantee W r (Script J W) top.base top.fits valid
      (script_fits J W query) shown x hx
    grind
  · exact sufficient J top

#print axioms upper_witnesses
#print axioms sufficient
#print axioms script_fits
#print axioms one_site
#print axioms classification

end Fork.OrderMargin
