import Information

/-!
Two scalar work measurements can be optimal against arbitrary adaptive
signed drives. Only Std. All port responses and errors here are rational.
The physical realization of the echo pairs and the stationary lag identity
are supplied separately. The proof has no finite menu or grid assumption.
-/
namespace Fork.Work

set_option maxHeartbeats 1800000

variable {A W : Type}

/-- Active slots may be individual triangles or entire replay blocks.
    first and last are unsigned endpoint amplitudes, with the polarity of
    their product recorded separately. hot is the energy on selected slots. -/
structure Window (A : Type) where
  n : Rat
  k : Rat
  cost : A → Nat
  full : Nat
  length : A → Rat
  energy : A → Rat
  hot : A → Rat
  first : A → Rat
  last : A → Rat
  reverse : A → Bool
  energy_le : ∀ a, 0 ≤ energy a ∧ energy a ≤ length a
  peak : ∀ a, 0 ≤ first a ∧ first a ≤ 1 ∧ 0 ≤ last a ∧ last a ≤ 1
  illuminated : ∀ a, 0 ≤ hot a ∧ hot a ≤ k
  short : ∀ a, cost a < full → first a * last a = 0 ∧ length a ≤ n-1
  long : ∀ a, full ≤ cost a →
    (first a)^2 + (last a)^2 ≤ energy a ∧
    energy a ≤ (first a)^2 + (last a)^2 + (n-2)

/-- Short records have zero overlap at the last full lag. -/
def lot (p : Window A) (a : A) (o : Bool) : Rat :=
  if o = p.reverse a then p.energy a - p.first a * p.last a
  else p.energy a + p.first a * p.last a

def favors (p : Window A) (a : A) (o : Bool) : Prop :=
  0 ≤ lot p a o ∧ lot p a o ≤ p.n - 1

theorem endpoints (x y : Rat) (x0 : 0 ≤ x) (x1 : x ≤ 1) (y0 : 0 ≤ y) (y1 : y ≤ 1) :
    0 ≤ x^2+y^2-x*y ∧ x^2+y^2-x*y ≤ 1 := by
  have xx := Rat.mul_nonneg x0 x0
  have yy := Rat.mul_nonneg y0 y0
  have ux := Rat.mul_le_mul_of_nonneg_left x1 x0
  have uy := Rat.mul_le_mul_of_nonneg_left y1 y0
  by_cases h : x ≤ y
  · have lo := Rat.mul_le_mul_of_nonneg_left h y0
    have hi := Rat.mul_le_mul_of_nonneg_left h x0
    grind
  · have hy : y ≤ x := by grind
    have lo := Rat.mul_le_mul_of_nonneg_left hy x0
    have hi := Rat.mul_le_mul_of_nonneg_left hy y0
    grind

variable (p : Window A)

theorem either (a : A) (o : Bool) (h : p.cost a < p.full) : favors p a o := by
  have := p.short a h
  have := p.energy_le a
  unfold favors lot
  split <;> grind

theorem one (a : A) : favors p a (p.reverse a) := by
  by_cases h : p.cost a < p.full
  · exact either p _ _ h
  obtain ⟨a0,a1,b0,b1⟩ := p.peak a
  have h1 := endpoints _ _ a0 a1 b0 b1
  have h2 := p.long a (by omega)
  simp only [favors,lot,ite_true]
  grind

private theorem small (s : List A) (o : Bool) (cost : fee p.cost s < p.full) :
    ∀ a ∈ s, favors p a o := by
  induction s with
  | nil => simp
  | cons x xs ih =>
    simp only [fee] at cost
    intro a mem
    rcases List.mem_cons.mp mem with same | later
    · subst a
      exact either p _ _ (by omega)
    · exact ih (by omega) a later

/-- A single polarity works for the whole cheap path. The hard pair
    can depend on the path but its common transcript does not. -/
theorem polarity (s : List A) (cost : fee p.cost s < 2*p.full) :
    ∃ o, ∀ a ∈ s, favors p a o := by
  induction s with
  | nil => exact ⟨false, by simp⟩
  | cons x xs ih =>
    simp only [fee] at cost
    by_cases cheap : p.cost x < p.full
    · obtain ⟨o,rest⟩ := ih (by omega)
      refine ⟨o,?_⟩
      intro a mem
      rcases List.mem_cons.mp mem with same | later
      · subst a
        exact either p x o cheap
      · exact rest a later
    · refine ⟨p.reverse x,?_⟩
      intro a mem
      rcases List.mem_cons.mp mem with same | later
      · subst a
        exact one p x
      · exact small p xs _ (by omega) a later

