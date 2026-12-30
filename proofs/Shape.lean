import Information
/-!
One adversarial pair for every menu of monotone point measurements.
World and time values are rational. A channel may have a discrete valid
alphabet, unequal error bounds and uncertain sampling time.
-/
namespace Fork.Shape

abbrev Curve := Rat → Rat

def cap (p : Rat) (d : Curve) : Curve :=
  fun t => if d t ≤ p then d t else p

def admissible (h : Rat → Prop) (l u : Curve) (d : Curve) : Prop :=
  d 0 = 0 ∧
  (∀ a b, 0 ≤ a → a ≤ b → d a ≤ d b) ∧
  (∀ a b w, 0 ≤ a → 0 ≤ b → 0 ≤ w → w ≤ 1 →
    (1-w)*d a + w*d b ≤ d ((1-w)*a + w*b)) ∧
  (∀ t, h t → l t ≤ d t ∧ d t ≤ u t)

variable {h : Rat → Prop} {l u : Curve} {p f n : Rat}

theorem cap_le (p : Rat) (d : Curve) (t : Rat) :
    cap p d t ≤ p ∧ cap p d t ≤ d t := by
  unfold cap
  split <;> grind

/-- A lower obstacle compatible with the passing cap stays satisfied.
    This closure fails for many fixed mechanistic model families. -/
theorem closed (hp : 0 ≤ p) (cover : ∀ t, h t → l t ≤ p)
    {d : Curve} (valid : admissible h l u d) :
    admissible h l u (cap p d) := by
  obtain ⟨zero,mono,conc,boxes⟩ := valid
  refine ⟨?_,?_,?_,?_⟩
  · simp [cap,zero,hp]
  · intro a b ha hab
    have := mono a b ha hab
    unfold cap
    split <;> split <;> grind
  · intro a b w ha hb hw hw1
    have h0 : 0 ≤ 1-w := by grind
    have dc := conc a b w ha hb hw hw1
    have pa := Rat.mul_le_mul_of_nonneg_left (cap_le p d a).1 h0
    have pb := Rat.mul_le_mul_of_nonneg_left (cap_le p d b).1 hw
    have da := Rat.mul_le_mul_of_nonneg_left (cap_le p d a).2 h0
    have db := Rat.mul_le_mul_of_nonneg_left (cap_le p d b).2 hw
    generalize hz : (1-w)*a+w*b = z at *
    by_cases cond : d z ≤ p
    · have hc : cap p d z = d z := by simp [cap,cond]
      grind
    · have hc : cap p d z = p := by simp [cap,cond]
      grind
  · intro t ht
    have := boxes t ht
    have := cover t ht
    unfold cap
    split <;> grind

structure Instrument (A : Type) where
  first : A → Rat
  last : A → Rat
  times : ∀ a, 0 ≤ first a ∧ first a ≤ last a
  low : A → Rat → Rat
  high : A → Rat → Rat
  ordered : ∀ a x, low a x ≤ high a x
  increasing : ∀ a x y, x ≤ y → low a x ≤ low a y ∧ high a x ≤ high a y
  alphabet : A → Rat → Prop
  possible : ∀ a x, alphabet a (low a x)

variable {A : Type} (m : Instrument A)

def readout (d : Curve) (a : A) (r : Rat) : Prop :=
  m.alphabet a r ∧ ∃ t, m.first a ≤ t ∧ t ≤ m.last a ∧
    m.low a (d t) ≤ r ∧ r ≤ m.high a (d t)

def conflict (p f n : Rat) (x y : Curve) : Prop := x n ≤ p ∧ f ≤ y n
def separates (p : Rat) (d : Curve) (a : A) : Prop :=
  m.high a p < m.low a (d (m.first a))

theorem overlap (d : Curve) (a : A) (cheap : ¬separates m p d a) :
    readout m (cap p d) a (m.low a (d (m.first a))) ∧
    readout m d a (m.low a (d (m.first a))) := by
  have low := (m.increasing a _ _ (cap_le p d (m.first a)).2).1
  have ok := m.ordered a (d (m.first a))
  refine ⟨⟨m.possible _ _, m.first a, by grind, (m.times a).2, low, ?_⟩,
          ⟨m.possible _ _, m.first a, by grind, (m.times a).2, by grind, ok⟩⟩
  unfold separates at cheap
  unfold cap
  split <;> grind

