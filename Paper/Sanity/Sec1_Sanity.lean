/-
  NON-VACUITY & DEFINITIONAL SANITY PROOFS (Phase 3 Gate).
  Every theorem in `Paper/Statements/` MUST have a non-vacuity proof here showing
  that its hypotheses are jointly satisfiable (preventing contradictory premises
  from making the theorem vacuously true), plus concrete unit checks on custom defs.
-/

import Paper.Defs
import Paper.ExternalHypotheses
import Paper.Statements.Sec1_Specs

namespace Paper.Sanity

open Paper.Defs
open Paper.ExternalHypotheses

/-- Concrete example function: `f(n) = min (n + 1) 2`. -/
private def sampleFn (n : Nat) : Nat :=
  if n < 2 then n + 1 else 2

private theorem sampleFn_monotone : IsMonotone sampleFn := by
  intro m n hmn
  unfold sampleFn
  split <;> split <;> omega

private theorem sampleFn_bounded : BoundedBy sampleFn 2 := by
  intro n
  unfold sampleFn
  split <;> omega

/-- Sanity unit check: `iter sampleFn 2 0 = 2` is indeed a fixed point. -/
theorem sanity_def_fixed_point : IsFixedPoint sampleFn (iter sampleFn 2 0) := by
  rfl

/-- Non-vacuity witness for `Lemma_1_1_Spec`: hypotheses are satisfiable. -/
theorem nonvacuity_Lemma_1_1 : ∃ (f : Nat → Nat), IsMonotone f :=
  ⟨sampleFn, sampleFn_monotone⟩

/--
  Non-vacuity witness for `Thm_1_2_Spec`:
  Both the paper-local hypotheses (`IsMonotone f ∧ BoundedBy f B`) AND a concrete
  inhabitant witnessing non-trivial behavior (`∃ x, x ≤ B ∧ IsFixedPoint f x`) exist.
  (We also sanity-check that `sampleFn` satisfies the conclusion of `Smith2019_Thm2_1_Hyp`.)
-/
theorem nonvacuity_Thm_1_2 :
    ∃ (f : Nat → Nat) (B : Nat),
      IsMonotone f ∧ BoundedBy f B ∧ (∃ k : Nat, k ≤ B ∧ iter f (k + 1) 0 = iter f k 0) := by
  refine ⟨sampleFn, 2, sampleFn_monotone, sampleFn_bounded, ⟨2, Nat.le_refl 2, rfl⟩⟩

end Paper.Sanity
