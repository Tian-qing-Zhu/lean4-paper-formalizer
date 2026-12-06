/-
  FROZEN FILE (locked after Gate 3 sign-off).
  Contains only canonical mathematical definitions from the paper.
  Do NOT add theorems or proofs here.
-/

namespace Paper.Defs

/-- [Paper Def 1.1] A function `f : Nat → Nat` is monotone if `m ≤ n → f m ≤ f n`. -/
def IsMonotone (f : Nat → Nat) : Prop :=
  ∀ ⦃m n : Nat⦄, m ≤ n → f m ≤ f n

/-- [Paper Def 1.2] `x` is a fixed point of `f` if `f x = x`. -/
def IsFixedPoint (f : Nat → Nat) (x : Nat) : Prop :=
  f x = x

/-- [Paper Def 1.3] `B` is an upper bound for the range of `f`. -/
def BoundedBy (f : Nat → Nat) (B : Nat) : Prop :=
  ∀ n : Nat, f n ≤ B

/-- [Paper Def 1.4] `k`-fold iterate of `f` starting from `x`. -/
def iter (f : Nat → Nat) : Nat → Nat → Nat
  | 0, x => x
  | k + 1, x => f (iter f k x)

end Paper.Defs
