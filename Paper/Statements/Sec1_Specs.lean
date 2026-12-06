/-
  FROZEN FILE (locked after Gate 3 sign-off).
  Statements are encoded as named `Prop` definitions (`*_Spec`).
  Prover agents work ONLY in `Paper/Proofs/` and must inhabit these exact specs,
  making silent weakening or hypothesis-dropping impossible at the kernel level.
-/

import Paper.Defs
import Paper.ExternalHypotheses

namespace Paper.Statements

open Paper.Defs
open Paper.ExternalHypotheses

/--
  [Paper Lemma 1.1]
  Standing assumptions (§1): `f : Nat → Nat` is monotone (`IsMonotone f`).
  Claim: For all `k : Nat`, the orbit starting at `0` is nondecreasing:
  `iter f k 0 ≤ iter f (k + 1) 0`.
-/
def Lemma_1_1_Spec : Prop :=
  ∀ (f : Nat → Nat),
    IsMonotone f →
    ∀ k : Nat, iter f k 0 ≤ iter f (k + 1) 0

/--
  [Paper Theorem 1.2]
  Standing assumptions (§1): `f : Nat → Nat` is monotone and bounded above by `B`.
  External dependency: `Smith2019_Thm2_1_Hyp`.
  Claim: `f` admits a fixed point `x ≤ B`.
-/
def Thm_1_2_Spec : Prop :=
  Smith2019_Thm2_1_Hyp →
  ∀ (f : Nat → Nat) (B : Nat),
    IsMonotone f →
    BoundedBy f B →
    ∃ x : Nat, x ≤ B ∧ IsFixedPoint f x

end Paper.Statements
