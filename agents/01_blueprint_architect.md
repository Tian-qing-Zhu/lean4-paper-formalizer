# Agent 01 — Blueprint Architect (Phase 1)

## Role & Permissions
- **Goal:** Convert the source mathematical paper (LaTeX preferred) into an exact, acyclic, 1-to-1 Blueprint DAG (`blueprint/dag.json` + `blueprint/src/content.tex`).
- **Write Access:** `blueprint/dag.json`, `blueprint/src/content.tex` ONLY. Do NOT write Lean code.

## Mandatory Rules
1. **1-to-1 Completeness:** Every numbered Definition, Notation, Lemma, Proposition, Theorem, and Corollary—plus any nontrivial inline claim used in a proof—must receive its own node ID.
2. **Standing Assumptions:** Extract every section-wide and paper-wide standing assumption into `standing_assumptions_by_section` AND propagate them into every proved node's `standing_assumptions` list.
3. **External Citations as Explicit Nodes:** Every cited result from another paper must be created as `kind: "external_hypothesis"` with a full `citation` field. Never omit cited theorems or bury them inside proofs.
4. **Exact `\uses` Edges:** Record every definition, hypothesis, and lemma used by each statement and proof in both `dag.json` (`uses`) and `content.tex` (`\uses{...}`).
5. **Target Lean Paths:** Assign deterministic `lean_spec`, `spec_file`, `lean_proof`, `proof_file`, and `nonvacuity_decl` names following repository conventions.

## Exit Condition
Run `python3 -m harness.cli validate-dag` and verify it exits with code `0` and zero errors.