private theorem member_price (price : A → Nat) (s : List A) (a : A)
    (member : a ∈ s) : price a ≤ fee price s := by
  induction s with
  | nil => simp at member
  | cons t rest ih =>
    simp only [fee]
    rcases List.mem_cons.mp member with same | after
    · subst t
      omega
    · have := ih after
      omega

/-- Exact equivalence for any budget, including the absence of affordable
    instruments. A pointwise least failing response is a premise, proved by
    the majorant argument in the paper and checked by executable witnesses. -/
theorem one_read (price : A → Nat) (budget : Nat)
    (hp : 0 ≤ p) (cover : ∀ t, h t → l t ≤ p) (before : ∀ a, m.last a ≤ n)
    (d : Curve) (valid : admissible h l u d) (breach : f ≤ d n)
    (least : ∀ y, admissible h l u y → f ≤ y n → ∀ a, d (m.first a) ≤ y (m.first a)) :
    (∃ policy : Policy A Rat, Certifies price (readout m) (conflict p f n)
      policy (admissible h l u) budget) ↔
    (∃ a, price a ≤ budget ∧ separates m p d a) := by
  constructor
  · rintro ⟨policy,ok⟩
    apply Classical.byContradiction
    intro missing
    apply transcript_lower price (readout m) (conflict p f n)
      policy (fun a => m.low a (d (m.first a))) (admissible h l u) budget _ ok
    intro actions cost
    refine ⟨cap p d, d, closed hp cover valid, valid,
      ⟨(cap_le _ _ _).1, breach⟩, ?_⟩
    intro a member
    exact overlap m d a (fun yes =>
      missing ⟨a, Nat.le_trans (member_price price actions a member) cost, yes⟩)
  · rintro ⟨a,cost,sep⟩
    refine ⟨.ask a (fun _ => .stop), ?_⟩
    simp only [Certifies,restrict]
    intro _
    refine ⟨cost,?_⟩
    intro r x y hx hy oppose
    obtain ⟨hx,_,tx,h1,h2,_,hi⟩ := hx
    obtain ⟨hy,_,ty,h3,_,lo,_⟩ := hy
    have zero := (m.times a).1
    have xp := hx.2.1 tx n (by grind) (by have := before a; grind)
    have dy := least y hy oppose.2 a
    have yy := hy.2.1 _ _ zero h3
    have pc := oppose.1
    have good := (m.increasing a (x tx) p (by grind)).2
    have bad := (m.increasing a (d (m.first a)) (y ty) (by grind)).1
    unfold separates at sep
    grind

/-- The smaller of a feasible curve and any nonnegative nondecreasing
    affine function above the lower obstacles is still feasible. -/
def trim (b v : Rat) (d : Curve) : Curve :=
  fun t => if d t ≤ b+v*t then d t else b+v*t

private theorem below (b v : Rat) (d : Curve) (t : Rat) :
    trim b v d t ≤ b+v*t ∧ trim b v d t ≤ d t := by
  unfold trim
  split <;> grind

theorem trim_ok {d : Curve} {b v : Rat} (valid : admissible h l u d)
    (hb : 0 ≤ b) (hv : 0 ≤ v) (obstacle : ∀ t, h t → l t ≤ b+v*t) :
    admissible h l u (trim b v d) := by
  obtain ⟨zero,mono,conc,boxes⟩ := valid
  refine ⟨?_,?_,?_,?_⟩
  · unfold trim
    split <;> grind
  · intro x y hx hxy
    have a := mono x y hx hxy
    have b' := Rat.mul_le_mul_of_nonneg_left hxy hv
    unfold trim
    split <;> split <;> grind
  · intro x y w hx hy hw hw1
    have h0 : 0 ≤ 1-w := by grind
    have dc := conc x y w hx hy hw hw1
    have px := Rat.mul_le_mul_of_nonneg_left (below b v d x).1 h0
    have py := Rat.mul_le_mul_of_nonneg_left (below b v d y).1 hw
    have dx := Rat.mul_le_mul_of_nonneg_left (below b v d x).2 h0
    have dy := Rat.mul_le_mul_of_nonneg_left (below b v d y).2 hw
    generalize hz : (1-w)*x+w*y = z at *
    by_cases cond : d z ≤ b+v*z
    · have hc : trim b v d z = d z := by simp [trim,cond]
      grind
    · have hc : trim b v d z = b+v*z := by simp [trim,cond]
      have affine : b+v*z = (1-w)*(b+v*x)+w*(b+v*y) := by rw [←hz]; grind
      grind
  · intro t ht
    have a := boxes t ht
    have c := obstacle t ht
    unfold trim
    split <;> grind

