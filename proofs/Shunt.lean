import Std

/-!
A certificate for every source impedance with real part at least d.
x and y are total source resistance and reactance, r and t those of a
parallel shunt. k is the permitted impedance magnitude. All coordinates
use a common unit. Only the rational algebra of the half-plane criterion
is formalized here. The interpolation proof is separate.
-/
namespace Fork.Shunt

theorem square (x : Rat) : 0 ≤ x^2 := by
  by_cases h : 0 ≤ x
  · have hp := Rat.mul_nonneg h h
    have hx : x^2 = x*x := by grind
    grind
  · have h' : 0 ≤ -x := by grind
    have hp := Rat.mul_nonneg h' h'
    have hx : x^2 = -x * -x := by grind
    grind

theorem monotone_square (x y : Rat) (hx : 0 ≤ x) (h : x ≤ y) : x^2 ≤ y^2 := by
  have h1 := Rat.mul_le_mul_of_nonneg_right h hx
  have h2 := Rat.mul_le_mul_of_nonneg_left h (Rat.le_trans hx h)
  have ex : x^2 = x * x := by grind
  have ey : y^2 = y * y := by grind
  grind

theorem square_reflect (x y : Rat) (hx : 0 ≤ x) (h : y^2 ≤ x^2) : y ≤ x := by
  by_cases hh : y ≤ x
  · exact hh
  have ha : 0 < y - x := by grind
  have hb : 0 < y + x := by grind
  have hp := Rat.mul_pos ha hb
  have he : (y-x)*(y+x) = y^2 - x^2 := by grind
  grind

def gap (x y r t k : Rat) :=
  k^2 * ((x+r)^2 + (y+t)^2) - (r^2+t^2) * (x^2+y^2)

def limit (d r t k : Rat) :=
  (k+d)*(r^2+t^2) ≤ k^2*(r+d)

def safe (d r t k : Rat) :=
  ∀ x y : Rat, d ≤ x → 0 ≤ gap x y r t k

theorem identity (x y r t k : Rat) :
    let s := r^2+t^2
    let a := k^2-s
    a * gap x y r t k =
    (a*y + k^2*t)^2 + (a*x + k^2*r)^2 - (k*s)^2 := by
  simp only [gap]
  grind

theorem offset (d r t k : Rat) :
    limit d r t k ↔ k*(r^2+t^2) ≤ (k^2-(r^2+t^2))*d + k^2*r := by
  unfold limit
  have h : (k+d)*(r^2+t^2)-k^2*(r+d) =
      k*(r^2+t^2)-((k^2-(r^2+t^2))*d+k^2*r) := by grind
  grind

theorem criterion_of_concave (d r t k : Rat) (hd : 0 ≤ d) (hr : 0 < r)
    (hk : 0 < k) (ha : 0 < k^2-(r^2+t^2)) :
    safe d r t k ↔ limit d r t k := by
  let s := r^2+t^2
  let a := k^2-s
  have ap : 0 < a := ha
  have ap' := Rat.le_of_lt ap
  have hp := Rat.mul_nonneg (square k) (Rat.le_of_lt hr)
  have hs : 0 ≤ s := by
    have := square r
    have := square t
    unfold s
    grind
  rw [offset]
  constructor
  · intro hall
    let y := -(k^2*t) / a
    have hz : a*y + k^2*t = 0 := by
      have hm : y*a = -(k^2*t) := Rat.div_mul_cancel (by grind)
      have he : a*y = y*a := by grind
      grind
    have hi : a * gap d y r t k =
        (a*y + k^2*t)^2 + (a*d + k^2*r)^2 - (k*s)^2 := identity d y r t k
    rw [hz] at hi
    have hsq := Rat.mul_nonneg ap' (hall d y Rat.le_refl)
    have hp' := Rat.mul_nonneg ap' hd
    have hzero : (0:Rat)^2 = 0 := by decide
    exact square_reflect (a*d+k^2*r) (k*s) (by grind) (by grind)
  · intro h x y hx
    have h1 := Rat.mul_le_mul_of_nonneg_left hx ap'
    have h2 : k*s ≤ a*d+k^2*r := h
    have h3 := monotone_square (k*s) (a*x+k^2*r)
      (Rat.mul_nonneg (Rat.le_of_lt hk) hs) (by grind)
    have h4 := square (a*y+k^2*t)
    have hi : a * gap x y r t k =
        (a*y + k^2*t)^2 + (a*x + k^2*r)^2 - (k*s)^2 := identity x y r t k
    apply Rat.le_of_mul_le_mul_left _ ap
    have hz : a * 0 = 0 := by grind
    grind


theorem strict_square (x : Rat) (hx : x ≠ 0) : 0 < x^2 := by
  by_cases p : 0 < x
  · have h := Rat.mul_pos p p
    have e : x^2 = x*x := by grind
    grind
  · have n : 0 < -x := by grind
    have h := Rat.mul_pos n n
    have e : x^2 = -x * -x := by grind
    grind

