# Lean 4 Paper Formalizer — Multi-Agent / Superagent Starter Scaffold

A verification-first starter repository for formalizing full mathematical papers in **Lean 4** using AI agents without dropping edge cases, weakening statements, or skipping intermediate lemmas.

> **New here?** Read the step-by-step usage guide in **[HOW_TO_USE.md](HOW_TO_USE.md)** for a file-by-file walkthrough, exact agent invocation order, and CLI reference. For known v1 limitations and planned v2 refinements, see **[PROPOSED_MODIFICATIONS.md](PROPOSED_MODIFICATIONS.md)**.

It implements all four anti-"lost-in-translation" mechanisms as hard mechanical gates:

1. **Statement-First & Frozen-Statement Protocol (`Paper/Defs.lean`, `Paper/ExternalHypotheses.lean`, `Paper/Statements/`, `harness/freeze.py`):**
   - Every theorem statement is encoded as a named `Prop` specification (`def Thm_1_2_Spec : Prop := ...`) in read-only statement modules.
   - Prover agents work exclusively in `Paper/Proofs/` and must inhabit the exact frozen `*_Spec` (verified by Lean's kernel in `Paper/Verification/FinalAudit.lean`).
   - Cited results from external papers are declared as explicit named `Prop` hypotheses in `Paper/ExternalHypotheses.lean` — zero bare `axiom`s.
   - Gate 3 locks statement files with SHA-256 + optional elaborated Lean AST fingerprints (`harness/freeze.lock.json`), optional read-only file permissions, and a git `pre-commit` guard.
2. **Blueprint & DAG-Driven Formalization (`blueprint/dag.json`, `blueprint/src/content.tex`, `harness/dag.py`):**
   - Enforces a 1-to-1 bijection between LaTeX Blueprint items and Lean declarations, verifies acyclicity, propagates section standing assumptions, and computes parallelizable topological frontiers for multi-agent scheduling.
3. **Independent Faithfulness, Non-Vacuity & Axiom Hygiene (`Paper/Sanity/`, `Paper/Verification/AuditLib.lean`, `harness/audit.py`):**
   - Clean-context back-translation audit prompt (`agents/04_faithfulness_auditor.md`).
   - Mandatory non-vacuity inhabitation proofs (`Paper/Sanity/`) for every lemma/theorem.
   - Compile-time Lean 4 meta-gate (`#audit_axioms`) that fails `lake build` if `sorryAx`, custom `axiom`s, `Lean.ofReduceBool`, or `Lean.trustCompiler` appear.
   - Actual-vs-declared Lean dependency diff (`#dump_const_deps`) to catch silently skipped lemmas.
4. **Process-Driven Autoformalization — PDA (`Paper/Proofs/`, `agents/06_pda_proof_strategist.md`, `agents/07_tactic_prover.md`):**
   - Two-stage proof loop: paper-aligned `have` skeletons annotated with `-- [PDA Step ...]` tags, followed by interactive subgoal proving and a controlled **Amendment RFC Protocol** (`audit/amendment_rfc_template.md`, `harness amend`).

---

## Repository Structure

```text
.
├── lean-toolchain                    # Pinned Lean 4 version
├── lakefile.toml                     # Lake config (strict autoImplicit=false, unusedVariables linter)
├── Paper.lean                        # Root library import
├── Paper/
│   ├── Defs.lean                     # [FROZEN] Custom paper definitions
│   ├── ExternalHypotheses.lean       # [FROZEN] Cited results as explicit named Prop hypotheses
│   ├── Statements/Sec1_Specs.lean    # [FROZEN] Named `*_Spec : Prop` theorem statements
│   ├── Sanity/Sec1_Sanity.lean       # Non-vacuity witnesses & definition unit tests
│   ├── Proofs/                       # [PROVER-WRITABLE] One module per DAG node/cluster
│   │   ├── Lemma_1_1.lean            # Example PDA-aligned proof
│   │   └── Thm_1_2.lean              # Example PDA-aligned proof using Lemma 1.1 + external hyp
│   └── Verification/
│       ├── AuditLib.lean             # Compile-time `#audit_axioms`, `#dump_spec_fingerprint`, `#dump_const_deps`
│       └── FinalAudit.lean           # Kernel spec-match checks + axiom & dependency gates
├── blueprint/
│   ├── dag.json                      # Canonical 1-to-1 DAG & topological metadata
│   ├── src/content.tex               # Lean Blueprint LaTeX (\label, \lean, \uses)
│   └── signoff_sheet.md              # Auto-generated Gate 3 Paper <-> Lean sign-off sheet
├── design/
│   └── DDR_template.md               # Mathlib Cartographer Design Decision Record
├── audit/
│   ├── deviations.md                 # Auditable log of all RFC statement amendments
│   └── amendment_rfc_template.md     # Controlled Unfreeze RFC template for stuck provers
├── agents/                           # 8 role-isolated agent prompts + orchestration playbook
├── harness/                          # Zero-dependency Python deterministic verification CLI
├── scripts/pre-commit                # Git hook blocking unauthorized edits to frozen files
├── tests/test_harness.py             # End-to-end unit tests for the verification harness
└── .github/workflows/verify.yml      # CI pipeline (harness + Lean 4 kernel audit)
```

---

## Quick Start

The starter includes a self-contained worked mini-paper (pure core Lean 4, no Mathlib download required to test the workflow; uncomment the `[[require]] name = "mathlib"` block in `lakefile.toml` when starting a Mathlib paper).

### 1. Run Deterministic Harness Checks (Python 3.10+, zero external deps)

```bash
# Run unit tests for the harness itself
python3 -m unittest discover -s tests -v

# Validate DAG acyclicity, schema, standing assumptions & content.tex bijection
python3 -m harness.cli validate-dag

# Regenerate Gate 3 side-by-side sign-off sheet
python3 -m harness.cli render-signoff

# Verify the frozen-statement cryptographic lock
python3 -m harness.cli verify-freeze

# Run static hygiene (sorry/axiom scan, non-vacuity coverage, FinalAudit coverage, PDA tags)
python3 -m harness.cli audit-static --strict-pda

# Inspect overall status & ready-to-prove parallel DAG frontier
python3 -m harness.cli status
python3 -m harness.cli frontier
```

### 2. Run Lean 4 Kernel & Axiom Audit (requires `elan` / `lake`)

```bash
# Optional: enable Mathlib in lakefile.toml first, then run `lake exe cache get`
lake build
python3 -m harness.cli audit-lean
```

### 3. Freeze Statements at Gate 3 & Protect via Git Hook

```bash
git init
python3 -m harness.cli install-hooks
python3 -m harness.cli freeze --with-lean-ast --readonly
```

### 4. Controlled Amendment (Unfreeze RFC) When a Statement Has a Real Flaw

If a prover encounters an unprovable statement or paper typo:
1. Prover halts and fills out `audit/amendment_rfc_template.md`.
2. Faithfulness Auditor + human reviewer approve the diff.
3. Unlock, apply the approved statement edit + updated non-vacuity proof, and run:

```bash
python3 -m harness.cli freeze --unlock
# ... apply approved edit to Paper/Statements/... and update Paper/Sanity/... ...
python3 -m harness.cli amend \
  --node "thm:bounded_fixed_point" \
  --reason "Missing explicit hypothesis X discovered during Phase 4" \
  --diff "Added hypothesis hX to Thm_1_2_Spec" \
  --approver "reviewer-name" \
  --readonly
```

This automatically logs the erratum in `audit/deviations.md`, invalidates downstream `proved`/`verified` DAG nodes to `stale`, and writes an updated `harness/freeze.lock.json`.

---

## Adapting to Your Own Paper

1. Uncomment `[[require]] name = "mathlib"` in `lakefile.toml`, align `rev` with `lean-toolchain`, and run `lake exe cache get`.
2. Replace the starter nodes in `blueprint/dag.json` and `blueprint/src/content.tex` using **Agent 01** (`agents/01_blueprint_architect.md`).
3. Follow the 5-phase loop documented in `agents/README.md`.
