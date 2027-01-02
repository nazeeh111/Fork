import Std

/-!
Number the sites of a nonempty chain from 0 through last. Cut c deletes
the undirected link between c - 1 and c. Fix one target i and one panel.
A source is a site whose baseline bound or purchased reading suffices
for i on the intact chain. The model here takes as input that a source
still suffices precisely when connected to i, and that no other source
can help. The numerical derivation of sources is separate.
-/
namespace Fork.Bridge.Cuts

variable {last i j k : Nat} {cuts : List Nat}

/-- A path may traverse intact neighbor links in either direction. -/
inductive Path (last : Nat) (cuts : List Nat) : Nat → Nat → Prop where
  | stay {u} : u ≤ last → Path last cuts u u
  | link {u} : u + 1 ≤ last → u + 1 ∉ cuts → Path last cuts u (u + 1)
  | symm {u v} : Path last cuts u v → Path last cuts v u
  | trans {u v w} : Path last cuts u v → Path last cuts v w → Path last cuts u w

def SameSide (cuts : List Nat) (i j : Nat) : Prop :=
  ∀ c ∈ cuts, c ≤ i ↔ c ≤ j

theorem path_up (order : i ≤ j) (bound : j ≤ last) (same : SameSide cuts i j) :
    Path last cuts i j := by
  induction j with
  | zero =>
    have zero : i = 0 := by omega
    subst i
    exact .stay bound
  | succ j ih =>
    by_cases done : i = j + 1
    · subst i
      exact .stay bound
    · have earlier : SameSide cuts i j := by
        intro c h
        have := same c h
        omega
      have intact : j + 1 ∉ cuts := by
        intro h
        have := same _ h
        omega
      exact .trans (ih (by omega) (by omega) earlier) (.link bound intact)

theorem path_iff (hi : i ≤ last) (hj : j ≤ last) :
    Path last cuts i j ↔ SameSide cuts i j := by
  constructor
  · intro p
    clear hi hj
    induction p with
    | stay => exact fun _ _ => Iff.rfl
    | @link u _ intact =>
      intro c h
      have ne : c ≠ u + 1 := fun eq => intact (eq ▸ h)
      omega
    | symm _ ih => exact fun c h => (ih c h).symm
    | trans _ _ ih₁ ih₂ => exact fun c h => (ih₁ c h).trans (ih₂ c h)
  · intro same
    rcases Nat.le_total i j with le | ge
    · exact path_up le hj same
    · exact .symm (path_up ge hi (fun c h => (same c h).symm))

def Allowed (last k : Nat) (cuts : List Nat) : Prop :=
  cuts.Nodup ∧ (∀ c ∈ cuts, 0 < c ∧ c ≤ last) ∧ cuts.length ≤ k

/-- Charge one cut for each boundary away from the chain ends. -/
def boundaryCost (last l r : Nat) : Nat :=
  (if l = 0 then 0 else 1) + (if r = last then 0 else 1)

theorem same_cons (c : Nat) :
    SameSide (c :: cuts) i j ↔ (c ≤ i ↔ c ≤ j) ∧ SameSide cuts i j := by
  simp [SameSide]

/-- Additional cuts outside the component need not be counted. -/
theorem component (hi : i ≤ last) (cuts : List Nat) :
    ∃ l r, l ≤ i ∧ i ≤ r ∧ r ≤ last ∧ boundaryCost last l r ≤ cuts.length ∧
      ∀ j, j ≤ last → (SameSide cuts i j ↔ l ≤ j ∧ j ≤ r) := by
  induction cuts with
  | nil => exact ⟨0, last, Nat.zero_le _, hi, Nat.le_refl _, by simp [boundaryCost],
      fun j hj => by simp [SameSide, hj]⟩
  | cons c cuts ih =>
    obtain ⟨l, r, left, right, bound, cost, shape⟩ := ih
    by_cases before : c ≤ i
    · refine ⟨max l c, r, by omega, right, bound, ?_, ?_⟩
      · simp only [List.length_cons, boundaryCost] at cost ⊢
        grind
      · intro j hj
        rw [same_cons, shape j hj]
        omega
    · refine ⟨l, min r (c - 1), left, by omega, by omega, ?_, ?_⟩
      · simp only [List.length_cons, boundaryCost] at cost ⊢
        grind
      · intro j hj
        rw [same_cons, shape j hj]
        omega

def boundaries (last l r : Nat) : List Nat :=
  (if l = 0 then [] else [l]) ++ (if r = last then [] else [r + 1])

theorem isolate {l r : Nat} (left : l ≤ i) (right : i ≤ r) (bound : r ≤ last)
    (cost : boundaryCost last l r ≤ k) :
    Allowed last k (boundaries last l r) ∧
      ∀ j, j ≤ last → (SameSide (boundaries last l r) i j ↔ l ≤ j ∧ j ≤ r) := by
  by_cases a : l = 0 <;> by_cases b : r = last <;>
    simp [Allowed, boundaries, boundaryCost, SameSide, a, b] at cost ⊢ <;> grind

