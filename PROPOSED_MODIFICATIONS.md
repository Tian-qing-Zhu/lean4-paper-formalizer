# Architectural Critique & Proposed Modification Scheme (v2)

This document analyzes the practical limitations of the baseline (v1) multi-agent Lean 4 formalization scheme implemented in this scaffold and specifies a concrete **v2 Modification Scheme** that preserves all four core anti-"lost in translation" guarantees while reducing formalization friction, compute cost, and engineering bottlenecks.

---

## 1. Disadvantages & Failure Modes of the Baseline (v1) Scheme

| # | Weakness | Concrete Failure Mode |
| :--- | :--- | :--- |
| **1** | **Premature Freeze (Waterfall Trap)** | In Lean 4, definitional ergonomics (typeclass resolution, `simp` behavior, coercions, definitional equality) are often only revealed when proving downstream lemmas. Locking `Defs.lean` at Gate 3 before any proof attempt risks freezing a proof-hostile representation and triggering repeated RFC amendments with large downstream blast radii. |
| **2** | **`Spec`-as-`Prop` Breaks on Data-Carrying Constructions** | Encoding claims as `def Foo_Spec : Prop := ...` works cleanly for pure propositions, but fails when a paper defines explicit data (an isomorphism `A ≃ B`, a functor, a filtration, or an algorithm) whose computational structure downstream theorems rely on. Wrapping constructions in `∃` + `Classical.choose` destroys definitional equality. |
| **3** | **Non-Vacuity Overhead & Residual Semantic Gap** | Constructing non-trivial concrete witnesses for advanced theorems (e.g., algebraic geometry, PDEs, representation theory) can be as hard as proving parts of the paper. Moreover, non-vacuity checks only rule out contradictory premises—they do not by themselves rule out weakened conclusions or shared LLM blind spots on Mathlib junk values (`tsum`, Bochner `∫`, `sSup`). |
| **4** | **Signature Explosion from Explicit External Hypotheses** | Threading 20–50 cited external theorems as individual `Prop` parameters into every downstream theorem clutters signatures, proof call sites, and tactic contexts, and becomes especially awkward when an external result carries data or appears inside a definition. |
| **5** | **Rigid 1-to-1 Blueprint & PDA Alignment** | Papers and Lean proofs rarely share the same granularity: a 2-page informal argument may be a 3-line Mathlib call, while a one-line remark ("by compactness") may require 10 Lean helper lemmas. Strict PDA checks and direct-only `#dump_const_deps` create artificial boilerplate and false "skipped lemma" warnings when provers refactor into private helpers. |
| **6** | **Compute, RAM & Context Fragmentation Overhead** | Running 8 roles + clean-context auditors + two-stage PDA on every trivial lemma inflates token cost and latency. Parallel git worktrees loading Mathlib simultaneously consume multiple GB of RAM each, while isolated provers duplicate local helper lemmas across `Paper/Proofs/`. |
| **7** | **Human Review & Plumbing Bottleneck** | For 50–100 page papers (150+ nodes), manually auditing every item in `blueprint/signoff_sheet.md` is expert-intensive, and keeping `dag.json`, `content.tex`, `Paper/Sanity/`, and `FinalAudit.lean` manually synchronized creates maintenance drag. |

---

## 2. Proposed Modification Scheme (v2 Refinements)

Each modification below targets one or more v1 weaknesses while keeping the core invariants intact: **zero silent statement weakening, zero hidden axioms, zero skipped main lemmas, and kernel-enforced verification**.

### Modification A — Add "Phase 2.5: Prototype Spike" Before Gate 3 Freeze
*Addresses Weakness #1 (Waterfall / Premature Freeze)*

- **Protocol change:** After Phase 2 (statements compile) and *before* Gate 3 Freeze, allocate a bounded **Prototype Spike** (disposable directory `Paper/Spike/`, deleted prior to Gate 3):
  1. Pick 2–3 representative "load-bearing" lemmas (typically one per main custom definition in `Defs.lean`).
  2. Attempt quick proof sketches (or skeleton + tactic probes) specifically to test whether `Defs.lean` plays nicely with Mathlib typeclasses, coercions, and `simp`.
  3. Feed any representation friction back to the **Mathlib Cartographer (Agent 02)** and **Statement Formalizer (Agent 03)** while statements are still cheaply mutable.
