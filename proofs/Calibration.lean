import Information

/-!
A prefix upper certificate can exclude an entire family of release
schedules, including arbitrarily many integral current quanta.  The face
selected at each prefix may be a different constraint.  Integers refer to
common scaled voltage and current units.  The last two lemmas use rational
volts, currents and chord weights.
-/
namespace Fork.Calibration

/-- Weighted past cumulative release. Nonnegative coefficients are
    successive decreases of an impulse response, possibly augmented by
    one positive term at the previous deadline for an excess-voltage face. -/
def memory (weight : Nat → Int) (x : Nat → Int) : Nat → Int
| 0 => 0
| n+1 => memory weight x n + weight n * x n

theorem memory_mono {n : Nat} (w x y : Nat → Int)
    (nonnegative : ∀ j, j < n → 0 ≤ w j)
    (ordered : ∀ j, j < n → x j ≤ y j) :
    memory w x n ≤ memory w y n := by
  induction n with
  | zero => simp [memory]
  | succ n ih =>
    have prev := ih (fun j e => nonnegative j (by omega))
                    (fun j e => ordered j (by omega))
    have last := Int.mul_le_mul_of_nonneg_left (ordered n (by omega))
                                                (nonnegative n (by omega))
    simp only [memory]
    omega

/-- Each bound has a coefficient on present cumulative work, a right
    side, and a nonnegative memory term. Taking a different row at each
    slot suffices. The candidate need not be feasible to give an upper
    certificate. -/
theorem prefix_bound {N : Nat} (c b x y : Nat → Int) (w : Nat → Nat → Int)
    (pos : ∀ i, i < N → 0 < c i)
    (dec : ∀ i, i < N → ∀ j, j < i → 0 ≤ w i j)
    (legal : ∀ i, i < N → c i * x i ≤ b i + memory (w i) x i)
    (cut : ∀ i, i < N → b i + memory (w i) y i < c i * (y i + 1)) :
    ∀ i, i < N → x i ≤ y i := by
  intro i
  induction i using Nat.strongRecOn with
  | ind i earlier =>
    intro small
    have order := memory_mono (w i) x y (dec i small)
                          (fun j hj => earlier j hj (by omega))
    have h := legal i small
    have e := cut i small
    apply Classical.byContradiction
    intro bad
    have step := Int.mul_le_mul_of_nonneg_left (show y i + 1 ≤ x i by omega)
                                              (show 0 ≤ c i from Int.le_of_lt (pos i small))
    omega

theorem missed_deadline {N j : Nat} (c b x y : Nat → Int) (w : Nat → Nat → Int)
    (pos : ∀ i, i < N → 0 < c i)
    (dec : ∀ i, i < N → ∀ k, k < i → 0 ≤ w i k)
    (legal : ∀ i, i < N → c i * x i ≤ b i + memory (w i) x i)
    (cut : ∀ i, i < N → b i + memory (w i) y i < c i * (y i + 1))
    (due : Int) (time : j < N) (insufficient : y j < due) : x j < due := by
  have h := prefix_bound c b x y w pos dec legal cut j time
  omega

/-- One noisy measurement bounds the series law on the whole chord.
    Both the core coefficient and its possible correlation with excess
    drop are accounted for. -/
theorem chord {x s k w gain upper e measured atX atS : Rat}
    (hw : 0 ≤ w) (tail : 0 ≤ (1-w)*k) (interpolate : x = (1-w)*k + w*s)
    (core : gain ≤ upper) (convex : atX ≤ w*atS)
    (readout : gain*s+atS ≤ measured+e) :
    gain*x + atX ≤ upper*((1-w)*k) + w*(measured+e) := by
  have first := Rat.mul_le_mul_of_nonneg_right core tail
  have rest := Rat.mul_le_mul_of_nonneg_left readout hw
  have decomposition : gain*x = gain*((1-w)*k) + w*(gain*s) := by
    rw [interpolate]
    grind
  have h : w*(gain*s+atS) = w*(gain*s)+w*atS := by grind
  grind

/-- The midpoint transcript is feasible in two worlds whenever the
    active excess is at most twice the readout radius. No independence
    or averaging of errors is assumed. -/
theorem midpoint {core extra e : Rat} (small : -2*e ≤ extra) (large : extra ≤ 2*e) :
    ∃ y : Rat, (core-e ≤ y ∧ y ≤ core+e) ∧
               (core+extra-e ≤ y ∧ y ≤ core+extra+e) := by
  refine ⟨core+extra/2, ?_⟩
  grind

/-- A linear-compatible reset report limits every interior value by
    the upper core plus twice the voltage radius times the chord weight. -/
theorem qualified {x s k w gain upper e measured atX atS : Rat}
    (hw : 0 ≤ w) (tail : 0 ≤ (1-w)*k) (interpolate : x = (1-w)*k + w*s)
    (core : gain ≤ upper) (convex : atX ≤ w*atS)
    (readout : gain*s+atS ≤ measured+e) (linear : measured ≤ upper*s+e) :
    gain*x + atX ≤ upper*x + 2*w*e := by
  have estimate := chord hw tail interpolate core convex readout
  have rhs := Rat.mul_le_mul_of_nonneg_left
                (show measured+e ≤ upper*s+e+e by grind) hw
  have identity : upper*((1-w)*k)+w*(upper*s+e+e) = upper*x+2*w*e := by
    rw [interpolate]
    grind
  grind

#print axioms prefix_bound
#print axioms missed_deadline
#print axioms chord
#print axioms midpoint
#print axioms qualified
end Fork.Calibration
