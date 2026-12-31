import Std

/-!
The algebra behind the carryover checker. All scalar statements here are
over Rat. A positive linear functional represents an average of tests over
an arbitrary domain. No choice of a finite grid is needed for the exclusion.
Continuity between the finitely many sites is discussed in the manuscript.
-/
namespace Fork.Carryover

set_option maxHeartbeats 1500000

structure Box where
  position : Rat
  low : Rat
  high : Rat

def fit (f : Rat → Rat) (data : List Box) : Prop :=
  ∀ i ∈ data, i.low ≤ f i.position ∧ f i.position ≤ i.high

def rising (f : Rat → Rat) : Prop := ∀ x y, x ≤ y → f x ≤ f y

def lower : List Box → Rat → Rat
  | [], _ => 0
  | i :: rest, x =>
    if i.position ≤ x then max i.low (lower rest x) else lower rest x

theorem lower_rising (data : List Box) : rising (lower data) := by
  intro x y h
  induction data with
  | nil => simp [lower]
  | cons i tail ih =>
    simp only [lower]
    split <;> split <;> grind

theorem lower_above (data : List Box) (i : Box) (hi : i ∈ data) :
    i.low ≤ lower data i.position := by
  induction data with
  | nil => simp at hi
  | cons j tail ih =>
    simp only [List.mem_cons] at hi
    simp only [lower]
    split <;> grind

theorem lower_below (data : List Box) (x u : Rat)
    (pos : 0 ≤ u) (limit : ∀ j ∈ data, j.position ≤ x → j.low ≤ u) :
    lower data x ≤ u := by
  induction data with
  | nil => exact pos
  | cons i tail ih =>
    have h := ih (fun j hj => limit j (by simp [hj]))
    have f := limit i (by simp)
    simp only [lower]
    split <;> grind

/-- The data include the origin with interval [0,0]. Every forced pairwise
    order, including orders against the origin, is necessary and sufficient
    for a nondecreasing fit to the finite boxes. -/
theorem box_order (data : List Box) (pos : ∀ i ∈ data, 0 ≤ i.high) :
    (∃ f, rising f ∧ fit f data) ↔
    (∀ i ∈ data, ∀ j ∈ data, i.high < j.low → i.position < j.position) := by
  constructor
  · rintro ⟨f,mono,ok⟩ i hi j hj gap
    by_cases h : j.position ≤ i.position
    · have m := mono _ _ h
      have a := (ok j hj).1
      have b := (ok i hi).2
      grind
    · grind
  · intro ord
    refine ⟨lower data,lower_rising data,?_⟩
    intro i hi
    refine ⟨lower_above data i hi,lower_below data i.position i.high (pos i hi) ?_⟩
    intro j hj before
    have h := ord i hi j hj
    grind

variable {D : Type}

/-- Only positivity and linearity of the common averaging operator are used. -/
structure Mean (D : Type) where
  avg : (D → Rat) → Rat
  zero : avg (fun _ => 0) = 0
  lin : ∀ (a : Rat) (f g : D → Rat),
      avg (fun t => a * f t + g t) = a * avg f + avg g
  negative : ∀ f, (∀ t, f t ≤ 0) → avg f ≤ 0

structure Comparison (D : Type) where
  weight : Rat
  pos : 0 < weight
  delta : D → Rat

def total : List (Comparison D) → D → Rat
  | [], _ => 0
  | p::l, t => p.weight * p.delta t + total l t

theorem total_nonnegative (μ : Mean D) (l : List (Comparison D))
    (pos : ∀ p ∈ l, 0 < μ.avg p.delta) : 0 ≤ μ.avg (total l) := by
  induction l with
  | nil => rw [show total ([] : List (Comparison D)) = (fun _ => 0) by funext t; rfl, μ.zero]
           exact Rat.le_refl
  | cons p rest ih =>
    have tail := ih (fun j hj => pos j (by simp [hj]))
    have head := Rat.mul_pos p.pos (pos p (by simp))
    have rule : total (p::rest) = (fun t => p.weight * p.delta t + total rest t) := rfl
    rw [rule, μ.lin]
    grind

/-- Every positively weighted strict comparison would have a positive
    average. A pointwise nonpositive combination excludes them jointly. -/
theorem exclude (μ : Mean D) (p : Comparison D) (rest : List (Comparison D))
    (global : ∀ t, total (p::rest) t ≤ 0)
    (pos : ∀ j ∈ p::rest, 0 < μ.avg j.delta) : False := by
  have upper := μ.negative _ global
  have tail := total_nonnegative μ rest (fun j hj => pos j (by simp [hj]))
  have head := Rat.mul_pos p.pos (pos p (by simp))
  have rule : total (p::rest) = (fun t => p.weight * p.delta t + total rest t) := rfl
  rw [rule, μ.lin] at upper
  grind

/-- A matched final read cancels both cold terms and the linear tail. -/
theorem contrast (cold tail current loss : Rat) :
    (tail + cold + current * loss) - tail - cold = current * loss := by grind

def target (r : Rat) := 8 + 8*r + 8*r*r
def spaced (r : Rat) := 3 + 24*r
def train (r : Rat) := 3 + 15*r + 15*r*r

theorem each_mode (r : Rat) (lo : 0 ≤ r) (hi : r ≤ 1) :
    target r ≤ 15 ∨ target r ≤ spaced r := by
  unfold target spaced
  by_cases h : r ≤ 1/2
  · left
    have u := Rat.mul_le_mul_of_nonneg_left h lo
    grind
  · right
    have u := Rat.mul_le_mul_of_nonneg_left (show 1-r ≤ 1/2 by grind)
                 (show 0 ≤ 1-r by grind)
    grind

theorem mixture_gap :
    15 < (target (1/10) + target (9/10))/2 ∧
    (spaced (1/10) + spaced (9/10))/2 < (target (1/10) + target (9/10))/2 := by
  unfold spaced target
  grind

theorem paired_identity (r : Rat) :
    7*15 + 8*train r = 15 * target r + 9 := by
  unfold train target
  grind

#print axioms box_order
#print axioms exclude
#print axioms contrast
#print axioms each_mode
#print axioms mixture_gap
#print axioms paired_identity
end Fork.Carryover
