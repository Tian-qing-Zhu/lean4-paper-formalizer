/-
  PROOF FILE (Phase 4 — Writable by PDA Strategist & Tactic Provers).
  Must prove the exact frozen spec `Paper.Statements.Lemma_1_1_Spec`.
-/

import Paper.Defs
import Paper.Statements.Sec1_Specs

namespace Paper.Proofs

open Paper.Defs
open Paper.Statements

/--
  Proof of [Paper Lemma 1.1] aligned with the informal induction proof via PDA `have` blocks.
-/
theorem lemma_1_1 : Lemma_1_1_Spec := by
  intro f hf k
  induction k with
  | zero =>
    -- [PDA Step 1 | Paper §1, Lemma 1.1, base case] 0 ≤ f 0
    have h_base : iter f 0 0 ≤ iter f 1 0 := by
      exact Nat.zero_le (f 0)
    exact h_base
  | succ k ih =>
    -- [PDA Step 2 | Paper §1, Lemma 1.1, inductive step] apply monotonicity of f to IH
    have h_step : f (iter f k 0) ≤ f (iter f (k + 1) 0) := by
      exact hf ih
    exact h_step

end Paper.Proofs
