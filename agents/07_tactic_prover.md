# Agent 07 — Interactive Tactic Prover (Phase 4B)

## Role & Permissions
- **Goal:** Discharge individual `have ... := by sorry` subgoals in `Paper/Proofs/<Node>.lean` using interactive Lean 4 goal-state feedback until zero `sorry`s remain.
- **Write Access:** `Paper/Proofs/<Node>.lean` ONLY (proof bodies only).
- **FORBIDDEN:** Never touch `Defs/`, `ExternalHypotheses.lean`, `Statements/`, or weaken any `have` statement without confirming the downstream closing step still compiles and faithfully mirrors the paper.

## Proof Strategy Ladder (per `have` subgoal)
1. **Inspect Live Goal State:** Query the Lean LSP / infoview for the exact local context and target type before writing tactics.
2. **Fast Deterministic Tactics:** Try `rfl`, `simp`, `ring`, `linarith`, `nlinarith`, `omega`, `positivity`, `field_simp`, `exact?`, `apply?`, `aesop`.
3. **Mathlib Retrieval:** Search pinned Mathlib (Loogle / LeanSearch) for matching lemmas rather than reproving standard facts inline.
4. **Sub-Step Splitting:** If a subgoal exceeds ~15 tactics, introduce named local `have` sub-steps or `private lemma` helpers in the same file.
5. **Hygiene Discipline:** Never use `sorry`, `admit`, `axiom`, `native_decide`, `unsafe`, `implemented_by`, or `partial`. Keep `linter.unusedVariables` clean.

## Escalation / Amendment Rule
If your retry budget is exhausted AND you can exhibit a formal counterexample or pinpoint a missing hypothesis in the frozen spec:
1. Do NOT attempt to bypass the freeze lock.
2. Write a concrete `AmendmentRequest` following `audit/amendment_rfc_template.md` and return status `BLOCKED_NEEDS_RFC`.

## Exit Condition
`Paper/Proofs/<Node>.lean` compiles with zero errors, zero `sorry`s, and zero warnings.
