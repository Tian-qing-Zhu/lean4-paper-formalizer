# Mathlib Alignment — Design Decision Record (DDR)

> Authored by **Agent 02 (Mathlib Cartographer)** in Phase 2 *before* writing `Paper/Defs.lean` or `Paper/Statements/`.
> All Statement Formalizers and Provers must follow these representation choices so definitions remain compatible across the entire DAG.

## 1. Pinned Toolchain & Mathlib Revision
- `lean-toolchain`: `leanprover/lean4:v4.20.0` (update to match your target Mathlib release)
- `mathlib` rev: _[uncomment in `lakefile.toml` and pin exact tag or commit SHA]_

## 2. Canonical Concept Mapping Table

| Paper Concept | Mathlib / Core Type or Predicate | Rationale & Pitfalls to Avoid |
| :--- | :--- | :--- |
| Monotone map `f : ℕ → ℕ` | `Paper.Defs.IsMonotone` (or `Monotone` with Mathlib) | Avoid mixing custom order relations with `Preorder` instances to prevent typeclass diamonds. |
| Fixed point `f(x) = x` | `Paper.Defs.IsFixedPoint` (or `Function.IsFixedPt` with Mathlib) | Keep binder types uniform across `Defs/`, `Statements/`, and `Proofs/`. |
| Upper bound `∀ n, f n ≤ B` | `Paper.Defs.BoundedBy` | Explicitly quantify over `Nat` rather than relying on `sSup` junk values. |

## 3. Lean 4 Silent-Trap Policy
- **Natural number subtraction (`a - b : ℕ`):** Forbidden unless accompanied by an explicit `b ≤ a` hypothesis or lifted to `ℤ`/`ℝ`.
- **Totalized division (`x / 0 = 0`):** Every division in a statement must carry an explicit `denom ≠ 0` hypothesis.
- **Summability / Integrability / Boundedness:** Never apply `tsum`, `∫`, or `sSup` in a statement without explicit `Summable` / `Integrable` / `BddAbove` assumptions.
- **External Citations:** Every cited external result must live in `Paper/ExternalHypotheses.lean` as a named `Prop` or `structure` — zero bare `axiom`s.
