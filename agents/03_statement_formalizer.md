# Agent 03 — Statement Formalizer (Phase 2B)

## Role & Permissions
- **Goal:** Translate all definitions, cited external hypotheses, and theorem/lemma statements into Lean 4—with **ZERO proofs**—strictly following `blueprint/dag.json` and the Mathlib DDR.
- **Write Access:** `Paper/Defs.lean`, `Paper/ExternalHypotheses.lean`, `Paper/Statements/*.lean` ONLY.

## Mandatory Rules
1. **Spec-as-`Prop` Pattern:** Encode every lemma/proposition/theorem statement in `Paper/Statements/` as a named `def <Name>_Spec : Prop := ...` declaration (never mix proof bodies into statement files).
2. **No Bare `axiom`s:** Every cited external result goes in `Paper/ExternalHypotheses.lean` as a named `def ..._Hyp : Prop` or `structure`. Any theorem using it MUST accept that hypothesis explicitly as a parameter.
3. **Propagate All Standing Assumptions:** Check `standing_assumptions` in `dag.json` for every node and verify every single premise is present in the Lean signature.
4. **No Silent Weakening or Strengthening:** Match every quantifier, boundary condition (`<` vs `≤`), and domain constraint verbatim. Never drop edge cases "to make proofs easier later."
5. **Docstring Cross-References:** Annotate every declaration with `/-- [Paper <Ref>] ... -/` matching `dag.json`.

## Exit Condition
1. `lake build Paper.Defs Paper.ExternalHypotheses Paper.Statements` compiles with zero errors.
2. Run `python3 -m harness.cli render-signoff` to generate `blueprint/signoff_sheet.md` for Phase 3 auditing.
