import Std

/-!
Two ingredients of history-dependent qualification. No finite dictionary of
functions is needed. Ordered queries and targets live in any preorder.
Errors are measured in resistance units after division by read current.
-/
namespace Fork.History

set_option maxHeartbeats 1500000
variable {H : Type}
variable (le : H → H → Prop)

def Mono (f : H → Rat) : Prop :=
  ∀ a b, le a b → f a ≤ f b

def hit (f : H → Rat) (x : H) (e y : Rat) : Prop :=
  y-e ≤ f x ∧ f x ≤ y+e

/-- A dominating query covers a target for every common observation on
    the service class. A report within error e can hide at most 2e more. -/
theorem coverage {f ref : H → Rat} {i j : H} {e y cap bound : Rat}
    (growth : Mono le f) (ordered : le j i)
    (query : hit f i e y) (same : hit ref i e y)
    (prior : ref i ≤ bound) (cost : bound + 2*e ≤ cap) : f j ≤ cap := by
  have step := growth j i ordered
  unfold hit at *
  grind

/-- Raise the loss on an entire principal upper set. This gives a
    counterexample for an omitted target, preserving all other constraints. -/
noncomputable def raiseAt (f : H → Rat) (j : H) (u : Rat) (i : H) : Rat := by
  classical
  exact if le j i then max u (f i) else f i

variable (trans : ∀ a b c, le a b → le b c → le a c)

include trans in
theorem monotone_raise {f : H → Rat} (mono : Mono le f) (j : H) (u : Rat) :
    Mono le (raiseAt le f j u) := by
  intro a b h
  have step := mono a b h
  have cmp := trans j a b
  unfold raiseAt
  split <;> split <;> grind

/- A single adverse response can replay ALL chosen queries, even when
    they happened to be chosen adaptively. Upper bounds on earlier evidence
    and on the chosen queries are explicit inputs. -/
include trans in
theorem uncovered (f : H → Rat) (j : H) (u cap : Rat)
    (mono : Mono le f) (self : le j j) (bad : cap < u)
    (old : H → Prop) (lo hi : H → Rat)
    (fits : ∀ i, old i → lo i ≤ f i ∧ f i ≤ hi i)
    (room : ∀ i, old i → le j i → u ≤ hi i)
    (queries : H → Prop) (err : H → Rat)
    (small : ∀ i, queries i → 0 ≤ err i)
    (gap : ∀ i, queries i → le j i → u ≤ f i + 2 * err i) :
    ∃ g, Mono le g ∧ cap < g j ∧
      (∀ i, old i → lo i ≤ g i ∧ g i ≤ hi i) ∧
      (∀ i, queries i → hit f i (err i) (f i + err i) ∧ hit g i (err i) (f i + err i)) := by
  refine ⟨raiseAt le f j u,monotone_raise le trans mono j u,?_,?_,?_⟩
  · unfold raiseAt
    split <;> grind
  · intro i h
    have p := fits i h
    have q := room i h
    unfold raiseAt
    split <;> grind
  · intro i h
    have p := small i h
    have q := gap i h
    unfold hit raiseAt
    split <;> grind

/-- A finite list of lower reports defines the least isotone fit when it
    satisfies the upper reports. -/
noncomputable def floor (labels : H → Rat) : List H → H → Rat
  | [], _ => 0
  | i::l, x => by
    classical
    exact if le i x then max (labels i) (floor labels l x) else floor labels l x

include trans in
theorem floor_rises (labels : H → Rat) (l : List H) :
    Mono le (floor le labels l) := by
  intro a b h
  induction l with
  | nil => simp [floor]
  | cons i tail ih =>
    have cmp := trans i a b
    simp only [floor]
    split <;> split <;> grind

theorem least (labels : H → Rat) (l : List H) (f : H → Rat) (mono : Mono le f)
    (nonneg : ∀ x, 0 ≤ f x) (fits : ∀ i ∈ l, labels i ≤ f i) (x : H) :
    floor le labels l x ≤ f x := by
  induction l with
  | nil => exact nonneg x
  | cons i tail ih =>
    have rest := ih (fun j hj => fits j (by simp [hj]))
    have head := fits i (by simp)
    have cmp := mono i x
    simp only [floor]
    split <;> grind

#print axioms coverage
#print axioms uncovered
#print axioms floor_rises
#print axioms least
end Fork.History
