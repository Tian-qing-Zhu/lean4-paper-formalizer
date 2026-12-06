"""Static hygiene auditor, Lean verification runner, sign-off renderer, and RFC amendments."""

from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import (
    ALLOWED_AXIOMS,
    FORBIDDEN_PROOF_PATTERNS,
    FORBIDDEN_STATEMENT_PATTERNS,
    PROVED_KINDS,
)
from .dag import downstream_blast_radius, load_dag, save_dag
from .freeze import create_freeze_lock, set_frozen_readonly, verify_freeze_lock


@dataclass
class AuditReport:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    info: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def strip_lean_comments_and_strings(source: str) -> str:
    """
    Strip Lean 4 `--` line comments, nested `/- ... -/` block comments,
    and string literals while preserving line numbers so line-anchored checks work.
    """
    out: list[str] = []
    i = 0
    n = len(source)
    block_depth = 0
    in_string = False

    while i < n:
        ch = source[i]
        nxt = source[i + 1] if i + 1 < n else ""

        if block_depth > 0:
            if ch == "/" and nxt == "-":
                block_depth += 1
                out.append("  ")
                i += 2
            elif ch == "-" and nxt == "/":
                block_depth -= 1
                out.append("  ")
                i += 2
            elif ch == "\n":
                out.append("\n")
                i += 1
            else:
                out.append(" ")
                i += 1
            continue

        if in_string:
            if ch == "\\" and i + 1 < n:
                out.append("  ")
                i += 2
            elif ch == '"':
                in_string = False
                out.append(" ")
                i += 1
            elif ch == "\n":
                out.append("\n")
                i += 1
            else:
                out.append(" ")
                i += 1
            continue

        if ch == "/" and nxt == "-":
            block_depth = 1
            out.append("  ")
            i += 2
        elif ch == "-" and nxt == "-":
            while i < n and source[i] != "\n":
                out.append(" ")
                i += 1
        elif ch == '"':
            in_string = True
            out.append(" ")
            i += 1
        else:
            out.append(ch)
            i += 1

    return "".join(out)


def _scan_patterns(
    file_path: Path, root: Path, patterns: list[tuple[str, str]]
) -> list[str]:
    raw = file_path.read_text(encoding="utf-8")
    cleaned = strip_lean_comments_and_strings(raw)
    rel = file_path.relative_to(root).as_posix()
    findings: list[str] = []
    for label, regex in patterns:
        compiled = re.compile(regex, re.MULTILINE)
        for m in compiled.finditer(cleaned):
            line_no = cleaned.count("\n", 0, m.start()) + 1
            findings.append(f"{rel}:{line_no}: forbidden construct `{label}` ({m.group(0).strip()})")
    return findings


