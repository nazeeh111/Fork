import Std

/-!
Finite rational dual certificates. A is the type of admissible modes (it
can be infinite). K indexes inequalities, including the block capacities.
The chosen world has finite support. This file checks the algebraic core.
The real-measure extension uses positivity and linearity of integration.
-/
namespace Fork.Cones

universe u v
def value {A : Type u} (xs : List (A × Rat)) (f : A → Rat) : Rat :=
  match xs with
  | [] => 0
  | (a,m)::tail => m*f a + value tail f

def positive {A : Type u} (xs : List (A × Rat)) : Prop :=
  ∀ w ∈ xs, 0 ≤ w.2

theorem law {A : Type u} (xs : List (A × Rat)) (f g : A → Rat) (t : Rat) :
    value xs (fun z => t*f z + g z) = t*value xs f + value xs g := by
  induction xs with
  | nil => simp only [value]; grind
  | cons a xs ih =>
    cases a
    simp only [value,ih]
    grind

theorem zero {A : Type u} (xs : List (A × Rat)) :
    value xs (fun _ => 0) = 0 := by
  induction xs with
  | nil => rfl
  | cons a xs ih =>
    cases a
    simp only [value,ih]
    grind

theorem monotone {A : Type u} (xs : List (A × Rat)) (f g : A → Rat)
    (pos : positive xs) (order : ∀ z, f z ≤ g z) :
    value xs f ≤ value xs g := by
  induction xs with
  | nil => simp [value]
  | cons a xs ih =>
    obtain ⟨x,m⟩ := a
    have hm : 0 ≤ m := pos (x,m) (by simp)
    have sub : positive xs := fun p hp => pos p (by simp [hp])
    have h := Rat.mul_le_mul_of_nonneg_left (order x) hm
    have ht := ih sub
    simp only [value]
    grind

variable {A : Type u} {K : Type v}

theorem exchange (world : List (A × Rat)) (price : List (K × Rat))
    (row : K → A → Rat) :
    value world (fun z => value price (fun k => row k z)) =
    value price (fun k => value world (row k)) := by
  induction price with
  | nil =>
    simp only [value,zero]
  | cons p price ih =>
    obtain ⟨k,t⟩ := p
    simp only [value]
    rw [law]
    exact congrArg (fun r => t*value world (row k)+r) ih

theorem dual (world : List (A × Rat)) (price : List (K × Rat))
    (row : K → A → Rat) (b : K → Rat) (task : A → Rat)
    (pos : positive world) (nonneg : positive price)
    (fits : ∀ k, value world (row k) ≤ b k)
    (global : ∀ a, task a ≤ value price (fun k => row k a)) :
    value world task ≤ value price b := by
  have h := monotone world task (fun z => value price (fun k => row k z)) pos global
  rw [exchange world price row] at h
  exact Rat.le_trans h (monotone price (fun k => value world (row k)) b nonneg fits)

theorem excludes (price : List (K × Rat)) (row : K → A → Rat) (b : K → Rat)
    (nonneg : positive price)
    (global : ∀ a, 0 ≤ value price (fun k => row k a)) (sep : value price b < 0) :
    ¬ ∃ world, positive world ∧ ∀ k, value world (row k) ≤ b k := by
  rintro ⟨world,pos,ok⟩
  have absurd := dual world price row b (fun _ => 0) pos nonneg ok global
  rw [zero] at absurd
  grind

theorem robustness (world : List (A × Rat)) (price : List (K × Rat))
    (row : K → A → Rat) (b extra : K → Rat) (task : A → Rat)
    (payoff radius slope : Rat)
    (pos : positive world) (nonneg : positive price)
    (fits : ∀ k, value world (row k) + extra k ≤ b k)
    (global : ∀ a, task a ≤ value price (fun k => row k a))
    (residual : payoff - value price extra ≤ slope * radius) :
    value world task + payoff ≤ value price b + slope * radius := by
  have h : ∀ k, value world (row k) ≤ (-1) * extra k + b k := by
    intro k
    have e := fits k
    grind
  have result := dual world price row (fun k => (-1)*extra k + b k)
    task pos nonneg h global
  rw [law] at result
  grind

/-- A zero task with a strictly negative intercept proves the minimum size
    of an omitted mechanism, using the residual support at unit radius. -/
theorem discrepancy (world : List (A × Rat)) (price : List (K × Rat))
    (row : K → A → Rat) (b extra : K → Rat) (radius slope claim : Rat)
    (pos : positive world) (nonneg : positive price)
    (fits : ∀ k, value world (row k) + extra k ≤ b k)
    (global : ∀ a, 0 ≤ value price (fun k => row k a))
    (support : -value price extra ≤ slope * radius)
    (hp : 0 < slope) (target : slope * claim ≤ -value price b) :
    claim ≤ radius := by
  have h := robustness world price row b extra (fun _ => 0) 0 radius slope
    pos nonneg fits global (by grind)
  rw [zero] at h
  apply Rat.le_of_mul_le_mul_left _ hp
  grind

end Fork.Cones

#print axioms Fork.Cones.dual
#print axioms Fork.Cones.excludes
#print axioms Fork.Cones.robustness
#print axioms Fork.Cones.discrepancy
