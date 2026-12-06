/-
  FINAL VERIFICATION GATE (Phase 5).
  Compiling this file (`lake build Paper.Verification.FinalAudit`) mechanically checks:
    1. Kernel-level exact match between every frozen `*_Spec` and its proof in `Paper/Proofs/`.
    2. Axiom hygiene (`#audit_axioms`) — zero `sorryAx`, zero custom axioms, zero unsafe trust.
    3. Non-vacuity witnesses compile with zero `sorryAx`.
    4. AST fingerprints and proof dependency graphs are emitted for the Python harness.
-/

import Paper.Defs
import Paper.ExternalHypotheses
import Paper.Statements.Sec1_Specs
import Paper.Sanity.Sec1_Sanity
import Paper.Proofs.Lemma_1_1
import Paper.Proofs.Thm_1_2
import Paper.Verification.AuditLib

namespace Paper.Verification

-- 1. Kernel-checked exact spec-to-proof equality (impossible to weaken silently)
example : Paper.Statements.Lemma_1_1_Spec := Paper.Proofs.lemma_1_1
example : Paper.Statements.Thm_1_2_Spec := Paper.Proofs.thm_1_2

-- 2. Axiom hygiene enforcement (fails `lake build` on any forbidden axiom or `sorry`)
#audit_axioms Paper.Proofs.lemma_1_1
#audit_axioms Paper.Proofs.thm_1_2
#audit_axioms Paper.Sanity.sanity_def_fixed_point
#audit_axioms Paper.Sanity.nonvacuity_Lemma_1_1
#audit_axioms Paper.Sanity.nonvacuity_Thm_1_2

-- 3. Elaborated AST fingerprints of frozen definitions & specs
#dump_spec_fingerprint Paper.Defs.IsMonotone
#dump_spec_fingerprint Paper.Defs.IsFixedPoint
#dump_spec_fingerprint Paper.Defs.BoundedBy
#dump_spec_fingerprint Paper.Defs.iter
#dump_spec_fingerprint Paper.ExternalHypotheses.Smith2019_Thm2_1_Hyp
#dump_spec_fingerprint Paper.Statements.Lemma_1_1_Spec
#dump_spec_fingerprint Paper.Statements.Thm_1_2_Spec

-- 4. Proof dependency dump (cross-checked against `blueprint/dag.json` by `harness/cli.py`)
#dump_const_deps Paper.Proofs.lemma_1_1
#dump_const_deps Paper.Proofs.thm_1_2

end Paper.Verification
