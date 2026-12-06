"""End-to-end unit tests for the Lean 4 paper formalization verification harness."""

from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from harness.audit import (
    apply_amendment,
    audit_static,
    render_signoff_sheet,
    strip_lean_comments_and_strings,
)
from harness.config import default_root
from harness.dag import compute_frontier, load_dag, save_dag, validate_dag
from harness.freeze import create_freeze_lock, verify_freeze_lock


class HarnessTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmpdir.name) / "repo"
        shutil.copytree(
            default_root(),
            self.repo,
            ignore=shutil.ignore_patterns(".git", ".lake", "__pycache__", "*.pyc"),
        )
        # Ensure fresh freeze lock in temp copy
        create_freeze_lock(self.repo, note="Test initial freeze")

    def tearDown(self) -> None:
        self.tmpdir.cleanup()

    def test_starter_repo_passes_all_deterministic_gates(self) -> None:
        dag_res = validate_dag(self.repo)
        self.assertTrue(dag_res.ok, f"DAG errors: {dag_res.errors}")
        self.assertEqual(len(dag_res.layers), 3)

        frz_res = verify_freeze_lock(self.repo)
        self.assertTrue(frz_res.ok, f"Freeze violations: {frz_res.violations}")

        stat_res = audit_static(self.repo, strict_pda=True)
        self.assertTrue(stat_res.ok, f"Static audit errors: {stat_res.errors}")

    def test_comment_stripper_handles_nested_block_comments_and_strings(self) -> None:
        src = (
            '/- outer /- nested sorry axiom -/ still comment sorry -/\n'
            '-- line comment with sorry and admit\n'
            'def s := "sorry axiom"\n'
            'theorem real : True := by sorry\n'
        )
        cleaned = strip_lean_comments_and_strings(src)
        lines = cleaned.splitlines()
        self.assertNotIn("sorry", lines[0])
        self.assertNotIn("sorry", lines[1])
        self.assertNotIn("sorry", lines[2])
        self.assertIn("sorry", lines[3])

    def test_dag_detects_cycle(self) -> None:
        dag = load_dag(self.repo)
        for node in dag["nodes"]:
            if node["id"] == "lem:orbit_nondecreasing":
                node["uses"].append("thm:bounded_fixed_point")
        save_dag(self.repo, dag)
        res = validate_dag(self.repo)
        self.assertFalse(res.ok)
        self.assertTrue(any("Cycle detected" in e for e in res.errors))

    def test_dag_detects_tex_uses_mismatch(self) -> None:
        tex_path = self.repo / "blueprint" / "src" / "content.tex"
        tex = tex_path.read_text(encoding="utf-8").replace(
            "\\uses{def:monotone, def:iter}",
            "\\uses{def:monotone}",
        )
        tex_path.write_text(tex, encoding="utf-8")
        res = validate_dag(self.repo)
        self.assertFalse(res.ok)
        self.assertTrue(any("Dependency mismatch" in e for e in res.errors))

    def test_freeze_detects_unauthorized_statement_tampering(self) -> None:
        spec_file = self.repo / "Paper" / "Statements" / "Sec1_Specs.lean"
        spec_file.write_text(
            spec_file.read_text(encoding="utf-8") + "\n-- sneaky change\n",
            encoding="utf-8",
        )
        res = verify_freeze_lock(self.repo)
        self.assertFalse(res.ok)
        self.assertTrue(any("Sec1_Specs.lean" in v for v in res.violations))

    def test_freeze_allows_dag_status_progress_without_breaking_lock(self) -> None:
        dag = load_dag(self.repo)
        for node in dag["nodes"]:
            if node["id"] == "lem:orbit_nondecreasing":
                node["status"] = "verified"
        save_dag(self.repo, dag)
        res = verify_freeze_lock(self.repo)
        self.assertTrue(res.ok, f"Unexpected freeze violation: {res.violations}")

    def test_static_audit_catches_sorry_and_bare_axiom(self) -> None:
        proof_file = self.repo / "Paper" / "Proofs" / "Lemma_1_1.lean"
        proof_file.write_text(
            proof_file.read_text(encoding="utf-8") + "\ntheorem cheat : True := by sorry\n",
            encoding="utf-8",
        )
        ext_file = self.repo / "Paper" / "ExternalHypotheses.lean"
        ext_file.write_text(
            ext_file.read_text(encoding="utf-8") + "\naxiom hidden_magic : True\n",
            encoding="utf-8",
        )
        res = audit_static(self.repo)
        self.assertFalse(res.ok)
        self.assertTrue(any("forbidden construct `sorry`" in e for e in res.errors))
        self.assertTrue(any("forbidden construct `bare_axiom`" in e for e in res.errors))

    def test_frontier_computes_ready_nodes_topologically(self) -> None:
        dag = load_dag(self.repo)
        for node in dag["nodes"]:
            if node["id"] in {"lem:orbit_nondecreasing", "thm:bounded_fixed_point"}:
                node["status"] = "frozen"
        save_dag(self.repo, dag)

        # Only Lemma 1.1 is ready initially (Thm 1.2 depends on Lemma 1.1)
        f1 = [n["id"] for n in compute_frontier(self.repo)]
        self.assertEqual(f1, ["lem:orbit_nondecreasing"])

        # Once Lemma 1.1 is proved, Thm 1.2 enters the frontier
        for node in dag["nodes"]:
            if node["id"] == "lem:orbit_nondecreasing":
                node["status"] = "proved"
        save_dag(self.repo, dag)
        f2 = [n["id"] for n in compute_frontier(self.repo)]
        self.assertEqual(f2, ["thm:bounded_fixed_point"])

    def test_amendment_invalidates_downstream_and_refreezes(self) -> None:
        before_ver = json.loads(
            (self.repo / "harness" / "freeze.lock.json").read_text(encoding="utf-8")
        )["freeze_version"]
        info = apply_amendment(
            self.repo,
            node_id="lem:orbit_nondecreasing",
            reason="Test RFC amendment",
            diff_summary="Adjusted bound hypothesis",
            approver="test-reviewer",
            refreeze=True,
        )
        self.assertEqual(info["impacted"], ["thm:bounded_fixed_point"])
        self.assertIn("lem:orbit_nondecreasing", info["stale_marked"])
        self.assertIn("thm:bounded_fixed_point", info["stale_marked"])
        self.assertEqual(info["freeze_version"], before_ver + 1)

        dev_text = (self.repo / "audit" / "deviations.md").read_text(encoding="utf-8")
        self.assertIn("lem:orbit_nondecreasing", dev_text)
        self.assertIn("test-reviewer", dev_text)

        self.assertTrue(verify_freeze_lock(self.repo).ok)

    def test_render_signoff_sheet_includes_all_nodes(self) -> None:
        out = render_signoff_sheet(self.repo)
        text = out.read_text(encoding="utf-8")
        self.assertIn("Paper.Statements.Thm_1_2_Spec", text)
        self.assertIn("Smith2019_Thm2_1_Hyp", text)
        self.assertIn("def Thm_1_2_Spec : Prop :=", text)


if __name__ == "__main__":
    unittest.main()