- **Exit rule:** Delete `Paper/Spike/` once representations stabilize, re-run `render-signoff`, and proceed to Phase 3 Audit & Freeze.

### Modification B — Dual Lock Mode for Data-Carrying Constructions
*Addresses Weakness #2 (`Spec`-as-`Prop` Limitation)*

- **Protocol change:** Support two kernel-verified lock patterns depending on node kind in `blueprint/dag.json`:
  1. **Pure `Prop` nodes (`lemma`, `proposition`, `theorem`, `corollary`):** Keep the existing `def <Name>_Spec : Prop := ...` lock in `Paper/Statements/` + `example : <Spec> := <proof>` in `FinalAudit.lean`.
  2. **Data-carrying construction nodes (`construction` / `data_theorem`):** Declare the frozen interface signature (types, parameters, and specification properties) in `Paper/Statements/` and lock **only its elaborated `levelParams` + `type` AST fingerprint** (excluding the proof/term body) via `#dump_type_fingerprint` in `AuditLib.lean`, while keeping computational equations as explicit frozen `Prop` specs.
- **Benefit:** Preserves definitional equality for explicit objects/equivalences (`A ≃ B`) without forcing `Classical.choose`.

### Modification C — Tiered Non-Vacuity & Multi-Model Auditing
*Addresses Weakness #3 (Non-Vacuity Overhead & Correlated Blind Spots)*

- **Protocol change:** Add an explicit `tier` field (`"main" | "core" | "glue"`) to each proved node in `blueprint/dag.json`:
  - **`main` theorems & custom `definition`s:** Require full non-trivial concrete witnesses in `Paper/Sanity/` AND dual independent **Faithfulness Auditors** (ideally from two distinct model families) to break correlated blind spots.
  - **`core` lemmas:** Allow reusing shared section-level fixture models (`Paper/Sanity/Fixtures.lean`) to prove joint satisfiability without reinventing an example per lemma.
  - **`glue` lemmas:** Exempt from standalone concrete-model construction if all hypotheses are strictly weaker than (or implied by) a verified upstream fixture model.

### Modification D — Bundled External Assumptions (`class` / `structure`)
*Addresses Weakness #4 (Signature Explosion)*

- **Protocol change:** Replace long positional lists of `ExternalHyp_1 → ExternalHyp_2 → ...` with section-scoped typeclass/structure bundles in `Paper/ExternalHypotheses.lean`:
  ```lean
  class Sec3ExternalAssumptions : Prop where
    smith2019_thm2_1 : Smith2019_Thm2_1_Hyp
    jones2021_lem4_3 : Jones2021_Lem4_3_Hyp
  ```
  Downstream specs take a single `[Sec3ExternalAssumptions]` instance parameter.
- **Benefit:** Keeps signatures concise and proof call sites clean, supports data-carrying external assumptions (`class ... : Type`), and preserves 100% transparency in `#print axioms` and theorem types (still zero bare `axiom`s).

### Modification E — Tiered PDA Strictness & Transitive Local-Helper Dependency Auditing
*Addresses Weakness #5 (Rigid 1-to-1 Alignment & False Warnings)*

- **Tiered PDA enforcement:**
  - Require strict `-- [PDA Step ...]` `have` block alignment (`audit-static --strict-pda`) on `tier: "main"` and `tier: "core"` nodes.
  - Allow `tier: "glue"` nodes to be discharged directly with idiomatic Mathlib tactics (`exact`, `simp`, `aesop`, `omega`) without artificial `have` wrappers.
  - Allow `dag.json` to annotate intentional Mathlib collapses (`"pda_mode": "mathlib_direct"`) so legitimate 3-line Mathlib proofs aren't flagged as skipped reasoning.
- **Transitive local-helper expansion in `AuditLib.lean`:**
  - Upgrade `#dump_const_deps` to recursively traverse private/helper constants within the *same proof module* (stopping at other public `Paper.Proofs.*` theorem boundaries).
  - **Benefit:** Refactoring a long proof into clean private helper lemmas still reports the true upstream DAG lemmas used, eliminating false "skipped lemma" warnings.

