import Information
/-!
Fork continuous monitoring. The local algebra is for rational values.
The analytic premise (positive RC kernels are concave on every positive-time
window) is external. The transcript statement permits an arbitrary type of
query times. A report is represented by twice its voltage drop.
-/
namespace Fork.Stream

/-- An affine envelope is bounded by its two checked endpoint values. -/
theorem cell (a1 a2 b0 b1 a b u d : Rat)
    (start : 0 ≤ u) (finish : u ≤ 1)
    (future : a ≤ a1 - (1-u)*(a2-a1))
    (present : (1-u)*b0 + u*b1 ≤ b)
    (left : 2*a1-a2-b0 ≤ d)
    (right : a1-b1 ≤ d) : a-b ≤ d := by
  have sign : 0 ≤ 1-u := by grind
  have l := Rat.mul_le_mul_of_nonneg_left left sign
  have r := Rat.mul_le_mul_of_nonneg_left right start
  grind

/-- Outward rounding must be directed correctly on all three knots. -/
theorem rounded (a1 a2 b0 b1 A1 A2 B0 B1 d : Rat)
    (u : a1 ≤ A1) (v : A2 ≤ a2)
    (w : B0 ≤ b0) (t : B1 ≤ b1)
    (l : 2*A1-A2-B0 ≤ d) (r : A1-B1 ≤ d) :
    2*a1-a2-b0 ≤ d ∧ a1-b1 ≤ d := by grind

variable {A : Type} {W : Type}

def hits (f : W → A → Rat) (d : Rat) (w : W) (t : A) (z : Rat) : Prop :=
  -d ≤ z-2*f w t ∧ z-2*f w t ≤ d

/-- A full common transcript defeats every adaptive polling rule, irrespective
    of its number of reads. Give every poll price zero. -/
theorem monitor_lower (p : Policy A Rat) (tasks : W → W → Prop)
    (D : W → Prop) (f : W → A → Rat) (d : Rat)
    (a b : W) (ha : D a) (hb : D b) (against : tasks a b)
    (positive : ∀ t, f a t-f b t ≤ d)
    (negative : ∀ t, f b t-f a t ≤ d) :
    ¬ Certifies (fun _ => 0) (hits f d) tasks p D 0 := by
  apply transcript_lower _ _ _ p (fun t => f a t+f b t) D 0
  intro s _
  refine ⟨a,b,ha,hb,against,?_⟩
  intro t _
  have pos := positive t
  have neg := negative t
  unfold hits
  grind

def score (f : A → Rat) : List (A × Rat) → Rat
  | [] => 0
  | (a,w)::tail => w*f a + score f tail

def size : List (A × Rat) → Rat
  | [] => 0
  | (_,w)::tail => max w (-w) + size tail

theorem signed (w x e : Rat) (lo : -e ≤ x) (hi : x ≤ e) :
    w*x ≤ max w (-w)*e := by
  by_cases h : 0 ≤ w
  · have equal : max w (-w) = w := by grind
    rw [equal]
    exact Rat.mul_le_mul_of_nonneg_left hi h
  · have pos : 0 ≤ -w := by grind
    have big : -x ≤ e := by grind
    have p := Rat.mul_le_mul_of_nonneg_left big pos
    grind

/-- Propagation of coordinate errors for a signed sample filter. -/
theorem filter_error (l : List (A × Rat)) (x z : A → Rat) (e : Rat)
    (lo : ∀ t, -e ≤ z t - x t) (hi : ∀ t, z t - x t ≤ e) :
    score z l - score x l ≤ size l * e := by
  induction l with
  | nil => simp only [score,size]; grind
  | cons h l ih =>
    obtain ⟨t,w⟩ := h
    have hw := signed w _ e (lo t) (hi t)
    simp only [score,size]
    grind

/-- Two endpoint classes with a strict signed-filter gap cannot agree on all
    readings. This is the sufficient direction, independent of dual search. -/
theorem separator (l : List (A × Rat)) (a b z : A → Rat) (e : Rat)
    (alo : ∀ t, -e ≤ z t - a t) (ahi : ∀ t, z t - a t ≤ e)
    (blo : ∀ t, -e ≤ z t - b t) (bhi : ∀ t, z t - b t ≤ e)
    (gap : score a l + 2*size l*e < score b l) : False := by
  have fa := filter_error l a z e alo ahi
  have fb := filter_error l z b e
    (fun t => by have h := bhi t; grind)
    (fun t => by have h := blo t; grind)
  grind

end Fork.Stream

#print axioms Fork.Stream.cell
#print axioms Fork.Stream.rounded
#print axioms Fork.Stream.monitor_lower
#print axioms Fork.Stream.filter_error
#print axioms Fork.Stream.separator
