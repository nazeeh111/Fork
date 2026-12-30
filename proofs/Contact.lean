import Information

/-!
The complete five-price statement, specialized to the drive contact.

Resistance and reactance use hundredths of a milliohm and the real response
is centered at 16.5 mOhm. The task is excess loss in hundredths of a mW.
The source already meets the real pilot if a correction between zero and r
can put its contact in [-40,40]. The common lead is measured separately.
Imaginary channels can have the same value in every constructed lower world,
so only real readings are needed in this reduced experiment.

This theorem concerns every rational allowance, world and possible test
answer in the specified coordinate model. The physical realization theorem
and the correspondence with the eight submitted tones are outside Lean.
-/
namespace Fork.Contact

inductive Test where
  | a | b | mid | spare | last
  deriving DecidableEq
open Test

def cost : Test → Nat
  | a => 7
  | b => 5
  | mid => 2
  | spare => 3
  | last => 1

def err : Test → Rat
  | a => 12
  | b => 12
  | mid => 8
  | spare => 10
  | last => 15

structure World where
  base : Rat
  level : Test → Rat

def admissible (r : Rat) (x : World) : Prop :=
  -1650 ≤ x.base ∧ x.base ≤ 550 ∧ -40-r ≤ x.base ∧ x.base ≤ 40 ∧
  ∀ t, x.base ≤ x.level t ∧ x.level t ≤ x.base+r

def report (x : World) (t : Test) (y : Rat) : Prop :=
  x.level t - err t ≤ y ∧ y ≤ x.level t + err t

def task (x : World) : Rat := 10+9*x.level a+4*x.level b

def conflict (x y : World) : Prop :=
  task x ≤ 0 ∧ 0 ≤ task y ∧ 400 < task y-task x

def Fits (r : Rat) (p : Policy Test Rat) (n : Nat) :=
  Certifies cost report conflict p (admissible r) n

def cheap (s : List Test) := fee cost s

theorem paid (t : Test) (s : List Test) (h : t ∈ s) : cost t ≤ cheap s := by
  unfold cheap
  induction s with
  | nil => simp at h
  | cons k s ih =>
    simp only [fee]
    rcases List.mem_cons.mp h with rfl | hs
    · omega
    · have := ih hs
      omega

theorem paidTwo (t u : Test) (s : List Test) (ne : t ≠ u)
    (h : t ∈ s) (j : u ∈ s) : cost t + cost u ≤ cheap s := by
  induction s with
  | nil => simp at h
  | cons k s ih =>
    change cost t + cost u ≤ cost k + cheap s
    rcases List.mem_cons.mp h with ht | ht
    · subst k
      have hu : u ∈ s := (List.mem_cons.mp j).resolve_left (Ne.symm ne)
      have := paid u s hu
      omega
    · rcases List.mem_cons.mp j with hu | hu
      · subst k
        have := paid t s ht
        omega
      · have := ih ht hu
        omega

def Breaks (r : Rat) (s : List Test) :=
  ∃ x y, admissible r x ∧ admissible r y ∧ conflict x y ∧
      ∀ t ∈ s, report x t 0 ∧ report y t 0

def shape (d u v : Rat) : Test → Rat
  | a => u
  | b => v
  | _ => d

theorem pair (r d u v : Rat) (s : List Test)
    (rp : 0 ≤ r) (hd : 0 ≤ d) (cap : d ≤ 40)
    (u₁ : d ≤ u) (u₂ : u ≤ d+r) (u₃ : u ≤ d+20)
    (v₁ : d ≤ v) (v₂ : v ≤ d+r) (v₃ : v ≤ d+20)
    (enough : 200 < 9*u+4*v)
    (seen : ∀ t ∈ s, shape d u v t ≤ err t) : Breaks r s := by
  let f := shape d u v
  let h := min r 20
  let left : World := ⟨-d-h, fun t => -(f t)⟩
  let right : World := ⟨d,f⟩
  have hf : ∀ t, d ≤ f t ∧ f t ≤ d+h := by
    intro t
    cases t <;> simp only [f,shape,h] <;> grind
  have hh : 0 ≤ h ∧ h ≤ r ∧ h ≤ 20 := by unfold h; grind
  refine ⟨left,right,?_,?_,?_,?_⟩
  · simp only [admissible,left]
    refine ⟨by grind,by grind,by grind,by grind,?_⟩
    intro t
    have := hf t
    grind
  · simp only [admissible,right]
    refine ⟨by grind,by grind,by grind,by grind,?_⟩
    intro t
    have := hf t
    grind
  · simp only [conflict,task,left,right,f,shape]
    grind
  · intro t ht
    have h1 := hf t
    have h2 : f t ≤ err t := seen t ht
    simp only [report,left,right]
    grind

def plan (r : Rat) : List Test :=
  if 13*r ≤ 5 then [last] else
  if 13*r ≤ 96 then [mid] else
  if r ≤ 11 then [a] else
  if r ≤ 15 then [a,mid] else [a,b]

