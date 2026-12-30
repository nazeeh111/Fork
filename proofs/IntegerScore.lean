import Std

/-!
Two voltage codes suffice for this pulse. All rational positive networks
of arbitrary finite length are covered. Bernstein decompositions on the
two halves of [0,1] prove a degree-15 global bound. Two further inequalities
follow from monotonicity of the geometric increments. Independent rounding
cuts exploit the integer sensor alphabet before classification.
-/


namespace Fork.IntegerScore

set_option maxHeartbeats 3000000

def h (x : Rat) : Nat → Rat
  | 0 => 0
  | n+1 => 1 + x*h x n

private def bern (x y : Rat) : List Nat → Rat
  | [] => 0
  | a::s => (a:Rat) * y ^ s.length + x * bern x y s

private theorem nonneg (x y : Rat) (s : List Nat)
    (hx : 0 ≤ x) (hy : 0 ≤ y) : 0 ≤ bern x y s := by
  induction s with
  | nil => simp [bern]
  | cons a s ih =>
    have ha : 0 ≤ (a:Rat) := by grind
    exact Rat.add_nonneg (Rat.mul_nonneg ha (Rat.pow_nonneg hy)) (Rat.mul_nonneg hx ih)

private def left : List Nat := [3751, 98779, 1196641, 8816999, 44004841, 156731255, 408549065, 785554615, 1106332745, 1113829815, 761885257, 318670263, 62073417, 226743, 19017]
private def right : List Nat := [19017, 39495, 60856305, 415446975, 1307545405, 2510260819, 3277738805, 3070599675, 2119375995, 1087816565, 412881843, 113251725, 21356935, 2491565, 136265]

private def gap (x : Rat) : Rat :=
  13751 * h x 16 - 3751 - 10000 * (2 * h x 5 - h x 2)

private theorem low_id (x : Rat) :
    gap x = x * bern x (1-2*x) left := by
  simp only [gap,h,left,bern,List.length_cons,List.length_nil]
  grind

private theorem high_id (x : Rat) :
    gap x = x * bern (2*x-1) (1-x) right := by
  simp only [gap,h,right,bern,List.length_cons,List.length_nil]
  grind

theorem pass_pole (x : Rat) (l : 0 ≤ x) (u : x ≤ 1) :
    10000 * (2*h x 5 - h x 2) ≤ 13751 * h x 16 - 3751 := by
  have goal : 0 ≤ gap x := by
    by_cases cond : 2*x ≤ 1
    · rw [low_id]
      exact Rat.mul_nonneg l (nonneg _ _ _ l (by grind))
    · rw [high_id]
      exact Rat.mul_nonneg l (nonneg _ _ _ (by grind) (by grind))
  unfold gap at goal
  grind


private def firstSlope : List Nat := [0,11,22,33,44,40,36,32,28,24,20,16,12,8,4]
private def secondSlope : List Nat := [0,0,11,22,33,30,27,24,21,18,15,12,9,6,3]

theorem fail_pole (x : Rat) (l : 0 ≤ x) (u : x ≤ 1) :
    11 * h x 1 + 4 * h x 16 ≤ 15 * h x 5 ∧
    11 * h x 2 + 3 * h x 16 ≤ 14 * h x 5 := by
  have fst : 15*h x 5 - 11*h x 1 - 4*h x 16 =
      (1-x)*bern x 1 firstSlope := by
    simp only [h,firstSlope,bern,List.length_cons,List.length_nil]
    grind
  have snd : 14*h x 5 - 11*h x 2 - 3*h x 16 =
      (1-x)*bern x 1 secondSlope := by
    simp only [h,secondSlope,bern,List.length_cons,List.length_nil]
    grind
  have t : 0 ≤ 1-x := by grind
  have a := Rat.mul_nonneg t (nonneg x 1 firstSlope l (by decide))
  have b := Rat.mul_nonneg t (nonneg x 1 secondSlope l (by decide))
  grind

abbrev Network := List (Rat × Rat)

def sane : Network → Prop
  | [] => True
  | (x,w)::tail => 0 ≤ x ∧ x ≤ 1 ∧ 0 ≤ w ∧ sane tail

def D (n : Nat) : Network → Rat
  | [] => 0
  | (x,w)::tail => w * h x n + D n tail

