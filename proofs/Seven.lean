import Std
/-!
A short obstruction on pairs of six-block words and an exact
weighted complementary pair of length seven.

Signatures store five aperiodic sidelobes. The first bit can be set to
+1, since multiplying a word by its initial sign preserves every product.
No code generation or external solver is trusted by the proofs below.
-/
namespace Fork.Seven

set_option maxHeartbeats 5000000
set_option maxRecDepth 4000

def signature (a b c d e : Int) : List Int :=
  [a+a*b+b*c+c*d+d*e, b+a*c+b*d+c*e, c+a*d+b*e, d+a*e, e]

def library : List (List Int) := [
    [-5,4,-3,2,-1],
    [-3,0,1,-2,1],
    [-3,0,3,-2,1],
    [-3,2,-1,0,1],
    [-1,-4,1,2,-1],
    [-1,-2,1,0,-1],
    [-1,-2,3,0,-1],
    [-1,0,-1,2,-1],
    [-1,0,1,-2,-1],
    [-1,2,-1,0,-1],
    [1,-4,-1,2,1],
    [1,-2,-3,0,1],
    [1,-2,-1,0,1],
    [1,0,-1,-2,1],
    [1,0,1,2,1],
    [1,2,1,0,1],
    [3,0,-3,-2,-1],
    [3,0,-1,-2,-1],
    [3,2,1,0,-1],
    [5,4,3,2,1]]

theorem complete (a b c d e : Int) (ha : a = -1 ∨ a = 1)
    (hb : b = -1 ∨ b = 1) (hc : c = -1 ∨ c = 1)
    (hd : d = -1 ∨ d = 1) (he : e = -1 ∨ e = 1) :
    signature a b c d e ∈ library := by
  rcases ha with rfl|rfl <;> rcases hb with rfl|rfl <;>
    rcases hc with rfl|rfl <;> rcases hd with rfl|rfl <;>
    rcases he with rfl|rfl <;> decide

def signedLags (x y : List Int) : List (Int × Int) :=
  let pairs := x.zip y
  pairs ++ pairs.map (fun t => (-t.1,-t.2))

def works (x y : List Int) : Bool :=
  let options := signedLags x y
  options.any (fun u => options.any
    (fun v => decide (2 ≤ u.1 + v.1 ∧ 2 ≤ u.2 + v.2)))

private theorem exhaustive :
    library.all (fun x => library.all (works x)) = true := by decide +kernel

theorem pair (x y : List Int) (hx : x ∈ library) (hy : y ∈ library) :
    ∃ u ∈ signedLags x y, ∃ v ∈ signedLags x y,
       2 ≤ u.1+v.1 ∧ 2 ≤ u.2+v.2 := by
  have ok := List.all_eq_true.mp (List.all_eq_true.mp exhaustive x hx) y hy
  unfold works at ok
  obtain ⟨u,hu,yes⟩ := List.any_eq_true.mp ok
  obtain ⟨v,hv,accept⟩ := List.any_eq_true.mp yes
  exact ⟨u,hu,v,hv,of_decide_eq_true accept⟩

/-- One edge with nonnegative magnitudes after its two signs are factored out. -/
theorem edge (a b : Rat) (lo : 0 ≤ a) (hi : a ≤ 1) (low : 0 ≤ b) (high : b ≤ 1) :
    0 ≤ 1-a*b ∧ 1-a*b ≤ (1-a^2)+(1-b^2) := by
  have aa := Rat.mul_le_mul_of_nonneg_left hi lo
  have bb := Rat.mul_le_mul_of_nonneg_left high low
  have ab := Rat.mul_le_mul_of_nonneg_left hi low
  by_cases ab' : a ≤ b
  · have := Rat.mul_le_mul_of_nonneg_left ab' lo
    grind
  · have := Rat.mul_le_mul_of_nonneg_left (show b ≤ a by grind) low
    grind

/-- Each entry loses at most twice the missing squared amplitude over
    one lag. Each signed product is bounded by the average of two squares. -/
theorem continuous (energy u v signedU signedV h : Rat)
    (h0 : 0 ≤ h) (e0 : 0 ≤ energy)
    (eu : u ≤ energy) (ev : v ≤ energy)
    (du : signedU-u ≤ 2*(6-energy)) (dv : signedV-v ≤ 2*(6-energy))
    (signs : 2 ≤ signedU+signedV) :
    0 ≤ h*energy - h*(u+v)/4 ∧
    2*(h*energy - h*(u+v)/4) ≤ 11*h := by
  have low := Rat.mul_le_mul_of_nonneg_left (show u+v ≤ 4*energy by grind) h0
  have hi := Rat.mul_le_mul_of_nonneg_left (show 4*energy-22 ≤ u+v by grind) h0
  have exactDiv := Rat.div_mul_cancel (a:=h*(u+v)) (b:=4) (by decide)
  grind

def left : List Rat := [1,1,16/17,0,16/17,-1,1]
def right : List Rat := [289/392,391/392,1,-19007/19159,-1,391/392,-289/392]
def correlation (x : List Rat) (k : Nat) : Rat :=
  ((x.zip (x.drop k)).map (fun t => t.1*t.2)).sum

def a : Rat := 25537548002/27010622405
def b : Rat := 46984611968/27010622405
def gain (k : Nat) : Rat := a*correlation left k + b*correlation right k
def bounded (x : Rat) : Bool :=
  decide (x = 0 ∨ (1/2 ≤ x ∧ x ≤ 1) ∨ (-1 ≤ x ∧ x ≤ -1/2))

theorem accepted : left.all bounded = true ∧ right.all bounded = true ∧
    0 ≤ a ∧ 0 ≤ b ∧ (a+b)*(139/125)<3 := by decide +kernel

theorem exact_lags :
    (List.range 7).map gain = [16,0,0,0,0,0,0] := by decide +kernel

end Fork.Seven
#print axioms Fork.Seven.complete
#print axioms Fork.Seven.pair
#print axioms Fork.Seven.edge
#print axioms Fork.Seven.continuous
#print axioms Fork.Seven.accepted
#print axioms Fork.Seven.exact_lags