variable (v : W → A → Rat) (D : W → Prop) (opposes : W → W → Prop)
variable (α β : Rat)

def reading (w : W) (a : A) (r : Rat) : Prop :=
  v w a - (α + β*p.length a) ≤ r ∧ r ≤ v w a + (α + β*p.length a)

def shift (c δ : Rat) (a : A) (o : Bool) : Rat :=
    β*p.energy a + c*lot p a o + 2*δ*p.hot a

theorem unavoidable (b : Nat) (tree : Policy A Rat)
    (center : A → Rat) (c δ : Rat) (hc : 0 ≤ c) (hd : 0 ≤ δ)
    (hb : 0 ≤ β) (slack : c*(p.n-1) + 2*δ*p.k ≤ α)
    (pairs : ∀ o, ∃ x y, D x ∧ D y ∧ opposes x y ∧
        ∀ a, v x a = center a - shift p β c δ a o ∧
             v y a = center a + shift p β c δ a o)
    (ok : Certifies p.cost (reading p v α β) opposes tree D b) :
    2*p.full ≤ b := by
  apply Nat.le_of_not_lt
  intro smallcost
  apply transcript_lower p.cost (reading p v α β) opposes tree center D b _ ok
  intro s paid
  obtain ⟨o,common⟩ := polarity p s (by omega)
  obtain ⟨x,y,X,Y,conflict,H⟩ := pairs o
  refine ⟨x,y,X,Y,conflict,?_⟩
  intro a mem
  have loose := common a mem
  have ene := p.energy_le a
  have lit := p.illuminated a
  have first := Rat.mul_le_mul_of_nonneg_left ene.2 hb
  have second := Rat.mul_le_mul_of_nonneg_left loose.2 hc
  have third := Rat.mul_le_mul_of_nonneg_left lit.2 (show 0 ≤ 2*δ by grind)
  have x0 := Rat.mul_nonneg hb ene.1
  have y0 := Rat.mul_nonneg hc loose.1
  have z0 := Rat.mul_nonneg (show 0 ≤ 2*δ by grind) lit.1
  obtain ⟨vx,vy⟩ := H a
  unfold reading
  unfold shift at vx vy
  grind

/-- Equal weighting of a complementary pair. The caller supplies the
    error of the noiseless linear work identity, including any variation. -/
theorem sufficient (a b : A) (target : W → Rat) (limit margin weight drift : Rat)
    (nonneg : 0 ≤ weight)
    (opposite : ∀ x y, opposes x y → target x ≤ limit-margin ∧ limit+margin ≤ target y)
    (precision : ∀ w, D w →
       target w - drift ≤ weight*(v w a + v w b) ∧
       weight*(v w a + v w b) ≤ target w + drift)
    (clear : drift + weight*((α+β*p.length a)+(α+β*p.length b)) < margin) :
    Certifies p.cost (reading p v α β) opposes (fixed [a,b]) D (fee p.cost [a,b]) := by
  apply batch_upper
  intro x y hx hy bad
  apply Classical.byContradiction
  intro overlap
  have joint : ∀ u ∈ [a,b], ∃ r, reading p v α β x u r ∧ reading p v α β y u r := by
    intro u mem
    apply Classical.byContradiction
    intro none
    exact overlap ⟨u,mem,fun r h => none ⟨r,h⟩⟩
  obtain ⟨f,Xa,Ya⟩ := joint a (by simp)
  obtain ⟨g,Xb,Yb⟩ := joint b (by simp)
  have actual := opposite x y bad
  have estx := (precision x hx).2
  have esty := (precision y hy).1
  unfold reading at Xa Ya Xb Yb
  have l := Rat.mul_le_mul_of_nonneg_left
    (show f+g ≤ v x a + v x b + ((α+β*p.length a)+(α+β*p.length b)) by grind) nonneg
  have h := Rat.mul_le_mul_of_nonneg_left
    (show v y a + v y b - ((α+β*p.length a)+(α+β*p.length b)) ≤ f+g by grind) nonneg
  grind

end Fork.Work

#print axioms Fork.Work.endpoints
#print axioms Fork.Work.polarity
#print axioms Fork.Work.unavoidable
#print axioms Fork.Work.sufficient
