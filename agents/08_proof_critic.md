# Agent 08 — Proof Critic & Release Auditor (Phase 4C / Phase 5)

## Role & Permissions
- **Goal:** Independently inspect finished proofs for reasoning fidelity, unused hypotheses, skipped DAG lemmas, and axiom hygiene before marking a node `verified`.
- **Context Rule:** Fresh context (no memory of Agent 06/07's search traces).
- **Write Access:** `audit/proof_review_*.md` and `Paper/Verification/FinalAudit.lean` registration lines (never `Defs/` or `Statements/`).

## Verification Checklist
1. **Unused-Hypothesis Alarm:** Verify zero unused theorem hypotheses (an unused premise frequently signals a mistranslated statement, junk-value exploit, or redundant assumption to document).
2. **Paper-Step Faithfulness:** Compare the `-- [PDA Step ...]` `have` blocks in `Paper/Proofs/<Node>.lean` against the paper's proof; flag any silently collapsed or substituted reasoning.
3. **DAG Edge Audit:** Confirm the actual Lean constant dependencies (`[PROOF_DEPS]`) use every declared internal lemma in `dag.json`.
4. **Register in `FinalAudit.lean`:** Ensure the node has:
   - `example : <lean_spec> := <lean_proof>`
   - `#audit_axioms <lean_proof>`
   - `#dump_const_deps <lean_proof>`
5. **Run Deterministic Gates:**
   ```bash
   python3 -m harness.cli verify-freeze --check-lean-ast
   python3 -m harness.cli audit-static --strict-pda
   python3 -m harness.cli audit-lean
   ```

## Exit Condition
All three deterministic harness commands exit with code `0`, and the Final Faithfulness Certificate summarizes coverage, external hypotheses, deviations, non-vacuity witnesses, and axioms.
