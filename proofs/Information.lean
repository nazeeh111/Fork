import Std
/-!
Fork's experiment-complexity kernel. No assumptions of finite model order,
attainability of a complete adversarial transcript, or a prior distribution.
A branch can condition on any reported value in the type R.
-/
namespace Fork

universe u v w

inductive Policy (A : Type u) (R : Type v) where
  | stop : Policy A R
  | ask (a : A) (next : R → Policy A R) : Policy A R

variable {A : Type u} {R : Type v} {W : Type w}
variable (price : A → Nat) (reports : W → A → R → Prop)
variable (opposes : W → W → Prop)

def fee : List A → Nat
  | [] => 0
  | a :: t => price a + fee t

def restrict (D : W → Prop) (a : A) (r : R) (x : W) : Prop :=
  D x ∧ reports x a r

/-- At each reachable prefix a request must be affordable and every possible
    continuation must settle the claim up to its declared indifference relation.
    An impossible history incurs no cost and imposes no further conditions. -/
def Certifies : Policy A R → (W → Prop) → Nat → Prop
  | .stop, D, _ => ∀ x y, D x → D y → ¬opposes x y
  | .ask a k, D, b =>
      (∃ x, D x) → price a ≤ b ∧ ∀ r, Certifies (k r) (restrict reports D a r) (b - price a)

/-- For each cheap batch there are two worlds that can follow the same script.
    The worlds may depend on the batch. The script itself may be impossible. -/
def Attack (z : A → R) (D : W → Prop) (b : Nat) : Prop :=
  ∀ s : List A, fee price s ≤ b →
    ∃ x y, D x ∧ D y ∧ opposes x y ∧
      ∀ a ∈ s, reports x a (z a) ∧ reports y a (z a)

/-- An adversarial script gives a lower bound for every adaptive policy. -/
theorem transcript_lower (p : Policy A R) (z : A → R) (D : W → Prop) (b : Nat)
    (h : Attack price reports opposes z D b) :
    ¬ Certifies price reports opposes p D b := by
  induction p generalizing D b with
  | stop =>
      intro ok
      obtain ⟨x,y,hx,hy,hxy,_⟩ := h [] (by simp [fee])
      exact ok x y hx hy hxy
  | ask a k ih =>
      intro ok
      obtain ⟨x,_,hx,_,_,_⟩ := h [] (by simp [fee])
      obtain ⟨ha,next⟩ := ok ⟨x,hx⟩
      apply ih (z a) (restrict reports D a (z a)) (b - price a) _ (next (z a))
      intro s cheap
      have afford : fee price (a::s) ≤ b := by
        simp only [fee]
        omega
      obtain ⟨y,v,hy,hv,conflict,along⟩ := h (a::s) afford
      obtain ⟨fy,fv⟩ := along a (by simp)
      exact ⟨y,v,⟨hy,fy⟩,⟨hv,fv⟩,conflict,fun j hj => along j (by simp [hj])⟩

def fixed : List A → Policy A R
  | [] => .stop
  | a::s => .ask a (fun _ => fixed s)

/-- For each opposing pair some test must exclude a shared reading. -/
def Separates (D : W → Prop) (s : List A) : Prop :=
  ∀ x y, D x → D y → opposes x y → ∃ a ∈ s, ∀ r, ¬(reports x a r ∧ reports y a r)

theorem batch_upper (s : List A) (D : W → Prop)
    (h : Separates reports opposes D s) :
    Certifies price reports opposes (fixed s) D (fee price s) := by
  induction s generalizing D with
  | nil =>
      intro x y hx hy hc
      obtain ⟨a,ha,_⟩ := h x y hx hy hc
      simp at ha
  | cons a s ih =>
      simp only [fixed,fee,Certifies]
      intro _
      refine ⟨by omega,?_⟩
      intro r
      have sub : price a + fee price s - price a = fee price s := by omega
      rw [sub]
      apply ih
      intro x y hx hy hc
      obtain ⟨j,hj,disjoint⟩ := h x y hx.1 hy.1 hc
      rcases List.mem_cons.mp hj with eq|mem
      · subst j
        exact False.elim (disjoint r ⟨hx.2,hy.2⟩)
      · exact ⟨j,mem,disjoint⟩

/-- A finite witness pack can certify optimality even against branching strategies.
    There is no discretization or enumeration of W. -/
theorem optimality (D : W → Prop) (s : List A) (z : A → R)
    (pack : List (W × W))
    (valid : ∀ t ∈ pack, D t.1 ∧ D t.2 ∧ opposes t.1 t.2)
    (cover : ∀ l : List A, fee price l < fee price s →
      ∃ t ∈ pack, ∀ a ∈ l, reports t.1 a (z a) ∧ reports t.2 a (z a))
    (upper : Separates reports opposes D s) :
    Certifies price reports opposes (fixed s) D (fee price s) ∧
    ∀ p b, Certifies price reports opposes p D b → fee price s ≤ b := by
  refine ⟨batch_upper price reports opposes s D upper,?_⟩
  intro p b ok
  apply Nat.le_of_not_lt
  intro h
  apply transcript_lower price reports opposes p z D b _ ok
  intro l affordable
  obtain ⟨t,member,along⟩ := cover l (Nat.lt_of_le_of_lt affordable h)
  obtain ⟨hx,hy,hxy⟩ := valid t member
  exact ⟨t.1,t.2,hx,hy,hxy,along⟩

end Fork

#print axioms Fork.transcript_lower
#print axioms Fork.batch_upper
#print axioms Fork.optimality
