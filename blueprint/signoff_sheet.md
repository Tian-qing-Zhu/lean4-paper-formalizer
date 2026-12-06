# Gate 3 Statement Sign-Off Sheet — Starter Example: Monotone Orbit Stabilization & Bounded Fixed Points

> **Protocol:** Review every item below BEFORE running `python3 -m harness.cli freeze`.
> Prover agents are mechanically forbidden from modifying any frozen definition or `*_Spec`.

## Standing Assumptions by Section

- **Section 1:** f : Nat -> Nat is a monotone function (IsMonotone f)

## Summary Matrix

| Node ID | Kind | Paper Ref | Lean Spec | Uses | Non-Vacuity | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `def:monotone` | definition | Definition 1.1 | `Paper.Defs.IsMonotone` | — | — | `frozen` |
| `def:fixed_point` | definition | Definition 1.2 | `Paper.Defs.IsFixedPoint` | — | — | `frozen` |
| `def:bounded_by` | definition | Definition 1.3 | `Paper.Defs.BoundedBy` | — | — | `frozen` |
| `def:iter` | definition | Definition 1.4 | `Paper.Defs.iter` | — | — | `frozen` |
| `ext:smith_2019_thm2_1` | external_hypothesis | Cited Theorem (Smith 2019, Thm 2.1) | `Paper.ExternalHypotheses.Smith2019_Thm2_1_Hyp` | def:monotone, def:bounded_by, def:iter | — | `frozen` |
| `lem:orbit_nondecreasing` | lemma | Lemma 1.1 | `Paper.Statements.Lemma_1_1_Spec` | def:monotone, def:iter | `Paper.Sanity.nonvacuity_Lemma_1_1` | `proved` |
| `thm:bounded_fixed_point` | theorem | Theorem 1.2 | `Paper.Statements.Thm_1_2_Spec` | def:monotone, def:fixed_point, def:bounded_by, ext:smith_2019_thm2_1, lem:orbit_nondecreasing | `Paper.Sanity.nonvacuity_Thm_1_2` | `proved` |

## Side-by-Side Faithfulness Inspection

### `def:monotone` — Definition 1.1 (`definition`)

- **Paper Statement:** A function f : N -> N is monotone if m <= n implies f(m) <= f(n).
- **Standing Assumptions:** None
- **Lean Source (`Paper/Defs.lean`):**

```lean
/-- [Paper Def 1.1] A function `f : Nat → Nat` is monotone if `m ≤ n → f m ≤ f n`. -/
def IsMonotone (f : Nat → Nat) : Prop :=
  ∀ ⦃m n : Nat⦄, m ≤ n → f m ≤ f n
```

- **Independent Back-Translation Diff:** _[Filled by Faithfulness Auditor in clean context]_
- **Gate 3 Sign-Off:** `[ ] Approved for Freeze`

### `def:fixed_point` — Definition 1.2 (`definition`)

- **Paper Statement:** A natural number x is a fixed point of f if f(x) = x.
- **Standing Assumptions:** None
- **Lean Source (`Paper/Defs.lean`):**

```lean
/-- [Paper Def 1.2] `x` is a fixed point of `f` if `f x = x`. -/
def IsFixedPoint (f : Nat → Nat) (x : Nat) : Prop :=
  f x = x
```

- **Independent Back-Translation Diff:** _[Filled by Faithfulness Auditor in clean context]_
- **Gate 3 Sign-Off:** `[ ] Approved for Freeze`

### `def:bounded_by` — Definition 1.3 (`definition`)

- **Paper Statement:** A function f : N -> N is bounded above by B if f(n) <= B for every n in N.
- **Standing Assumptions:** None
- **Lean Source (`Paper/Defs.lean`):**

```lean
/-- [Paper Def 1.3] `B` is an upper bound for the range of `f`. -/
def BoundedBy (f : Nat → Nat) (B : Nat) : Prop :=
  ∀ n : Nat, f n ≤ B
```

- **Independent Back-Translation Diff:** _[Filled by Faithfulness Auditor in clean context]_
- **Gate 3 Sign-Off:** `[ ] Approved for Freeze`

### `def:iter` — Definition 1.4 (`definition`)

- **Paper Statement:** The k-fold iterate iter(f, k, x) is defined recursively by iter(f, 0, x) = x and iter(f, k + 1, x) = f(iter(f, k, x)).
- **Standing Assumptions:** None
- **Lean Source (`Paper/Defs.lean`):**