theorem support (m : Network) (ok : sane m) :
    10000 * (2*D 5 m - D 2 m) ≤ 13751*D 16 m - 3751*D 1 m ∧
    11*D 1 m + 4*D 16 m ≤ 15*D 5 m ∧
    11*D 2 m + 3*D 16 m ≤ 14*D 5 m := by
  induction m with
  | nil => simp only [D]; grind
  | cons a s ih =>
    obtain ⟨x,w⟩ := a
    obtain ⟨hl,hu,hw,rest⟩ := ok
    obtain ⟨p,q,r⟩ := ih rest
    obtain ⟨u,v⟩ := fail_pole x hl hu
    have t := Rat.mul_le_mul_of_nonneg_left (pass_pole x hl hu) hw
    have t1 := Rat.mul_le_mul_of_nonneg_left u hw
    have t2 := Rat.mul_le_mul_of_nonneg_left v hw
    have e : h x 1 = 1 := by simp only [h]; grind
    simp only [D,e] at t1 ⊢
    grind

/-- Drops use 0.01 mV. The two integer readings use 1 mV. -/
def accepts (m : Network) (a b : Int) : Prop :=
  sane m ∧ 67199 ≤ D 1 m ∧ D 1 m ≤ 68199 ∧
  -550 ≤ 100*(a:Rat) + D 2 m - 402957 ∧
  100*(a:Rat) + D 2 m - 402957 ≤ 550 ∧
  -550 ≤ 100*(b:Rat) + D 5 m - 402957 ∧
  100*(b:Rat) + D 5 m - 402957 ≤ 550

theorem discriminate (m : Network) (a b : Int) (fit : accepts m a b) :
    (D 16 m ≤ 73457 → 3256 ≤ 2*b-a) ∧
    (92457 ≤ D 16 m → 2*b-a ≤ 3255) := by
  obtain ⟨ok,low,high,alim,ahi,blim,bhi⟩ := fit
  obtain ⟨p,q,r⟩ := support m ok
  constructor
  · intro late
    have excess : (3255 : Int) < 2*b-a := by
      apply Rat.intCast_lt_intCast.mp
      rw [Rat.intCast_sub, Rat.intCast_mul]
      grind
    omega
  · intro late
    have cap : b < 3296 := by
      apply Rat.intCast_lt_intCast.mp
      grind
    have dual : 14*b-11*a < 9453 := by
      apply Rat.intCast_lt_intCast.mp
      rw [Rat.intCast_sub, Rat.intCast_mul, Rat.intCast_mul]
      grind
    omega

/-- Concrete counterexamples to every strictly smaller score on these samples.
    The weights include an instantaneous component and one retained mode. -/
private def light1 : Network := [(0,60990),(1/2,6210)]
private def light2 : Network := [(0,624251/10),(709/1250,4774)]
private def heavy : Network := [(0,65557),(1,1683)]

set_option maxRecDepth 5000 in
theorem witnesses :
    (accepts light1 3332 3294 ∧ D 16 light1 ≤ 73457) ∧
    (accepts light2 3336 3296 ∧ D 16 light2 ≤ 73457) ∧
    (accepts heavy 3335 3295 ∧ 92457 ≤ D 16 heavy) := by
  unfold accepts light1 light2 heavy
  simp only [sane,D]
  decide +kernel

def Separates (i j threshold : Int) : Prop :=
  ∀ m a b, accepts m a b →
    (D 16 m ≤ 73457 → threshold ≤ i*a+j*b) ∧
    (92457 ≤ D 16 m → i*a+j*b < threshold)

theorem exact_minimum :
    Separates (-1) 2 3256 ∧
    ∀ i j t, Separates i j t → i ≤ -1 ∧ 2 ≤ j ∧
     (j-i ≤ 3 → i = -1 ∧ j = 2 ∧ t = 3256) := by
  constructor
  · intro m a b h
    have yes := discriminate m a b h
    constructor
    · intro h1
      have le := yes.1 h1
      omega
    · intro h2
      have le := yes.2 h2
      omega
  · intro i j t good
    obtain ⟨⟨a,pa⟩,⟨b,pb⟩,⟨d,fd⟩⟩ := witnesses
    have ha := (good light1 3332 3294 a).1 pa
    have hb := (good light2 3336 3296 b).1 pb
    have hd := (good heavy 3335 3295 d).2 fd
    omega

end Fork.IntegerScore

#print axioms Fork.IntegerScore.pass_pole
#print axioms Fork.IntegerScore.fail_pole
#print axioms Fork.IntegerScore.discriminate
#print axioms Fork.IntegerScore.witnesses
#print axioms Fork.IntegerScore.exact_minimum