def audit_static(root: Path, *, strict_pda: bool = False) -> AuditReport:
    """
    Deterministic static audit (runs even without a Lean compiler):
      1. Scans Statements/Defs/ExternalHypotheses for bare `axiom` / `unsafe`.
      2. Scans Proofs/ and Sanity/ for `sorry`, `admit`, `axiom`, `native_decide`, `unsafe`, `partial`.
      3. Verifies every proved-kind DAG node has a non-vacuity declaration in `Paper/Sanity/`.
      4. Verifies every proved-kind DAG node has BOTH a kernel spec-check (`example : Spec := proof`)
         AND `#audit_axioms <proof>` in `Paper/Verification/FinalAudit.lean`.
      5. Checks PDA structure (`have` step blocks / `-- [PDA Step`) in proof files.
    """
    root = root.resolve()
    report = AuditReport()
    dag = load_dag(root)

    # 1. Statement-layer hygiene
    stmt_files = [
        p
        for pat in ("Paper/Defs.lean", "Paper/ExternalHypotheses.lean", "Paper/Statements/**/*.lean")
        for p in root.glob(pat)
        if p.is_file()
    ]
    for path in sorted(set(stmt_files)):
        report.errors.extend(_scan_patterns(path, root, FORBIDDEN_STATEMENT_PATTERNS))

    # 2. Proof & Sanity hygiene
    proof_and_sanity = [
        p
        for pat in ("Paper/Proofs/**/*.lean", "Paper/Sanity/**/*.lean")
        for p in root.glob(pat)
        if p.is_file()
    ]
    for path in sorted(set(proof_and_sanity)):
        report.errors.extend(_scan_patterns(path, root, FORBIDDEN_PROOF_PATTERNS))

    # 3. Non-vacuity coverage check
    sanity_corpus = "\n".join(
        strip_lean_comments_and_strings(p.read_text(encoding="utf-8"))
        for p in sorted(root.glob("Paper/Sanity/**/*.lean"))
        if p.is_file()
    )

    # 4. FinalAudit coverage check
    final_audit_path = root / "Paper" / "Verification" / "FinalAudit.lean"
    if not final_audit_path.exists():
        report.errors.append("Missing Paper/Verification/FinalAudit.lean.")
        final_audit_clean = ""
    else:
        final_audit_clean = strip_lean_comments_and_strings(
            final_audit_path.read_text(encoding="utf-8")
        )

    for node in dag.get("nodes", []):
        nid = node["id"]
        kind = node["kind"]
        if kind not in PROVED_KINDS:
            continue

        # Check non-vacuity witness exists in Paper/Sanity/
        nv_decl = node.get("nonvacuity_decl")
        if not nv_decl:
            report.errors.append(f"Node '{nid}' missing 'nonvacuity_decl' in dag.json.")
        else:
            short_nv = nv_decl.split(".")[-1]
            if not re.search(rf"\b(?:theorem|lemma|example|def)\s+{re.escape(short_nv)}\b", sanity_corpus):
                report.errors.append(
                    f"Node '{nid}': non-vacuity declaration `{nv_decl}` not found in Paper/Sanity/."
                )

        # Check FinalAudit.lean has kernel spec-match and #audit_axioms
        spec = node["lean_spec"]
        proof = node["lean_proof"]
        if final_audit_clean:
            spec_match_re = re.compile(
                rf"example\s*:\s*{re.escape(spec)}\s*:=\s*{re.escape(proof)}\b"
            )
            if not spec_match_re.search(final_audit_clean):
                report.errors.append(
                    f"FinalAudit.lean missing kernel spec check: `example : {spec} := {proof}`"
                )
            axiom_re = re.compile(rf"#audit_axioms\s+{re.escape(proof)}\b")
            if not axiom_re.search(final_audit_clean):
                report.errors.append(
                    f"FinalAudit.lean missing axiom gate: `#audit_axioms {proof}`"
                )

        # Check PDA alignment markers in proof file (for proved/verified nodes)
        if node.get("status") in {"proved", "verified"}:
            proof_file = root / node["proof_file"]
            if not proof_file.exists():
                report.errors.append(f"Node '{nid}' proof file missing: {node['proof_file']}")
            else:
                raw_proof = proof_file.read_text(encoding="utf-8")
                clean_proof = strip_lean_comments_and_strings(raw_proof)
                has_have = bool(re.search(r"\bhave\b", clean_proof))
                has_pda_tag = "[PDA Step" in raw_proof
                if not has_have or not has_pda_tag:
                    msg = (
                        f"Node '{nid}' ({node['proof_file']}) lacks explicit PDA `have` step "
                        f"alignment (`have`={has_have}, `[PDA Step` tag={has_pda_tag})."
                    )
                    if strict_pda:
                        report.errors.append(msg)
                    else:
                        report.warnings.append(msg)

    if report.ok:
        report.info.append("Static hygiene, non-vacuity, and FinalAudit coverage checks passed.")
    return report


