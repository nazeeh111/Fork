import Information

/-!
Worst-case cost with a reference class that must be served. The object
at a leaf can be any design in X. Soundness is required for every world.
The deterministic script and the action-by-action geometric obligations
are separate from the policy reasoning. No finite type of worlds is used.
-/
namespace Fork.Reset
universe u v w z

variable {A : Type u} {R : Type v} {W : Type w} {X : Type z}
variable (price : A → Nat) (reports : W → A → R → Prop)
variable (refClass : W → Prop) (safe : W → X → Prop)

def CanStop (D : W → Prop) : Prop :=
  (∃ w, D w ∧ refClass w) → ∃ x, ∀ w, D w → safe w x

def Valid : Policy A R → (W → Prop) → Nat → Nat → Prop
  | .stop, D, _, _ => CanStop refClass safe D
  | .ask a k, D, b, n =>
    (∃ w, D w) → price a ≤ b ∧ 1 ≤ n ∧
      ∀ r, Valid (k r) (restrict reports D a r) (b-price a) (n-1)

/-- Follow one realizable reference script through an arbitrary adaptive
    policy. All survivors at its leaf must admit a SINGLE common design. -/
theorem common_branch (p : Policy A R) (script : A → R) (ref : W)
    (href : refClass ref) (member : ∀ a, reports ref a (script a))
    (D : W → Prop) (b n : Nat) (present : D ref)
    (ok : Valid price reports refClass safe p D b n) :
    ∃ l : List A, fee price l ≤ b ∧ l.length ≤ n ∧
       ∃ x, ∀ w, D w → (∀ a ∈ l, reports w a (script a)) → safe w x := by
  induction p generalizing D b n with
  | stop =>
    obtain ⟨x,usable⟩ := ok ⟨ref,present,href⟩
    exact ⟨[],by simp [fee],by simp,x,fun w hw _ => usable w hw⟩
  | ask a k ih =>
    obtain ⟨afford,count,next⟩ := ok ⟨ref,present⟩
    obtain ⟨l,hb,hn,x,usable⟩ := ih (script a) (restrict reports D a (script a))
       (b-price a) (n-1) ⟨present,member a⟩ (next (script a))
    refine ⟨a::l,?_,?_,x,?_⟩
    · simp only [fee]
      omega
    · simp only [List.length_cons]
      omega
    · intro w hw along
      exact usable w ⟨hw,along a (by simp)⟩ (fun j hj => along j (by simp [hj]))

/-- If every design on this special branch provides a usable fixed
    batch, adaptivity has no worst-case price advantage for this class.
    The fixed batch may choose a different design after each report. -/
theorem collapse (script : A → R) (ref : W)
    (href : refClass ref) (member : ∀ a, reports ref a (script a))
    (D : W → Prop) (present : D ref) (b n : Nat)
    (transfer : ∀ l : List A, (∃ x, ∀ w, D w →
        (∀ a ∈ l, reports w a (script a)) → safe w x) →
        Valid price reports refClass safe (fixed l) D (fee price l) l.length) :
    (∃ p, Valid price reports refClass safe p D b n) →
    ∃ l : List A, fee price l ≤ b ∧ l.length ≤ n ∧
       Valid price reports refClass safe (fixed l) D (fee price l) l.length := by
  rintro ⟨p,ok⟩
  obtain ⟨l,hb,hn,witness⟩ := common_branch price reports refClass safe p script
                             ref href member D b n present ok
  exact ⟨l,hb,hn,transfer l witness⟩

/-- Two deliveries that could have the same meter reading differ by
    at most twice the tighter of readback and delivery radii. -/
theorem discrepancy {a d r e t s : Rat}
    (x : a-d ≤ s) (y : t ≤ a+d)
    (u : r-e ≤ s) (v : t ≤ r+e) :
    t ≤ s + 2 * (if d ≤ e then d else e) := by
  split <;> grind

/-- Transfer the report from a reference world to a convex cap at b,
    the minimum delivered current. x and y are the two endpoint drops.
    h is the maximum simultaneous first gain. -/
theorem transfer_cap {w k s t b h d e x y g : Rat}
    (nonnegative : 0 ≤ h) (margin : 0 ≤ h*d+2*e)
    (left : 0 ≤ 1-w) (right : 0 ≤ w) (inside : b=(1-w)*k+w*s)
    (first : x ≤ h*k) (report : y ≤ h*t + 2*e) (near : t ≤ s+d)
    (convex : g ≤ (1-w)*x+w*y) :
    g ≤ h*b + (h*d+2*e) := by
  have gain := Rat.mul_le_mul_of_nonneg_left near nonnegative
  have upper : y ≤ h*s + (h*d+2*e) := by grind
  have f := Rat.mul_le_mul_of_nonneg_left first left
  have j := Rat.mul_le_mul_of_nonneg_left upper right
  have correction := Rat.mul_le_mul_of_nonneg_right
                      (show w ≤ 1 by grind) margin
  have identity : (1-w)*(h*k)+w*(h*s+(h*d+2*e)) = h*b+w*(h*d+2*e) := by
    rw [inside]
    grind
  grind

/-- A loose voltage cap need not be tight at the lowest delivery.
    Intermediate response values give a compatible second delivery.
    The intermediate value assumption is only required on this interval. -/
theorem shared_return (f : Rat → Rat) {a d r e h : Rat}
    (gap : 0 ≤ d) (width : d ≤ 2*r) (error : 0 ≤ e)
    (low : f a ≤ h*(a+d)+2*e)
    (high : h*(a+d) ≤ f (a+d))
    (hit : ∀ z, f a ≤ z → z ≤ f (a+d) → ∃ x, (a≤x ∧ x≤a+d) ∧ f x=z) :
    ∃ x, (a ≤ x ∧ x ≤ a+d) ∧
      (a+d/2-r ≤ x ∧ x ≤ a+d/2+r) ∧
      (h*(a+d)+e-e ≤ f x ∧ f x ≤ h*(a+d)+e+e) := by
  by_cases smaller : f a ≤ h*(a+d)
  · obtain ⟨x,box,eq⟩ := hit _ smaller high
    exact ⟨x,by grind⟩
  · exact ⟨a,by grind⟩

#print axioms common_branch
#print axioms collapse
#print axioms discrepancy
#print axioms transfer_cap
#print axioms shared_return
end Fork.Reset
