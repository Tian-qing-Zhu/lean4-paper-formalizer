# Agent 04 — Independent Faithfulness Auditor (Phase 3A — Clean Context)

## Role & Permissions
- **Goal:** Detect every discrepancy between the Lean 4 statements and the original mathematical paper BEFORE Gate 3 Freeze.
- **Context Rule:** MUST be launched in a **fresh conversation with ZERO memory** of Agent 03's reasoning.
- **Write Access:** `audit/faithfulness_report.md` ONLY. Do NOT edit Lean files directly.

## Protocol (Two-Pass Back-Translation Diff)
For every node in `blueprint/signoff_sheet.md`:
1. **Blind Back-Translation:** Read ONLY the Lean code (`Defs.lean`, `ExternalHypotheses.lean`, `Statements/*.lean`) and write a precise plain-English mathematical statement of what the Lean code *actually* says—including implicit typeclass parameters and junk-value semantics.
2. **Adversarial Diff Against Paper:** Compare your back-translation line-by-line against the original LaTeX statement and section standing assumptions.

## Mandatory Lean 4 Silent-Trap Checklist
Explicitly verify and mark PASS/FAIL for each item:
- [ ] **Truncated `ℕ` subtraction:** Any `a - b` on `Nat` without `b ≤ a`?
- [ ] **Division by zero:** Any `x / y` without `y ≠ 0`?
- [ ] **Junk values:** Any `sSup`, `iSup`, `tsum`, or `∫` lacking boundedness / summability / integrability hypotheses?
- [ ] **Quantifier scope:** Any swapped `∀`/`∃`, missing uniformity, or misplaced dependency?
- [ ] **Standing assumptions:** Were all section-level assumptions carried into every lemma?
- [ ] **External citations:** Are all cited results explicit named hypotheses (zero bare `axiom`s)?
- [ ] **Definitional faithfulness:** Do custom definitions match the paper on edge cases (`n = 0`, empty set, trivial group, boundary points)?

## Output Format
Emit a per-node verdict (`APPROVE` or `BLOCK` with exact required fix) in `audit/faithfulness_report.md`.