def audit_lean(root: Path) -> AuditReport:
    """
    Run Lean 4 compiler (`lake build` + `lake env lean Paper/Verification/FinalAudit.lean`),
    verify zero unauthorized axioms, verify AST fingerprints, and cross-check actual
    Lean dependencies against declared `blueprint/dag.json` `uses` edges.
    """
    root = root.resolve()
    report = AuditReport()

    try:
        build_proc = subprocess.run(
            ["lake", "build"],
            cwd=str(root),
            capture_output=True,
            text=True,
            check=False,
        )
    except FileNotFoundError:
        report.errors.append(
            "`lake` executable not found on PATH. Install elan/Lean 4 to run kernel verification."
        )
        return report

    if build_proc.returncode != 0:
        build_output = "\n".join(
            part for part in (build_proc.stdout.strip(), build_proc.stderr.strip()) if part
        )
        report.errors.append(
            f"`lake build` failed (exit {build_proc.returncode}):\n{build_output}"
        )
        return report

    audit_file = root / "Paper" / "Verification" / "FinalAudit.lean"
    eval_proc = subprocess.run(
        ["lake", "env", "lean", str(audit_file)],
        cwd=str(root),
        capture_output=True,
        text=True,
        check=False,
    )
    combined = eval_proc.stdout + "\n" + eval_proc.stderr
    if eval_proc.returncode != 0:
        report.errors.append(f"FinalAudit.lean failed elaboration:\n{combined}")
        return report

    # Parse [AXIOM_AUDIT_OK] and [PROOF_DEPS] lines
    axiom_ok: dict[str, set[str]] = {}
    proof_deps: dict[str, set[str]] = {}
    for line in combined.splitlines():
        m_ax = re.search(r"\[AXIOM_AUDIT_OK\]\s+(\S+)\s+axioms=\[(.*?)\]", line)
        if m_ax:
            decl = m_ax.group(1)
            axs = {a.strip() for a in m_ax.group(2).split(",") if a.strip()}
            axiom_ok[decl] = axs
            bad = axs - ALLOWED_AXIOMS
            if bad:
                report.errors.append(f"Declaration `{decl}` uses unauthorized axioms: {sorted(bad)}")
        m_dep = re.search(r"\[PROOF_DEPS\]\s+(\S+)\s+->\s+\[(.*?)\]", line)
        if m_dep:
            decl = m_dep.group(1)
            deps = {d.strip() for d in m_dep.group(2).split(",") if d.strip()}
            proof_deps[decl] = deps

    # Cross-check declared DAG internal lemma dependencies vs actual Lean proof deps
    dag = load_dag(root)
    by_id = {n["id"]: n for n in dag.get("nodes", [])}
    for node in dag.get("nodes", []):
        if node["kind"] not in PROVED_KINDS:
            continue
        proof_decl = node["lean_proof"]
        if proof_decl not in axiom_ok:
            report.errors.append(f"No [AXIOM_AUDIT_OK] output recorded for `{proof_decl}`.")
        if proof_decl in proof_deps:
            actual = proof_deps[proof_decl]
            for dep_id in node.get("uses", []):
                dep_node = by_id[dep_id]
                if dep_node["kind"] in PROVED_KINDS:
                    expected_dep_proof = dep_node["lean_proof"]
                    if expected_dep_proof not in actual:
                        report.warnings.append(
                            f"Possible skipped lemma: DAG says `{node['id']}` uses `{dep_id}` "
                            f"(`{expected_dep_proof}`), but `{proof_decl}` does not reference it directly."
                        )

    # Also verify freeze lock including AST fingerprints if present
    freeze_res = verify_freeze_lock(root, check_lean_ast=True)
    if not freeze_res.ok:
        report.errors.extend(freeze_res.violations)

    if report.ok:
        report.info.append(
            f"Lean kernel build, axiom audit ({len(axiom_ok)} decls), and freeze check passed."
        )
    return report


def _extract_lean_snippet(file_path: Path, decl_short_name: str) -> str:
    if not file_path.exists():
        return "-- [file not found]"
    lines = file_path.read_text(encoding="utf-8").splitlines()
    decl_re = re.compile(
        rf"^\s*(?:private\s+|protected\s+)?(?:def|structure|inductive|abbrev|theorem|lemma)\s+{re.escape(decl_short_name)}\b"
    )
    start_idx = None
    for idx, line in enumerate(lines):
        if decl_re.search(line):
            start_idx = idx
            break
    if start_idx is None:
        return f"-- [declaration `{decl_short_name}` not found in {file_path.name}]"

    # Walk backwards to include doc comment `/-- ... -/` if directly above
    doc_start = start_idx
    if start_idx > 0 and lines[start_idx - 1].strip().endswith("-/"):
        j = start_idx - 1
        while j >= 0:
            if lines[j].strip().startswith("/--"):
                doc_start = j
                break
            j -= 1

    # Walk forward until blank line or next top-level declaration / `end `
    end_idx = start_idx + 1
    while end_idx < len(lines):
        stripped = lines[end_idx].strip()
        if stripped == "" or stripped.startswith("end "):
            break
        end_idx += 1

    return "\n".join(lines[doc_start:end_idx])


