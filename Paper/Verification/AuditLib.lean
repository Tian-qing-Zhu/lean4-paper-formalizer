/-
  DETERMINISTIC LEAN 4 META-AUDIT LIBRARY.
  Provides compile-time commands used by `Paper/Verification/FinalAudit.lean` and
  the Python harness to enforce:
    1. Axiom hygiene (`#audit_axioms`) — fails elaboration if `sorryAx`, custom axioms,
       or compiler-trust axioms appear.
    2. Spec AST fingerprinting (`#dump_spec_fingerprint`) — emits canonical type/value
       metadata from the compiled Lean environment for mechanical freeze checks.
    3. Actual dependency extraction (`#dump_const_deps`) — emits direct constant
       dependencies used in a proof so the harness can cross-check against `blueprint/dag.json`.
-/

import Lean

namespace Paper.Verification

open Lean Elab Command

/-- Standard Lean foundational axioms allowed in finalized paper proofs. -/
def allowedAxioms : Array Name :=
  #[``propext, ``Classical.choice, ``Quot.sound]

/--
  `#audit_axioms <decl>`
  Compile-time gate: collects all transitive axioms used by `<decl>` via
  `Lean.collectAxioms` and aborts compilation (`throwError`) if any axiom
  outside `allowedAxioms` is present (including `sorryAx`, custom `axiom`,
  `Lean.ofReduceBool`, or `Lean.trustCompiler`).
-/
elab "#audit_axioms " id:ident : command => do
  let declName ← liftCoreM (realizeGlobalConstNoOverload id)
  let axioms ← collectAxioms declName
  let mut forbidden : Array Name := #[]
  for ax in axioms do
    if !allowedAxioms.contains ax then
      forbidden := forbidden.push ax
  if !forbidden.isEmpty then
    throwError m!"[AXIOM_AUDIT_FAIL] `{declName}` depends on forbidden axioms: {forbidden.toList}"
  logInfo m!"[AXIOM_AUDIT_OK] {declName} axioms={axioms.toList}"

/--
  `#dump_spec_fingerprint <decl>`
  Emits the elaborated universe params, type expression, and definition value
  (if any) for `<decl>`, allowing the Python harness to hash the true Lean AST
  rather than relying only on source-text hashes.
-/
elab "#dump_spec_fingerprint " id:ident : command => do
  let declName ← liftCoreM (realizeGlobalConstNoOverload id)
  let env ← getEnv
  let some cinfo := env.find? declName
    | throwError m!"[FINGERPRINT_FAIL] Constant `{declName}` not found in environment."
  let typeStr := (toString cinfo.type).replace "\n" " "
  let valStr :=
    match cinfo.value? (allowOpaque := true) with
    | some v => (toString v).replace "\n" " "
    | none => "<no-value>"
  logInfo m!"[SPEC_FINGERPRINT] name={declName} | levels={cinfo.levelParams} | type={typeStr} | value={valStr}"

/--
  `#dump_const_deps <decl>`
  Emits all `Paper.*` constants directly referenced in the value/type of `<decl>`
  so the harness can verify that the actual proof graph matches `blueprint/dag.json`.
-/
elab "#dump_const_deps " id:ident : command => do
  let declName ← liftCoreM (realizeGlobalConstNoOverload id)
  let env ← getEnv
  let some cinfo := env.find? declName
    | throwError m!"[DEPS_FAIL] Constant `{declName}` not found in environment."
  let mut used : Array Name := cinfo.type.getUsedConstants
  if let some v := cinfo.value? (allowOpaque := true) then
    used := used ++ v.getUsedConstants
  let mut paperDeps : Array Name := #[]
  for u in used do
    if u.toString.startsWith "Paper." && u != declName && !paperDeps.contains u then
      paperDeps := paperDeps.push u
  logInfo m!"[PROOF_DEPS] {declName} -> {paperDeps.toList}"

end Paper.Verification
