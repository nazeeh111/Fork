import Information
/-!
Adaptive lower bound for tests sharing a fault domain. Two opposed
worlds already suffice. A reading either agrees for both or identifies
the world without faults. A group may lose some reports or replace
them. Repeating a channel, or choosing the next one from the replies,
cannot evade the cost of distinct informative groups.
-/
namespace Fork.Domains

set_option maxHeartbeats 1100000

variable {A G R : Type}

structure World (G : Type) where
  side : Bool
  silent : List G
  bad : List G

def valid (k u : Nat) (x : World G) : Prop :=
  x.bad.length ≤ k ∧ x.silent.length ≤ u

def opposite (x y : World G) : Prop := x.side = true ∧ y.side = false

variable (group : A → G) (send : Bool → A → R)

def report (x : World G) (a : A) (r : Option R) : Prop :=
  group a ∈ x.bad ∨ (group a ∈ x.silent ∧ r = none) ∨ r = some (send x.side a)

def useful (g : G) : Prop :=
  ∃ a, group a = g ∧ send true a ≠ send false a

/-- The already assigned groups constrain future worlds. Every completion
    extending those assignments must still reach the current policy node. -/
def compatible (k u : Nat) (e p q : List G) (x : World G) : Prop :=
  valid k u x ∧ (∀ g ∈ e, g ∈ x.silent) ∧
  (∀ g ∈ p, x.side = true ∨ g ∈ x.bad) ∧
  (∀ g ∈ q, x.side = false ∨ g ∈ x.bad)

private theorem leaves {k u : Nat} {e p q : List G}
    (he : e.length ≤ u) (hp : p.length ≤ k) (hq : q.length ≤ k) :
    compatible k u e p q ⟨true,e,q⟩ ∧ compatible k u e p q ⟨false,e,p⟩ := by
  simp [compatible,valid,he,hp,hq]

variable (price : A → Nat) (charge : G → Nat)

private theorem adversary (k u B : Nat)
    (cost : ∀ a, send true a ≠ send false a → charge (group a) ≤ price a)
    (small : ∀ s : List G, s.Nodup → (∀ g ∈ s, useful group send g) →
      (s.map charge).sum ≤ B → s.length ≤ 2*k+u)
    (tree : Policy A (Option R)) (b : Nat) (D : World G → Prop) (seen e p q : List G)
    (he : e.length ≤ u) (hp : p.length ≤ k) (hq : q.length ≤ k)
    (shadow : ∀ x, compatible k u e p q x → D x)
    (nodup : seen.Nodup) (live : ∀ g ∈ seen, useful group send g)
    (registered : ∀ g ∈ seen, g ∈ e ∨ g ∈ p ∨ g ∈ q)
    (length : seen.length = e.length + p.length + q.length)
    (available : (seen.map charge).sum + b ≤ B) :
    ¬Certifies price (report group send) opposite tree D b := by
  induction tree generalizing b D seen e p q with
  | stop =>
    intro ok
    have both := leaves he hp hq
    exact ok _ _ (shadow _ both.1) (shadow _ both.2) ⟨rfl,rfl⟩
  | ask a next ih =>
    intro ok
    have hx := shadow _ (leaves he hp hq).1
    obtain ⟨afford,step⟩ := ok ⟨_,hx⟩
    have remaining : (seen.map charge).sum + (b - price a) ≤ B := by omega
    have old : ∀ r, (∀ x, compatible k u e p q x → report group send x a r) → False := by
      intro r common
      apply ih r _ _ seen e p q he hp hq _ nodup live registered length remaining (step r)
      intro x good
      exact ⟨shadow x good,common x good⟩
    by_cases eq : send true a = send false a
    · apply old (some (send true a))
      intro x _
      exact Or.inr (Or.inr (by cases x.side <;> simp [eq]))
    by_cases used : group a ∈ seen
    · rcases registered _ used with silent | yes | no
      · apply old none
        intro x v
        exact Or.inr (Or.inl ⟨v.2.1 _ silent, rfl⟩)
      · apply old (some (send true a))
        intro x v
        rcases v.2.2.1 _ yes with side|bad
        · exact Or.inr (Or.inr (by rw [side]))
        · exact Or.inl bad
      · apply old (some (send false a))
        intro x v
        rcases v.2.2.2 _ no with side|bad
        · exact Or.inr (Or.inr (by rw [side]))
        · exact Or.inl bad
    have fresh := List.nodup_cons.mpr ⟨used,nodup⟩
    have valuable : ∀ g ∈ group a :: seen, useful group send g := by
      intro g member
      rcases List.mem_cons.mp member with same | earlier
      · exact ⟨a,same.symm,eq⟩
      · exact live _ earlier
    have enough : ((group a :: seen).map charge).sum + (b - price a) ≤ B := by
      simp only [List.map_cons,List.sum_cons]
      have := cost a eq
      omega
    have capacity := small _ fresh valuable (by omega)
    simp only [List.length_cons] at capacity
    by_cases openE : e.length < u
    · apply ih none _ _ (group a :: seen) (group a :: e) p q (by simp; omega) hp hq _
        fresh valuable _ (by simp; omega) enough (step none)
      · intro x v
        have smallx : compatible k u e p q x :=
          ⟨v.1,fun g hg => v.2.1 g (List.mem_cons_of_mem _ hg),v.2.2⟩
        exact ⟨shadow _ smallx,Or.inr (Or.inl ⟨v.2.1 _ (by simp),rfl⟩)⟩
      · intro g h
        simp only [List.mem_cons] at h ⊢
        grind
    by_cases openP : p.length < k
    · apply ih (some (send true a)) _ _ (group a :: seen) e (group a :: p) q he
        (by simp; omega) hq _ fresh valuable _ (by simp; omega) enough (step _)
      · intro x v
        have smallx : compatible k u e p q x :=
          ⟨v.1,v.2.1,fun g hg => v.2.2.1 g (List.mem_cons_of_mem _ hg),v.2.2.2⟩
        refine ⟨shadow _ smallx,?_⟩
        rcases v.2.2.1 (group a) (by simp) with side|bad
        · exact Or.inr (Or.inr (by rw [side]))
        · exact Or.inl bad
      · intro g h
        simp only [List.mem_cons] at h ⊢
        grind
    apply ih (some (send false a)) _ _ (group a :: seen) e p (group a :: q) he hp
      (by simp; omega) _ fresh valuable _ (by simp; omega) enough (step _)
    · intro x v
      have smallx : compatible k u e p q x :=
        ⟨v.1,v.2.1,v.2.2.1,fun g hg => v.2.2.2 g (List.mem_cons_of_mem _ hg)⟩
      refine ⟨shadow _ smallx,?_⟩
      rcases v.2.2.2 (group a) (by simp) with side|bad
      · exact Or.inr (Or.inr (by rw [side]))
      · exact Or.inl bad
    · intro g h
      simp only [List.mem_cons] at h ⊢
      grind

