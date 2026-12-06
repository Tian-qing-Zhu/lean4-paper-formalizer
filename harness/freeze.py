"""Statement-Freeze cryptographic & Lean-AST lock enforcement (Method 1)."""

from __future__ import annotations

import hashlib
import json
import os
import stat
import subprocess
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import FROZEN_RELATIVE_PATTERNS
from .dag import load_dag


LOCK_REL_PATH = Path("harness/freeze.lock.json")


@dataclass
class FreezeCheckResult:
    ok: bool
    violations: list[str] = field(default_factory=list)
    checked_files: int = 0


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str:
    return _sha256_bytes(path.read_bytes())


def discover_frozen_files(root: Path) -> list[Path]:
    found: set[Path] = set()
    for pattern in FROZEN_RELATIVE_PATTERNS:
        for path in root.glob(pattern):
            if path.is_file():
                found.add(path.resolve())
    return sorted(found, key=lambda p: p.relative_to(root.resolve()).as_posix())


def _canonical_dag_spec_hash(root: Path) -> str:
    """
    Hash only the statement-defining fields of dag.json (ignoring mutable proof `status`),
    so provers can advance status from `frozen -> proved` without breaking the freeze lock,
    while any change to `uses`, `lean_spec`, `standing_assumptions`, or `paper_ref` is caught.
    """
    dag = load_dag(root)
    projected = {
        "paper_title": dag.get("paper_title"),
        "standing_assumptions_by_section": dag.get("standing_assumptions_by_section", {}),
        "nodes": [
            {
                "id": n.get("id"),
                "kind": n.get("kind"),
                "section": n.get("section"),
                "paper_ref": n.get("paper_ref"),
                "paper_statement": n.get("paper_statement"),
                "standing_assumptions": n.get("standing_assumptions", []),
                "citation": n.get("citation"),
                "lean_spec": n.get("lean_spec"),
                "spec_file": n.get("spec_file"),
                "uses": n.get("uses", []),
            }
            for n in dag.get("nodes", [])
        ],
    }
    encoded = json.dumps(projected, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return _sha256_bytes(encoded)


def capture_lean_ast_fingerprints(root: Path) -> dict[str, str]:
    """
    If `lake` is installed, run `lake env lean Paper/Verification/FinalAudit.lean`
    and hash each `[SPEC_FINGERPRINT]` line emitted by Lean's elaborator.
    Returns empty dict if `lake` is unavailable.
    """
    audit_file = root / "Paper" / "Verification" / "FinalAudit.lean"
    if not audit_file.exists():
        return {}
    try:
        proc = subprocess.run(
            ["lake", "env", "lean", str(audit_file)],
            cwd=str(root),
            capture_output=True,
            text=True,
            check=False,
        )
    except FileNotFoundError:
        return {}

    fingerprints: dict[str, str] = {}
    for line in (proc.stdout + "\n" + proc.stderr).splitlines():
        if "[SPEC_FINGERPRINT]" in line:
            payload = line.split("[SPEC_FINGERPRINT]", 1)[1].strip()
            # payload starts with `name=<DeclName> | ...`
            if payload.startswith("name="):
                decl_name = payload.split("|", 1)[0].replace("name=", "", 1).strip()
                fingerprints[decl_name] = _sha256_bytes(payload.encode("utf-8"))
    return fingerprints


def set_frozen_readonly(root: Path, readonly: bool) -> list[str]:
    changed: list[str] = []
    for path in discover_frozen_files(root):
        mode = path.stat().st_mode
        if readonly:
            new_mode = mode & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH)
        else:
            new_mode = mode | stat.S_IWUSR
        if new_mode != mode:
            os.chmod(path, new_mode)
            changed.append(path.relative_to(root.resolve()).as_posix())
    return changed


def create_freeze_lock(
    root: Path,
    *,
    with_lean_ast: bool = False,
    readonly: bool = False,
    note: str = "Gate 3 Sign-Off Freeze",
) -> dict[str, Any]:
    root = root.resolve()
    lock_path = root / LOCK_REL_PATH
    prev_version = 0
    if lock_path.exists():
        try:
            prev_version = int(json.loads(lock_path.read_text(encoding="utf-8")).get("freeze_version", 0))
        except (ValueError, json.JSONDecodeError):
            prev_version = 0

    files_map: dict[str, str] = {}
    for path in discover_frozen_files(root):
        rel = path.relative_to(root).as_posix()
        files_map[rel] = _sha256_file(path)

    ast_map = capture_lean_ast_fingerprints(root) if with_lean_ast else {}

    lock_data: dict[str, Any] = {
        "freeze_version": prev_version + 1,
        "frozen_at_utc": datetime.now(timezone.utc).isoformat(),
        "note": note,
        "dag_spec_sha256": _canonical_dag_spec_hash(root),
        "files": files_map,
        "lean_ast_fingerprints": ast_map,
    }
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    lock_path.write_text(json.dumps(lock_data, indent=2) + "\n", encoding="utf-8")

    if readonly:
        set_frozen_readonly(root, readonly=True)

    return lock_data


def verify_freeze_lock(root: Path, *, check_lean_ast: bool = False) -> FreezeCheckResult:
    root = root.resolve()
    lock_path = root / LOCK_REL_PATH
    if not lock_path.exists():
        return FreezeCheckResult(
            ok=False,
            violations=[f"Missing freeze lock file: {LOCK_REL_PATH}. Run `freeze` at Gate 3."],
        )

    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    violations: list[str] = []

    # 1. Verify DAG statement metadata hash
    current_dag_hash = _canonical_dag_spec_hash(root)
    if current_dag_hash != lock.get("dag_spec_sha256"):
        violations.append(
            "DAG statement metadata changed after freeze (unauthorized edit to paper_ref, "
            "lean_spec, standing_assumptions, or uses). Use `amend` RFC protocol."
        )

    # 2. Verify exact frozen file set and contents
    locked_files: dict[str, str] = lock.get("files", {})
    current_files = {
        p.relative_to(root).as_posix(): _sha256_file(p) for p in discover_frozen_files(root)
    }

    for rel, expected_hash in sorted(locked_files.items()):
        if rel not in current_files:
            violations.append(f"Frozen file deleted: {rel}")
        elif current_files[rel] != expected_hash:
            violations.append(
                f"Frozen file modified without RFC amendment: {rel} "
                f"(expected {expected_hash[:12]}, got {current_files[rel][:12]})"
            )

    for rel in sorted(current_files.keys() - locked_files.keys()):
        violations.append(f"Unregistered file added inside frozen directory: {rel}")

    # 3. Optional Lean elaborated AST fingerprint verification
    locked_ast: dict[str, str] = lock.get("lean_ast_fingerprints", {})
    if check_lean_ast and locked_ast:
        live_ast = capture_lean_ast_fingerprints(root)
        if not live_ast:
            violations.append("Lean AST check requested, but no [SPEC_FINGERPRINT] output captured.")
        else:
            for decl, expected_fp in sorted(locked_ast.items()):
                if decl not in live_ast:
                    violations.append(f"Frozen Lean declaration missing from environment: {decl}")
                elif live_ast[decl] != expected_fp:
                    violations.append(f"Elaborated Lean AST drift detected on `{decl}`.")

    return FreezeCheckResult(
        ok=not violations,
        violations=violations,
        checked_files=len(locked_files),
    )
