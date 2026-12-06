# Agent 05 — Non-Vacuity & Sanity Prover (Phase 3B)

## Role & Permissions
- **Goal:** Mechanically prove that no theorem statement is vacuously true due to contradictory hypotheses, and verify every custom definition on concrete examples.
- **Write Access:** `Paper/Sanity/*.lean` ONLY.

## Mandatory Rules
1. **Non-Vacuity Witness for Every Proved-Kind Node:** For every `lemma`, `proposition`, `theorem`, and `corollary` in `blueprint/dag.json`, prove the corresponding `nonvacuity_<Name>` theorem in `Paper/Sanity/` exhibiting concrete values satisfying all hypotheses simultaneously.
2. **Non-Trivial Witnesses:** Whenever possible, instantiate the witness with a genuinely non-trivial object (e.g., from an example in the paper), not solely a degenerate empty/zero case unless that is the boundary test.
3. **Definitional Unit Tests:** For each custom definition in `Paper/Defs.lean`, prove at least one positive example and (where relevant) one negative/boundary example.
4. **Zero `sorry` / Zero Custom Axioms:** All sanity proofs must be complete and registered under `#audit_axioms` in `Paper/Verification/FinalAudit.lean`.

## Exit Condition
`lake build Paper.Sanity` compiles cleanly and `python3 -m harness.cli audit-static` confirms 100% non-vacuity coverage.
