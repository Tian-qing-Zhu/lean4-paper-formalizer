/-
  PROOF FILE (Phase 4 — Writable by PDA Strategist & Tactic Provers).
  Must prove the exact frozen spec `Paper.Statements.Thm_1_2_Spec`.
-/

import Paper.Defs
import Paper.ExternalHypotheses
import Paper.Statements.Sec1_Specs
import Paper.Proofs.Lemma_1_1

namespace Paper.Proofs

open Paper.Defs
open Paper.ExternalHypotheses
open Paper.Statements

/--
  Proof of [Paper Theorem 1.2] aligned with the paper's 3-step argument via PDA `have` blocks.
-/
theorem thm_1_2 : Thm_1_2_Spec := by
  intro hSmith f B hMono hBound
  -- [PDA Step 1 | Paper §1, Thm 1.2] Apply external stabilization hypothesis Smith (2019)
  have h_stab : ∃ k : Nat, k ≤ B ∧ iter f (k + 1) 0 = iter f k 0 := by
    exact hSmith f B hMono hBound
  cases h_stab with
  | intro k hk =>
    cases hk with
    | intro _hk_le h_eq =>
      -- [PDA Step 2 | Paper §1, Thm 1.2] Show x := iter f k 0 is bounded by B using Lemma 1.1 & BoundedBy
      have h_orbit_step : iter f k 0 ≤ iter f (k + 1) 0 := by
        exact lemma_1_1 f hMono k
      have h_x_bound : iter f k 0 ≤ B := by
        have h_next_bound : iter f (k + 1) 0 ≤ B := hBound (iter f k 0)
        exact Nat.le_trans h_orbit_step h_next_bound
      -- [PDA Step 3 | Paper §1, Thm 1.2] Identify x = iter f k 0 as a fixed point of f
      have h_fix : IsFixedPoint f (iter f k 0) := by
        exact h_eq
      exact ⟨iter f k 0, h_x_bound, h_fix⟩

end Paper.Proofs