theorem impossible_cheap (r : Rat) (hr : 0 ≤ r) (s : List Test)
    (h : cheap s < cheap (plan r)) : Breaks r s := by
  by_cases h₁ : 13*r ≤ 5
  · have hs : cheap s < 1 := by simpa [plan,h₁,cheap,fee,cost] using h
    apply pair r 16 16 16 s hr <;> try grind
    intro t ht
    have hp := paid t s ht
    cases t <;> simp only [cost] at hp <;> omega
  by_cases h₂ : 13*r ≤ 96
  · have hs : cheap s < 2 := by simpa [plan,h₁,h₂,cheap,fee,cost] using h
    apply pair r 15 (15+min r 20) (15+min r 20) s hr <;> try grind
    intro t ht
    have hp := paid t s ht
    cases t <;> simp only [cost,err,shape] at hp ⊢ <;> first | omega | decide
  by_cases h₃ : r ≤ 11
  · have hs : cheap s < 7 := by simpa [plan,h₁,h₂,h₃,cheap,fee,cost] using h
    by_cases hb : b ∈ s
    · apply pair r 12 (12+min r 20) 12 s hr <;> try grind
      intro t ht
      by_cases eq : t=b
      · subst t; exact Rat.le_refl
      have hp := paidTwo t b s eq ht hb
      cases t <;> simp only [cost,shape,err] at hp ⊢ <;> first | omega | decide
    · apply pair r 8 (8+min r 20) (8+min r 20) s hr <;> try grind
      intro t ht
      have hp := paid t s ht
      cases t <;> simp only [cost,shape,err] at hp ⊢ <;> grind
  have no_a : a ∉ s → Breaks r s := by
    intro ha
    apply pair r 8 (8+min r 20) 12 s hr <;> try grind
    intro t ht
    cases t <;> simp only [shape,err] <;> grind
  by_cases ha : a ∈ s
  · by_cases h₄ : r ≤ 15
    · have hs : cheap s < 9 := by simpa [plan,h₁,h₂,h₃,h₄,cheap,fee,cost] using h
      apply pair r 12 12 (12+min r 20) s hr <;> try grind
      intro t ht
      by_cases eq : t=a
      · subst t; exact Rat.le_refl
      have hp := paidTwo t a s eq ht ha
      cases t <;> simp only [cost,shape,err] at hp ⊢ <;> first | omega | decide
    · have hs : cheap s < 12 := by simpa [plan,h₁,h₂,h₃,h₄,cheap,fee,cost] using h
      have hb : b ∉ s := by
        intro hbs
        have hp := paidTwo a b s (by decide) ha hbs
        simp only [cost] at hp
        omega
      apply pair r 8 12 (8+min r 20) s hr <;> try grind
      intro t ht
      cases t <;> simp only [shape,err] <;> grind
  · exact no_a ha

theorem sufficient (r : Rat) : Separates report conflict (admissible r) (plan r) := by
  intro x y hx hy hc
  have xa := hx.2.2.2.2 a
  have xb := hx.2.2.2.2 b
  have ya := hy.2.2.2.2 a
  have yb := hy.2.2.2.2 b
  simp only [conflict,task] at hc
  unfold plan
  split
  · refine ⟨last,by simp,?_⟩
    intro z hp
    have xl := hx.2.2.2.2 last
    have yl := hy.2.2.2.2 last
    simp only [report,err] at hp
    grind
  split
  · refine ⟨mid,by simp,?_⟩
    intro z hp
    have xm := hx.2.2.2.2 mid
    have ym := hy.2.2.2.2 mid
    simp only [report,err] at hp
    grind
  split
  · refine ⟨a,by simp,?_⟩
    intro z hp
    simp only [report,err] at hp
    grind
  by_cases first : ∀ z, ¬(report x a z ∧ report y a z)
  · exact ⟨a, by split <;> simp, first⟩
  have ha : ∃ z, report x a z ∧ report y a z := by grind
  obtain ⟨w,hw⟩ := ha
  simp only [report,err] at hw
  split
  · refine ⟨mid,by simp,?_⟩
    intro z hp
    have xm := hx.2.2.2.2 mid
    have ym := hy.2.2.2.2 mid
    simp only [report,err] at hp
    grind
  · refine ⟨b,by simp,?_⟩
    intro z hp
    simp only [report,err] at hp
    grind

/-- The five-level curve is achievable and no deterministic adaptive procedure
    can guarantee the requested width for less on this coordinate model. -/
theorem minimum_cost (r : Rat) (hr : 0 ≤ r) :
    Fits r (fixed (plan r)) (cheap (plan r)) ∧
    ∀ p n, Fits r p n → cheap (plan r) ≤ n := by
  refine ⟨batch_upper cost report conflict (plan r) (admissible r) (sufficient r),?_⟩
  intro p n hp
  apply Nat.le_of_not_lt
  intro low
  apply transcript_lower cost report conflict p (fun _ => 0) (admissible r) n _ hp
  intro s affordable
  exact impossible_cheap r hr s (Nat.lt_of_le_of_lt affordable low)

end Fork.Contact
#print axioms Fork.Contact.minimum_cost
