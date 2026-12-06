# Amendment Request (Controlled Unfreeze RFC)

> Prover agents are **mechanically forbidden** from editing `Paper/Defs.lean`,
> `Paper/ExternalHypotheses.lean`, or `Paper/Statements/`.
> If a frozen statement is genuinely unprovable as stated (e.g., paper typo, missing
> measurability/nonemptiness assumption, or Lean representation defect), fill out this RFC
> and halt work on the node until the Faithfulness Auditor and Human Reviewer approve it.

## Metadata
- **RFC ID:** `RFC-0001`
- **Target DAG Node ID:** `<node_id>`
- **Filing Agent:** `<PDA Strategist / Tactic Prover>`
- **Date:** `<YYYY-MM-DD>`

## 1. Evidence of Unprovability / Blocking Failure
- **Exact Lean Goal or Counterexample:**
  ```lean
  -- Paste exact failing goal state or formal counterexample proving ¬<Spec>
  ```
- **Why no proof exists under the frozen statement:**
  _[Explain precisely whether this is a paper typo, an unstated standing assumption, or a Lean encoding bug.]_

## 2. Proposed Statement / Definition Diff
```diff
- def Example_Spec : Prop := ...
+ def Example_Spec : Prop := ...
```

## 3. Impact & Blast Radius
- **Downstream DAG nodes invalidated to `stale`:** _[Run `harness` blast-radius check]_
- **Non-vacuity check still holds?** `[ ] Yes (updated witness attached)`

## 4. Approval & Re-Freeze Command
- **Independent Faithfulness Auditor Verdict:** `[ ] Approve  [ ] Reject`
- **Human Sign-Off:** `[ ] Approve  [ ] Reject`
- **Command to execute upon approval:**
  ```bash
  python3 -m harness.cli amend \
    --node "<node_id>" \
    --reason "<one-line reason>" \
    --diff "<one-line diff summary>" \
    --approver "<reviewer>" \
    --readonly
  ```