theorem limit_strict (d r t k : Rat) (hd : 0 ≤ d) (hr : 0 < r)
    (ht : t ≠ 0) (hk : 0 < k) (ok : limit d r t k) :
    0 < k^2 - (r^2+t^2) := by
  by_cases h : 0 < k^2 - (r^2+t^2)
  · exact h
  let s := r^2+t^2
  have hn : k^2 - s ≤ 0 := by unfold s; grind
  have h1 := Rat.mul_le_mul_of_nonneg_right hn hd
  have h2 : k*s ≤ (k^2-s)*d + k^2*r := (offset d r t k).mp ok
  have he : k^2*r = k*(k*r) := by grind
  have hz : (0:Rat)*d = 0 := by grind
  have h3 : s ≤ k*r := Rat.le_of_mul_le_mul_left (by grind) hk
  have he' : k^2 = k*k := by grind
  have h4 : k ≤ r := Rat.le_of_mul_le_mul_left (by grind) hk
  have h5 := Rat.mul_le_mul_of_nonneg_right h4 (Rat.le_of_lt hr)
  have e : r^2 = r*r := by grind
  have tpos := strict_square t ht
  have eq : s = r^2+t^2 := rfl
  grind

theorem safe_strict (d r t k : Rat) (ht : t ≠ 0) (hk : 0 < k)
    (ok : safe d r t k) : 0 < k^2-(r^2+t^2) := by
  by_cases h : 0 < k^2 - (r^2+t^2)
  · exact h
  let s := r^2+t^2
  let y := -(2*d*r+s+1)/(2*t)
  have h0 : (2:Rat)*t ≠ 0 := by grind
  have hy : y*(2*t) = -(2*d*r+s+1) := Rat.div_mul_cancel h0
  have hv : (d+r)^2+(y+t)^2 =
      d^2+y^2+y*(2*t)+(2*d*r+s) := by unfold s; grind
  have hw : (d+r)^2+(y+t)^2 = d^2+y^2-1 := by grind
  have he : gap d y r t k = -(s-k^2)*(d^2+y^2) - k^2 := by
    unfold gap
    rw [hw]
    unfold s
    grind
  have hp : 0 ≤ s-k^2 := by unfold s; grind
  have hp' : 0 ≤ d^2+y^2 := by
    have := square d
    have := square y
    grind
  have hn := Rat.mul_nonneg hp hp'
  have hh : -(s-k^2)*(d^2+y^2) = -((s-k^2)*(d^2+y^2)) := by grind
  have contradiction := ok d y Rat.le_refl
  have kpos := strict_square k (by grind)
  grind

/-- Exact one-tone robust shunt criterion for nonzero reactance. -/
theorem criterion (d r t k : Rat) (hd : 0 ≤ d) (hr : 0 < r)
    (ht : t ≠ 0) (hk : 0 < k) : safe d r t k ↔ limit d r t k := by
  constructor
  · intro h
    exact (criterion_of_concave d r t k hd hr hk (safe_strict d r t k ht hk h)).mp h
  · intro h
    exact (criterion_of_concave d r t k hd hr hk (limit_strict d r t k hd hr ht hk h)).mpr h

def quad (a b c z : Rat) := a*z^2 - b*z + c

theorem interpolate (a b c l x u : Rat) (ha : 0 ≤ a)
    (hl : l ≤ x) (hu : x ≤ u)
    (pl : quad a b c l ≤ 0) (pu : quad a b c u ≤ 0) :
    quad a b c x ≤ 0 := by
  by_cases e : l = u
  · have h : x = l := by grind
    rw [h]
    exact pl
  have hd : 0 < u-l := by grind
  have hp : 0 ≤ x-l := by grind
  have hq : 0 ≤ u-x := by grind
  have ep := Rat.mul_le_mul_of_nonneg_left pu hp
  have eq := Rat.mul_le_mul_of_nonneg_left pl hq
  have h1 : (x-l)*0 = 0 := by grind
  have h2 : (u-x)*0 = 0 := by grind
  have hr := Rat.mul_nonneg (Rat.mul_nonneg ha hp) (Rat.mul_nonneg hq (Rat.le_of_lt hd))
  have hi : (u-l)*quad a b c x + a*(x-l)*((u-x)*(u-l)) =
      (x-l)*quad a b c u + (u-x)*quad a b c l := by
    unfold quad
    grind
  apply Rat.le_of_mul_le_mul_left _ hd
  have h0 : (u-l)*0 = 0 := by grind
  grind

theorem poly_limit (d r t k : Rat) :
    limit d r t k ↔ quad (k+d) (k^2) ((k+d)*t^2 - k^2*d) r ≤ 0 := by
  unfold limit quad
  have he : (k+d)*(r^2+t^2)-k^2*(r+d) =
      (k+d)*r^2-k^2*r+((k+d)*t^2-k^2*d) := by grind
  grind

/-- Two resistance endpoints at the largest absolute reactance suffice. -/
theorem box_safe (d l r u t m k : Rat)
    (hd : 0 ≤ d) (hl : 0 < l) (hk : 0 < k)
    (ht : t ≠ 0) (htm : t^2 ≤ m^2) (lr : l ≤ r) (ru : r ≤ u)
    (lo : limit d l m k) (hi : limit d u m k) : safe d r t k := by
  apply (criterion d r t k hd (by grind) ht hk).mpr
  have a : 0 ≤ k+d := by grind
  have h := interpolate (k+d) (k^2) ((k+d)*m^2-k^2*d) l r u a lr ru
    ((poly_limit d l m k).mp lo) ((poly_limit d u m k).mp hi)
  have e := Rat.mul_le_mul_of_nonneg_left htm a
  apply (poly_limit d r t k).mpr
  unfold quad at *
  grind

end Fork.Shunt

#print axioms Fork.Shunt.criterion
#print axioms Fork.Shunt.box_safe
