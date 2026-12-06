/-
  FROZEN FILE (locked after Gate 3 sign-off).
  All cited external theorems from other papers MUST be declared here as explicit
  named `Prop` / `structure` hypotheses — NEVER as bare Lean `axiom` declarations.
  Theorems in `Paper/Statements/` take these hypotheses explicitly as arguments,
  making every external dependency transparent in the theorem signature.
-/

import Paper.Defs

namespace Paper.ExternalHypotheses

open Paper.Defs

/--
  [External Citation: Smith (2019), Theorem 2.1]
  Every monotone function `f : Nat → Nat` bounded above by `B` stabilizes along
  the orbit `iter f k 0` at some index `k ≤ B`.

  NOTE: Declared as an explicit hypothesis `Prop` (not a Lean `axiom`), so every
  downstream theorem visibly carries this external citation in its signature
  until/unless it is later promoted to an internally proved lemma.
-/
def Smith2019_Thm2_1_Hyp : Prop :=
  ∀ (f : Nat → Nat) (B : Nat),
    IsMonotone f →
    BoundedBy f B →
    ∃ k : Nat, k ≤ B ∧ iter f (k + 1) 0 = iter f k 0

end Paper.ExternalHypotheses