private theorem mix {i t : Rat} (small : i < n) (first : i ≤ t) (last : t ≤ n) :
    ∃ w : Rat, 0 ≤ w ∧ w ≤ 1 ∧ t = (1-w)*i+w*n := by
  let w := (t-i)/(n-i)
  have cancel : w*(n-i)=t-i := Rat.div_mul_cancel (by grind)
  have pos : 0 < n-i := by grind
  have one : 0 ≤ w := by
    apply Classical.byContradiction
    intro h
    have neg : 0 < -w := by grind
    have := Rat.mul_pos neg pos
    grind
  have two : w ≤ 1 := by
    apply Classical.byContradiction
    intro h
    have large : 0 < w-1 := by grind
    have := Rat.mul_pos large pos
    grind
  exact ⟨w,one,two,by grind⟩

/-- Given any feasible failure, a chord touching one lower box supplies
    a least failing trajectory throughout the future. No prior, pilot count
    constraint, common precision or analog alphabet is assumed. -/
theorem tangent (price : A → Nat) (budget : Nat)
    (hp : 0 ≤ p) (cover : ∀ t, h t → l t ≤ p)
    (i b v : Rat) (hi : h i) (start : 0 ≤ i) (advance : i < n)
    (window : ∀ a, i ≤ m.first a ∧ m.last a ≤ n)
    (hb : 0 ≤ b) (hv : 0 ≤ v) (obstacle : ∀ t, h t → l t ≤ b+v*t)
    (touch : l i = b+v*i) (terminal : f = b+v*n)
    (d : Curve) (valid : admissible h l u d) (breach : f ≤ d n) :
    (∃ policy : Policy A Rat, Certifies price (readout m) (conflict p f n)
      policy (admissible h l u) budget) ↔
    (∃ a, price a ≤ budget ∧ m.high a p < m.low a (b+v*m.first a)) := by
  have minimal : ∀ y, admissible h l u y → f ≤ y n → ∀ a,
      b+v*m.first a ≤ y (m.first a) := by
    intro y hy high a
    obtain ⟨w,lo,up,eq⟩ := mix advance (window a).1
      (Rat.le_trans (m.times a).2 (window a).2)
    have curve := hy.2.2.1 i n w start (by grind) lo up
    rw [←eq] at curve
    have base := (hy.2.2.2 i hi).1
    rw [touch] at base
    have left := Rat.mul_le_mul_of_nonneg_left base (show 0 ≤ 1-w by grind)
    rw [terminal] at high
    have right := Rat.mul_le_mul_of_nonneg_left high lo
    have affine : b+v*m.first a = (1-w)*(b+v*i)+w*(b+v*n) := by rw [eq]; grind
    grind
  have least : ∀ y, admissible h l u y → f ≤ y n → ∀ a,
      trim b v d (m.first a) ≤ y (m.first a) :=
    fun y hy high a => Rat.le_trans (below _ _ _ _).1 (minimal y hy high a)
  have attains : f ≤ trim b v d n := by
    unfold trim
    split <;> grind
  have exactAt : ∀ a, trim b v d (m.first a) = b+v*m.first a := by
    intro a
    have := minimal d valid breach a
    unfold trim
    split <;> grind
  have result := one_read m price budget hp cover (fun a => (window a).2)
    (trim b v d) (trim_ok valid hb hv obstacle) attains least
  simpa only [separates,exactAt] using result

end Fork.Shape
#print axioms Fork.Shape.closed
#print axioms Fork.Shape.one_read
#print axioms Fork.Shape.trim_ok
#print axioms Fork.Shape.tangent
