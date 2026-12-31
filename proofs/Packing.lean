import Std
/-!
An exchange argument for burst synthesis. Variables are rational currents
and the retention weights on two slots. The second slot is more recent.
The electrical interpretation and global filling algorithm are in the paper.
-/
namespace Fork.Packing

set_option maxHeartbeats 2000000

def excess (c x : Rat) := max 0 (x*x-c*c)

theorem rises {a b c : Rat} (na : 0 ≤ a) (ord : a ≤ b) :
    excess c a ≤ excess c b := by
  have step := Rat.mul_le_mul_of_nonneg_left ord na
  have step' := Rat.mul_le_mul_of_nonneg_right ord (show 0 ≤ b by grind)
  unfold excess
  grind

/-- Discrete increments of the rectified square are nondecreasing. -/
theorem increasing_differences {a b c d : Rat}
    (na : 0 ≤ a) (ord : a ≤ b) (nd : 0 ≤ d) :
    excess c (a+d) - excess c a ≤ excess c (b+d) - excess c b := by
  have m := Rat.mul_le_mul_of_nonneg_left ord nd
  have inc := rises (c:=c) (show 0 ≤ b by grind) (show b ≤ b+d by grind)
  have rise := rises (c:=c) (show 0 ≤ a+d by grind) (show a+d ≤ b+d by grind)
  unfold excess at *
  grind

theorem reorder {a b c w v : Rat} (nb : 0 ≤ b) (larger : b ≤ a)
    (weights : w ≤ v) :
    w * excess c a + v * excess c b ≤ w * excess c b + v * excess c a := by
  have d := rises (c:=c) nb larger
  have mul := Rat.mul_le_mul_of_nonneg_left weights (show 0 ≤ excess c a - excess c b by grind)
  grind

/-- Move charge from the earlier smaller hold onto a later larger hold.
    The improvement applies simultaneously to all geometric retentions. -/
theorem concentrate {a b c d w v : Rat} (na : 0 ≤ a) (nd : 0 ≤ d)
    (ord : a ≤ b) (nw : 0 ≤ w) (weights : w ≤ v) :
    w * excess c (a+d) + v * excess c b ≤ w * excess c a + v * excess c (b+d) := by
  have slope := increasing_differences (c:=c) na ord nd
  have p := Rat.mul_le_mul_of_nonneg_left slope nw
  have grew := rises (c:=c) (show 0 ≤ b by grind) (show b ≤ b+d by grind)
  have q := Rat.mul_le_mul_of_nonneg_right weights
            (show 0 ≤ excess c (b+d) - excess c b by grind)
  grind

/-- The optimal pair with fixed sum and a common peak is obtained by
    filling the later slot before using the earlier slot. -/
theorem fill {a b c cap w v : Rat} (na : 0 ≤ a) (nb : 0 ≤ b)
    (ha : a ≤ cap) (hb : b ≤ cap) (nw : 0 ≤ w) (weights : w ≤ v) :
    w * excess c a + v * excess c b ≤
    w * excess c (max 0 (a+b-cap)) + v * excess c (min cap (a+b)) := by
  let l := min a b
  let h := max a b
  have sorted : w * excess c a + v * excess c b ≤ w * excess c l + v * excess c h := by
    by_cases ab : a ≤ b
    · have hl : l=a := by unfold l; grind
      have hh : h=b := by unfold h; grind
      rw [hl,hh]
      exact Rat.le_refl
    · have hl : l=b := by unfold l; grind
      have hh : h=a := by unfold h; grind
      rw [hl,hh]
      exact reorder nb (by grind) weights
  let x := max 0 (a+b-cap)
  let d := l-x
  have pos : 0 ≤ x := by unfold x; grind
  have gain : 0 ≤ d := by unfold d l x; grind
  have cmp : x ≤ h := by unfold x h; grind
  have move := concentrate (c:=c) pos gain cmp nw weights
  have eq : x+d=l := by unfold d; grind
  have endp : h+d=min cap (a+b) := by unfold d l h x; grind
  rw [eq,endp] at move
  exact Rat.le_trans sorted move

#print axioms increasing_differences
#print axioms reorder
#print axioms fill
end Fork.Packing