```lean
/-- [Paper Def 1.4] `k`-fold iterate of `f` starting from `x`. -/
def iter (f : Nat → Nat) : Nat → Nat → Nat
  | 0, x => x
  | k + 1, x => f (iter f k x)
```

- **Independent Back-Translation Diff:** _[Filled by Faithfulness Auditor in clean context]_
- **Gate 3 Sign-Off:** `[ ] Approved for Freeze`

### `ext:smith_2019_thm2_1` — Cited Theorem (Smith 2019, Thm 2.1) (`external_hypothesis`)

- **Paper Statement:** If f : N -> N is monotone and bounded above by B, then there exists k <= B such that iter(f, k + 1, 0) = iter(f, k, 0).
- **Standing Assumptions:** f : Nat -> Nat is a monotone function (IsMonotone f)
- **External Citation (Explicit Hypothesis):** J. Smith (2019), Orbit Stabilization of Bounded Monotone Maps, Theorem 2.1.
- **Lean Source (`Paper/ExternalHypotheses.lean`):**

```lean
/--
  [External Citation: Smith (2019), Theorem 2.1]
  Every monotone function `f : Nat → Nat` bounded above by `B` stabilizes along
  the orbit `iter f k 0` at some index `k ≤ B`.

  NOTE: Declared as an explicit hypothesis `Prop` (not a Lean `axiom`), so every
  downstream theorem visibly carries this external citation in its signature
  until/unless it is later promoted to an internally proved lemma.
-/
def Smith2019_Thm2_1_Hyp : Prop :=
  ∀ (f : Nat → Nat) (B : Nat),
    IsMonotone f →
    BoundedBy f B →
    ∃ k : Nat, k ≤ B ∧ iter f (k + 1) 0 = iter f k 0
```

- **Independent Back-Translation Diff:** _[Filled by Faithfulness Auditor in clean context]_
- **Gate 3 Sign-Off:** `[ ] Approved for Freeze`

### `lem:orbit_nondecreasing` — Lemma 1.1 (`lemma`)

- **Paper Statement:** If f : N -> N is monotone, then iter(f, k, 0) <= iter(f, k + 1, 0) for all k in N.
- **Standing Assumptions:** f : Nat -> Nat is a monotone function (IsMonotone f)
- **Lean Source (`Paper/Statements/Sec1_Specs.lean`):**

```lean
/--
  [Paper Lemma 1.1]
  Standing assumptions (§1): `f : Nat → Nat` is monotone (`IsMonotone f`).
  Claim: For all `k : Nat`, the orbit starting at `0` is nondecreasing:
  `iter f k 0 ≤ iter f (k + 1) 0`.
-/
def Lemma_1_1_Spec : Prop :=
  ∀ (f : Nat → Nat),
    IsMonotone f →
    ∀ k : Nat, iter f k 0 ≤ iter f (k + 1) 0
```

- **Independent Back-Translation Diff:** _[Filled by Faithfulness Auditor in clean context]_
- **Gate 3 Sign-Off:** `[ ] Approved for Freeze`

### `thm:bounded_fixed_point` — Theorem 1.2 (`theorem`)

- **Paper Statement:** Assuming Smith (2019) Theorem 2.1, every monotone function f : N -> N bounded above by B admits a fixed point x <= B.
- **Standing Assumptions:** f : Nat -> Nat is a monotone function (IsMonotone f)
- **Lean Source (`Paper/Statements/Sec1_Specs.lean`):**

```lean
/--
  [Paper Theorem 1.2]
  Standing assumptions (§1): `f : Nat → Nat` is monotone and bounded above by `B`.
  External dependency: `Smith2019_Thm2_1_Hyp`.
  Claim: `f` admits a fixed point `x ≤ B`.
-/
def Thm_1_2_Spec : Prop :=
  Smith2019_Thm2_1_Hyp →
  ∀ (f : Nat → Nat) (B : Nat),
    IsMonotone f →
    BoundedBy f B →
    ∃ x : Nat, x ≤ B ∧ IsFixedPoint f x
```

- **Independent Back-Translation Diff:** _[Filled by Faithfulness Auditor in clean context]_
- **Gate 3 Sign-Off:** `[ ] Approved for Freeze`