### Modification F — Shared Helper Library & Resource-Aware Parallelism
*Addresses Weakness #6 (RAM Saturation & Helper Duplication)*

- **Shared `Paper/Proofs/Common/` utility layer:** Allow provers (or Agent 08 during post-proof refactoring) to promote reusable domain lemmas and local `@[simp]` lemmas into an append-only `Paper/Proofs/Common/` library indexed for subsequent frontier agents—reducing duplicated glue code across parallel provers.
- **Resource-aware DAG scheduler:**
  - Cap parallel prover workers (`--max-workers N`) based on host RAM when Mathlib is enabled (e.g., 1 worker per 6–8 GB free RAM).
  - Share read-only prebuilt Mathlib `.lake/packages/mathlib/.lake/build` caches across git worktrees via symlinks or shared `LAKE_CACHE` rather than rebuilding per worktree.

### Modification G — Risk-Prioritized Gate 3 Review & Automated Scaffolding
*Addresses Weakness #7 (Human Review & Plumbing Overhead)*

- **Risk-ranked `signoff_sheet.md`:** Sort Gate 3 review items automatically by priority:
  1. Custom `Defs.lean` definitions & `ExternalHypotheses.lean` bundles.
  2. `tier: "main"` theorems and any node flagged by Agent 04's silent-trap checklist (`ℕ` subtraction, division, `sSup`/`tsum`/`∫`).
  3. `tier: "core"` lemmas.
  4. `tier: "glue"` lemmas (collapsed summary table by default).
- **Auto-generate `FinalAudit.lean`:** Add a `python3 -m harness.cli sync-audit` command that deterministically regenerates `Paper/Verification/FinalAudit.lean` directly from `blueprint/dag.json`, removing manual sync errors.

---

## 3. Updated v2 Execution Pipeline Overview

```text
Phase 1: Blueprint Architect  ──► dag.json (with node `tier`) + content.tex  ──► [Gate 1: validate-dag]
                                                                                         │
Phase 2: Mathlib Cartographer ──► DDR + Defs + Bundled ExternalAssumptions + Specs       │
                                                                                         ▼
Phase 2.5: Prototype Spike    ──► Stress-test 2–3 core proofs in Paper/Spike/ ──► Refine Defs if needed
                                  (delete Paper/Spike/ once ergonomic)
                                                                                         │
Phase 3: Independent Audit    ──► Dual-model Faithfulness Audit (main/core)              │
       + Tiered Non-Vacuity   ──► Shared fixtures + concrete main witnesses              │
                              ──► Risk-ranked signoff_sheet.md ──► [Gate 3: Human Sign-Off & Freeze]
                                                                                         │
Phase 4: DAG Frontier Swarm   ──► RAM-capped parallel provers + Paper/Proofs/Common/     │
       + Tiered PDA           ──► Strict PDA on main/core; idiomatic Mathlib on glue     │
       + Controlled RFC       ──► `amend` workflow if genuine paper gap arises           │
                                                                                         ▼
Phase 5: Automated FinalAudit ──► sync-audit + lake build + transitive dep diff + #audit_axioms
```

---

## 4. Recommended Implementation Roadmap for This Repository

Ordered by highest impact-to-effort ratio:

1. **Upgrade `#dump_const_deps` in `Paper/Verification/AuditLib.lean`** to walk same-module private helper lemmas transitively (eliminates false dependency warnings immediately).
2. **Add `python3 -m harness.cli sync-audit`** to auto-generate `Paper/Verification/FinalAudit.lean` from `blueprint/dag.json` (removes manual registration drift).
3. **Add `tier` (`main` / `core` / `glue`) to `blueprint/dag.json`** and update `harness/audit.py` + `render-signoff` to support tiered PDA strictness, tiered non-vacuity, and risk-ranked Gate 3 sign-off sheets.
4. **Add `Paper/ExternalHypotheses.lean` typeclass-bundle template** (`class SecXExternalAssumptions`) for citation-heavy papers.
5. **Add `Phase 2.5 Prototype Spike` instructions** to `agents/README.md` and `HOW_TO_USE.md`, plus `#dump_type_fingerprint` support for data-carrying `construction` nodes.