/-- A successful branching strategy needs a set of more than 2k+u
    different informative groups whose minimum charges fit its budget. -/
theorem necessary (k u B : Nat)
    (cost : ∀ a, send true a ≠ send false a → charge (group a) ≤ price a)
    (tree : Policy A (Option R))
    (ok : Certifies price (report group send) opposite tree (valid k u) B) :
    ∃ s : List G, s.Nodup ∧ (∀ g ∈ s, useful group send g) ∧
       (s.map charge).sum ≤ B ∧ 2*k+u < s.length := by
  apply Classical.byContradiction
  intro none
  have small : ∀ s : List G, s.Nodup → (∀ g ∈ s, useful group send g) →
      (s.map charge).sum ≤ B → s.length ≤ 2*k+u := by
    intro s hd hl hc
    exact Nat.le_of_not_gt (fun gt => none ⟨s,hd,hl,hc,gt⟩)
  exact adversary group send price charge k u B cost small tree B _ [] [] [] []
    (by simp) (by simp) (by simp) (fun _ v => v.1) (by simp) (by simp)
    (by simp) rfl (by simp) ok

/-- Conversely, any batch of distinct individually separating domains
    suffices once its length exceeds the corruption and erasure threshold.
    A missing report need only be counted on one side of the pair. -/
theorem sufficient {W : Type} (k u : Nat)
    (records : W → A → Option R → Prop) (opposes : W → W → Prop) (D : W → Prop)
    (bad lost : W → List G)
    (bounds : ∀ x, D x → (bad x).length ≤ k ∧ (lost x).length ≤ u)
    (batch : List A) (distinct : (batch.map group).Nodup) (enough : 2*k+u < batch.length)
    (droppable : ∀ x, D x → ∀ a ∈ batch, records x a none →
       group a ∈ bad x ∨ group a ∈ lost x)
    (separate : ∀ x y, D x → D y → opposes x y → ∀ a ∈ batch, ∀ r,
      records x a (some r) → records y a (some r) → group a ∈ bad x ∨ group a ∈ bad y) :
    Certifies price records opposes (fixed batch) D (fee price batch) := by
  apply batch_upper
  intro x y hx hy opp
  have short := bounds x hx
  have other := bounds y hy
  apply Classical.byContradiction
  intro defeat
  have covered : batch.map group ⊆ (bad x ++ bad y ++ lost x) := by
    intro g h
    obtain ⟨a,mem,eq⟩ := List.mem_map.mp h
    subst g
    have exists_report : ∃ r, records x a r ∧ records y a r := by
      apply Classical.byContradiction
      intro miss
      exact defeat ⟨a,mem,fun r shared => miss ⟨r,shared⟩⟩
    obtain ⟨r,l,r'⟩ := exists_report
    simp only [List.mem_append]
    cases r with
    | none =>
      have := droppable x hx a mem l
      grind
    | some v =>
      exact Or.inl (separate x y hx hy opp a mem v l r')
  have impossible := distinct.length_le_of_subset covered
  simp only [List.length_append,List.length_map] at impossible
  omega

end Fork.Domains
#print axioms Fork.Domains.necessary
#print axioms Fork.Domains.sufficient
