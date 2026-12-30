import Std
/-!
The coordinate identities behind the experiment price frontier. Noise radii
are represented here by full diameters, to avoid all rounding and halving.
The common script is the nominal center. We use twice every value on the
two constructive witnesses. The upper bound uses ordinary unscaled values.
-/
namespace Fork.Frontier

structure Task where
  weight : Rat
  diameter : Rat
  charge : Rat
  sign : 0 ≤ weight
  bound : 0 ≤ diameter

def width (rho c e : Rat) := min e (c+2*rho)

/-- A paid observation of *any* real terminal resistance bounds the shared
    resistance variation. The same argument applies to an initial slab. -/
theorem shared (r s h k rho e : Rat)
    (lo : 0 ≤ k) (hi : h ≤ rho) (same : (s+k)-(r+h) ≤ e) :
    s-r ≤ e+rho := by grind

theorem upper (r s h k rho c e : Rat)
    (lo : 0 ≤ h) (hi : k ≤ rho) (base : s-r ≤ c+rho)
    (reported : (s+k)-(r+h) ≤ e) :
    (s+k)-(r+h) ≤ width rho c e := by
  unfold width
  grind

/-- Additive corrections with a common resistance and common response center.
    Putting e=c+2*rho gives the unmeasured case. -/
theorem sharp (rho c e center : Rat) (radius : 0 ≤ rho) (cap : 0 ≤ c)
    (cheapest : c ≤ e) :
    let w := width rho c e
    let left := 2*center-2*rho-c
    let right := 2*center+c
    let u := 2*rho+c-w
    let v := w-c
    0 ≤ u ∧ u ≤ 2*rho ∧ 0 ≤ v ∧ v ≤ 2*rho ∧
    left+u = 2*center-w ∧ right+v = 2*center+w ∧
    -e ≤ left+u-2*center ∧ left+u-2*center ≤ e ∧
    -e ≤ right+v-2*center ∧ right+v-2*center ≤ e ∧
    (right+v)-(left+u) = 2*w := by
  unfold width
  grind

def total (f : Task → Rat) : List Task → Rat
  | [] => 0
  | t::s => t.weight * f t + total f s

theorem aggregate (rho c : Rat) (tasks : List Task)
    (point : ∀ t ∈ tasks, t.charge ≤ width rho c t.diameter) :
    total (fun t => t.charge) tasks ≤ total (fun t => width rho c t.diameter) tasks := by
  induction tasks with
  | nil => simp [total]
  | cons t s ih =>
    have first := Rat.mul_le_mul_of_nonneg_left (point t (by simp)) t.sign
    have rest := ih (fun v hv => point v (by simp [hv]))
    simp only [total]
    grind

theorem crossing (low high center threshold w tol : Rat)
    (gap : high-low=w) (mid : low+high=2*center)
    (near1 : 2*(center-threshold) ≤ tol) (near2 : 2*(threshold-center) ≤ tol)
    (material : tol < w) : low < threshold ∧ threshold < high := by grind

end Fork.Frontier
#print axioms Fork.Frontier.shared
#print axioms Fork.Frontier.upper
#print axioms Fork.Frontier.sharp
#print axioms Fork.Frontier.aggregate
#print axioms Fork.Frontier.crossing