def render_signoff_sheet(root: Path) -> Path:
    """Generate side-by-side Paper ↔ Lean sign-off sheet for Gate 3 human/auditor review."""
    root = root.resolve()
    dag = load_dag(root)
    out_path = root / "blueprint" / "signoff_sheet.md"

    lines: list[str] = [
        f"# Gate 3 Statement Sign-Off Sheet — {dag.get('paper_title', 'Untitled Paper')}",
        "",
        "> **Protocol:** Review every item below BEFORE running `python3 -m harness.cli freeze`.",
        "> Prover agents are mechanically forbidden from modifying any frozen definition or `*_Spec`.",
        "",
        "## Standing Assumptions by Section",
        "",
    ]
    for sec, assms in dag.get("standing_assumptions_by_section", {}).items():
        lines.append(f"- **Section {sec}:** " + "; ".join(assms))
    lines.append("")
    lines.append("## Summary Matrix")
    lines.append("")
    lines.append("| Node ID | Kind | Paper Ref | Lean Spec | Uses | Non-Vacuity | Status |")
    lines.append("| :--- | :--- | :--- | :--- | :--- | :--- | :--- |")
    for n in dag.get("nodes", []):
        uses_str = ", ".join(n.get("uses", [])) or "—"
        nv_str = f"`{n['nonvacuity_decl']}`" if n.get("nonvacuity_decl") else "—"
        lines.append(
            f"| `{n['id']}` | {n['kind']} | {n['paper_ref']} | `{n['lean_spec']}` | "
            f"{uses_str} | {nv_str} | `{n['status']}` |"
        )

    lines.append("")
    lines.append("## Side-by-Side Faithfulness Inspection")
    lines.append("")
    for n in dag.get("nodes", []):
        spec_file = root / n["spec_file"]
        short_name = n["lean_spec"].split(".")[-1]
        snippet = _extract_lean_snippet(spec_file, short_name)
        lines.extend(
            [
                f"### `{n['id']}` — {n['paper_ref']} (`{n['kind']}`)",
                "",
                f"- **Paper Statement:** {n.get('paper_statement', '_[fill in verbatim LaTeX/prose]_')}",
                f"- **Standing Assumptions:** {', '.join(n.get('standing_assumptions', [])) or 'None'}",
            ]
        )
        if n.get("citation"):
            lines.append(f"- **External Citation (Explicit Hypothesis):** {n['citation']}")
        lines.extend(
            [
                f"- **Lean Source (`{n['spec_file']}`):**",
                "",
                "```lean",
                snippet,
                "```",
                "",
                "- **Independent Back-Translation Diff:** _[Filled by Faithfulness Auditor in clean context]_",
                "- **Gate 3 Sign-Off:** `[ ] Approved for Freeze`",
                "",
            ]
        )

    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


def apply_amendment(
    root: Path,
    *,
    node_id: str,
    reason: str,
    diff_summary: str,
    approver: str,
    refreeze: bool = True,
    readonly: bool = False,
) -> dict[str, Any]:
    """
    Controlled Unfreeze / Amendment RFC workflow:
      1. Unlocks frozen files if read-only.
      2. Marks all downstream `proved`/`verified` nodes as `stale` in `dag.json`.
      3. Appends an auditable entry to `audit/deviations.md`.
      4. Optionally re-freezes `harness/freeze.lock.json`.
    """
    root = root.resolve()
    dag = load_dag(root)
    by_id = {n["id"]: n for n in dag.get("nodes", [])}
    if node_id not in by_id:
        raise ValueError(f"Unknown node id: '{node_id}'")

    set_frozen_readonly(root, readonly=False)

    impacted = downstream_blast_radius(dag, node_id)
    stale_marked: list[str] = []
    for nid in [node_id, *impacted]:
        if by_id[nid]["status"] in {"proved", "verified", "skeletonized"}:
            by_id[nid]["status"] = "stale"
            stale_marked.append(nid)
    save_dag(root, dag)

    dev_path = root / "audit" / "deviations.md"
    dev_path.parent.mkdir(parents=True, exist_ok=True)
    if not dev_path.exists():
        dev_path.write_text("# Deviation & Errata Log\n\n", encoding="utf-8")

    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    entry = (
        f"\n## RFC Amendment — `{node_id}` ({ts})\n\n"
        f"- **Approver:** {approver}\n"
        f"- **Reason / Blocking Evidence:** {reason}\n"
        f"- **Statement/Definition Diff:** {diff_summary}\n"
        f"- **Downstream Blast Radius:** {', '.join(f'`{x}`' for x in impacted) or 'None'}\n"
        f"- **Nodes Invalidated to `stale`:** {', '.join(f'`{x}`' for x in stale_marked) or 'None'}\n"
    )
    with dev_path.open("a", encoding="utf-8") as f:
        f.write(entry)

    lock_data = None
    if refreeze:
        lock_data = create_freeze_lock(
            root,
            readonly=readonly,
            note=f"RFC Amendment on {node_id} approved by {approver}",
        )

    return {
        "node_id": node_id,
        "impacted": impacted,
        "stale_marked": stale_marked,
        "freeze_version": lock_data["freeze_version"] if lock_data else None,
    }