/-- The component containing i can be exactly [l,r] if and only if its
    two boundaries (possibly free) fit the omission budget. -/
theorem obtainable {l r : Nat} (left : l ≤ i) (right : i ≤ r) (bound : r ≤ last) :
    (∃ cuts, Allowed last k cuts ∧
      ∀ j, j ≤ last → (Path last cuts i j ↔ l ≤ j ∧ j ≤ r)) ↔
    boundaryCost last l r ≤ k := by
  have hi := Nat.le_trans right bound
  constructor
  · rintro ⟨cs, ok, path⟩
    obtain ⟨a, b, ha, hb, endb, cost, shape⟩ := component hi cs
    have agree : ∀ j, j ≤ last → (l ≤ j ∧ j ≤ r ↔ a ≤ j ∧ j ≤ b) := by
      intro j hj
      rw [← path j hj, path_iff hi hj, shape j hj]
    have one := agree l (by omega)
    have two := agree r bound
    have three := agree a (by omega)
    have four := agree b endb
    have la : l = a := by omega
    have rb : r = b := by omega
    rw [la, rb]
    exact Nat.le_trans cost ok.2.2
  · intro cost
    obtain ⟨ok, shape⟩ := isolate left right bound cost
    exact ⟨_, ok, fun j hj => (path_iff hi hj).trans (shape j hj)⟩

variable (source : Nat → Prop)

def Robust (last i k : Nat) : Prop :=
  ∀ cs, Allowed last k cs → ∃ j, j ≤ last ∧ source j ∧ Path last cs i j

def Supplied (l r : Nat) : Prop := ∃ j, l ≤ j ∧ j ≤ r ∧ source j

theorem intervals (hi : i ≤ last) :
    Robust source last i k ↔
      ∀ l r, l ≤ i → i ≤ r → r ≤ last → boundaryCost last l r ≤ k → Supplied source l r := by
  constructor
  · intro robust l r left right bound cost
    obtain ⟨cs, ok, shape⟩ := (obtainable left right bound).mpr cost
    obtain ⟨j, hj, capable, path⟩ := robust cs ok
    have inside := (shape j hj).mp path
    exact ⟨j, inside.1, inside.2, capable⟩
  · intro supplied cs ok
    obtain ⟨l, r, left, right, bound, cost, shape⟩ := component hi cs
    obtain ⟨j, jl, jr, capable⟩ := supplied l r left right bound (Nat.le_trans cost ok.2.2)
    have hj := Nat.le_trans jr bound
    exact ⟨j, hj, capable, (path_iff hi hj).mpr ((shape j hj).mpr ⟨jl, jr⟩)⟩

theorem no_cuts (hi : i ≤ last) :
    Robust source last i 0 ↔ Supplied source 0 last := by
  rw [intervals source hi]
  constructor
  · exact fun all => all 0 last (Nat.zero_le _) hi (Nat.le_refl _) (by simp [boundaryCost])
  · intro h l r _ _ _ cost
    unfold boundaryCost at cost
    grind

/-- Both closed sides include the target. At an endpoint one side has
    only the target, so the other side needs no additional source. -/
theorem one_cut (hi : i ≤ last) :
    Robust source last i 1 ↔ Supplied source 0 i ∧ Supplied source i last := by
  rw [intervals source hi]
  constructor
  · intro all
    exact ⟨all 0 i (Nat.zero_le _) (Nat.le_refl _) hi (by unfold boundaryCost; grind),
      all i last (Nat.le_refl _) hi (Nat.le_refl _) (by unfold boundaryCost; grind)⟩
  · rintro ⟨⟨a, _, ai, left⟩, ⟨b, ib, bound, right⟩⟩ l r before after _ cost
    by_cases start : l = 0
    · exact ⟨a, by omega, by omega, left⟩
    · have finish : r = last := by unfold boundaryCost at cost; grind
      exact ⟨b, by omega, by omega, right⟩

theorem two_or_more (hi : i ≤ last) (enough : 2 ≤ k) :
    Robust source last i k ↔ source i := by
  rw [intervals source hi]
  constructor
  · intro all
    obtain ⟨j, ij, ji, capable⟩ :=
      all i i (Nat.le_refl _) (Nat.le_refl _) hi (by unfold boundaryCost; grind)
    exact (Nat.le_antisymm ji ij) ▸ capable
  · exact fun capable _ _ left right _ _ => ⟨i, left, right, capable⟩

#print axioms path_iff
#print axioms obtainable
#print axioms intervals
#print axioms no_cuts
#print axioms one_cut
#print axioms two_or_more

end Fork.Bridge.Cuts
