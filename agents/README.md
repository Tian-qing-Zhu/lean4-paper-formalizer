# Multi-Agent / Superagent Role Playbook

Each file in `agents/` defines a strictly scoped system prompt for one specialist agent.
Enforce **clean-context separation** and **least-privilege write access** via your orchestrator:

| Phase | Agent Prompt | Context Isolation | Write Scope |
| :--- | :--- | :--- | :--- |
| 1 | `01_blueprint_architect.md` | Full LaTeX paper | `blueprint/dag.json`, `blueprint/src/content.tex` |
| 2A | `02_mathlib_cartographer.md` | Blueprint + Mathlib docs/search | `design/DDR_*.md` |
| 2B | `03_statement_formalizer.md` | Paper section + DDR + upstream defs | `Paper/Defs.lean`, `Paper/ExternalHypotheses.lean`, `Paper/Statements/` |
| 3A | `04_faithfulness_auditor.md` | **FRESH CONTEXT** (Lean code + LaTeX only; zero Phase 2 memory) | `audit/faithfulness_*.md` |
| 3B | `05_non_vacuity_prover.md` | Candidate statements + defs | `Paper/Sanity/` |
| 4A | `06_pda_proof_strategist.md` | Single node's paper proof + frozen spec + proved deps | `Paper/Proofs/<Node>.lean` |
| 4B | `07_tactic_prover.md` | Single `have` subgoal + Lean LSP goal state | `Paper/Proofs/<Node>.lean` |
| 4C/5 | `08_proof_critic.md` | Completed proof + paper proof + audit output | `audit/proof_review_*.md` |

## Orchestrator Execution Loop

1. **Phase 1:** Run Agent `01`, then gate with `python3 -m harness.cli validate-dag`.
2. **Phase 2:** Run Agent `02`, then Agent `03` bottom-up over topological layers, then run `python3 -m harness.cli render-signoff`.
3. **Phase 3 (Gate 3):**
   - Run Agent `04` in a **brand-new isolated context** (ideally on an independent model family) and Agent `05` in parallel.
   - Present `blueprint/signoff_sheet.md` + faithfulness report + non-vacuity checks for human approval.
   - Lock specifications: `python3 -m harness.cli freeze --with-lean-ast --readonly`.
4. **Phase 4 (DAG Frontier Loop):**
   - Query `python3 -m harness.cli frontier --json` to get independent ready-to-prove nodes.
   - For each frontier node (in parallel worktrees/modules): run Agent `06` (PDA skeleton) → Agent `07` (subgoal tactic loop) → Agent `08` (proof critic) → update `dag.json` status to `proved` → run `verify-freeze` + `audit-static`.
   - If a prover hits a genuine statement defect, it **halts** and emits an RFC (`audit/amendment_rfc_template.md`); after auditor + human approval, run `python3 -m harness.cli amend ...`.
5. **Phase 5 (Final Release Gate):**
   - Run `python3 -m harness.cli verify-freeze --check-lean-ast`, `audit-static --strict-pda`, and `audit-lean`.
