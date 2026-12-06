"""Command-line entry point for the deterministic Lean 4 paper formalization harness."""

from __future__ import annotations

import argparse
import json
import shutil
import stat
import sys
from pathlib import Path

from .audit import apply_amendment, audit_lean, audit_static, render_signoff_sheet
from .config import default_root
from .dag import compute_frontier, load_dag, validate_dag
from .freeze import create_freeze_lock, set_frozen_readonly, verify_freeze_lock


def cmd_status(root: Path, args: argparse.Namespace) -> int:
    dag = load_dag(root)
    nodes = dag.get("nodes", [])
    counts: dict[str, int] = {}
    for n in nodes:
        counts[n["status"]] = counts.get(n["status"], 0) + 1
    freeze = verify_freeze_lock(root)

    if args.json:
        print(
            json.dumps(
                {
                    "paper_title": dag.get("paper_title"),
                    "total_nodes": len(nodes),
                    "status_counts": counts,
                    "freeze_ok": freeze.ok,
                    "freeze_violations": freeze.violations,
                },
                indent=2,
            )
        )
        return 0

    print(f"Paper: {dag.get('paper_title', 'Untitled')}")
    print(f"Total DAG nodes: {len(nodes)}")
    for st, cnt in sorted(counts.items()):
        print(f"  - {st:14s}: {cnt}")
    print(f"Freeze lock: {'OK' if freeze.ok else 'VIOLATION / UNLOCKED'}")
    for v in freeze.violations:
        print(f"  ! {v}")
    return 0


def cmd_validate_dag(root: Path, args: argparse.Namespace) -> int:
    res = validate_dag(root)
    if args.json:
        print(
            json.dumps(
                {"ok": res.ok, "errors": res.errors, "warnings": res.warnings, "layers": res.layers},
                indent=2,
            )
        )
        return 0 if res.ok else 1

    for w in res.warnings:
        print(f"[WARN] {w}")
    for e in res.errors:
        print(f"[FAIL] {e}")
    if res.ok:
        print(f"[OK] DAG is valid and acyclic ({len(res.layers)} topological layers):")
        for idx, layer in enumerate(res.layers):
            print(f"  Layer {idx}: {', '.join(layer)}")
        return 0
    return 1


def cmd_frontier(root: Path, args: argparse.Namespace) -> int:
    ready = compute_frontier(root)
    if args.json:
        print(json.dumps(ready, indent=2))
        return 0
    if not ready:
        print("No pending frontier nodes (all proved or blocked on upstream nodes).")
        return 0
    print(f"Ready-to-prove frontier ({len(ready)} node(s)):")
    for n in ready:
        print(f"  - {n['id']} ({n['paper_ref']}) -> {n['proof_file']} [{n['status']}]")
    return 0


def cmd_render_signoff(root: Path, _args: argparse.Namespace) -> int:
    out = render_signoff_sheet(root)
    print(f"[OK] Rendered Gate 3 sign-off sheet: {out}")
    return 0


def cmd_freeze(root: Path, args: argparse.Namespace) -> int:
    if args.unlock:
        changed = set_frozen_readonly(root, readonly=False)
        print(f"[WARN] Unlocked write bits on {len(changed)} file(s). Record an RFC via `amend`.")
        return 0
    dag_res = validate_dag(root)
    if not dag_res.ok:
        for e in dag_res.errors:
            print(f"[FAIL] {e}")
        print("Aborting freeze: fix DAG errors first.")
        return 1
    lock = create_freeze_lock(
        root,
        with_lean_ast=args.with_lean_ast,
        readonly=args.readonly,
        note=args.note,
    )
    print(
        f"[OK] Froze {len(lock['files'])} statement/def file(s) "
        f"(freeze_version={lock['freeze_version']}, ast_decls={len(lock['lean_ast_fingerprints'])})."
    )
    return 0


def cmd_verify_freeze(root: Path, args: argparse.Namespace) -> int:
    res = verify_freeze_lock(root, check_lean_ast=args.check_lean_ast)
    if res.ok:
        print(f"[OK] Freeze lock intact ({res.checked_files} frozen file(s) verified).")
        return 0
    for v in res.violations:
        print(f"[FAIL] {v}")
    return 1


def cmd_audit_static(root: Path, args: argparse.Namespace) -> int:
    res = audit_static(root, strict_pda=args.strict_pda)
    for w in res.warnings:
        print(f"[WARN] {w}")
    for e in res.errors:
        print(f"[FAIL] {e}")
    for i in res.info:
        print(f"[OK] {i}")
    return 0 if res.ok else 1


def cmd_audit_lean(root: Path, _args: argparse.Namespace) -> int:
    res = audit_lean(root)
    for w in res.warnings:
        print(f"[WARN] {w}")
    for e in res.errors:
        print(f"[FAIL] {e}")
    for i in res.info:
        print(f"[OK] {i}")
    return 0 if res.ok else 1


def cmd_amend(root: Path, args: argparse.Namespace) -> int:
    info = apply_amendment(
        root,
        node_id=args.node,
        reason=args.reason,
        diff_summary=args.diff,
        approver=args.approver,
        refreeze=not args.no_refreeze,
        readonly=args.readonly,
    )
    print(json.dumps(info, indent=2))
    return 0


def cmd_install_hooks(root: Path, _args: argparse.Namespace) -> int:
    git_dir = root / ".git"
    if not git_dir.exists():
        print("[FAIL] Not a git repository yet. Run `git init` first.")
        return 1
    src = root / "scripts" / "pre-commit"
    dst = git_dir / "hooks" / "pre-commit"
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    dst.chmod(dst.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    print(f"[OK] Installed freeze-guard git pre-commit hook at {dst}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="python3 -m harness.cli",
        description="Deterministic verification harness for multi-agent Lean 4 paper formalization.",
    )
    p.add_argument("--root", type=Path, default=default_root(), help="Project root directory.")
    sub = p.add_subparsers(dest="command", required=True)

    s_status = sub.add_parser("status", help="Show DAG progress and freeze lock state.")
    s_status.add_argument("--json", action="store_true")
    s_status.set_defaults(func=cmd_status)

    s_dag = sub.add_parser("validate-dag", help="Validate DAG acyclicity, schema, and LaTeX sync.")
    s_dag.add_argument("--json", action="store_true")
    s_dag.set_defaults(func=cmd_validate_dag)

    s_front = sub.add_parser("frontier", help="List ready-to-prove parallel DAG frontier nodes.")
    s_front.add_argument("--json", action="store_true")
    s_front.set_defaults(func=cmd_frontier)

    s_sign = sub.add_parser("render-signoff", help="Generate Gate 3 Paper <-> Lean sign-off sheet.")
    s_sign.set_defaults(func=cmd_render_signoff)

    s_frz = sub.add_parser("freeze", help="Lock statement/definition files at Gate 3.")
    s_frz.add_argument("--with-lean-ast", action="store_true", help="Also snapshot Lean AST fingerprints.")
    s_frz.add_argument("--readonly", action="store_true", help="Chmod frozen files read-only.")
    s_frz.add_argument("--unlock", action="store_true", help="Restore write bits (use with `amend`).")
    s_frz.add_argument("--note", default="Gate 3 Sign-Off Freeze")
    s_frz.set_defaults(func=cmd_freeze)

    s_vfrz = sub.add_parser("verify-freeze", help="Verify zero unauthorized edits to frozen specs.")
    s_vfrz.add_argument("--check-lean-ast", action="store_true")
    s_vfrz.set_defaults(func=cmd_verify_freeze)

    s_stat = sub.add_parser("audit-static", help="Static check for sorry/axioms, non-vacuity, FinalAudit.")
    s_stat.add_argument("--strict-pda", action="store_true", help="Fail if PDA `have` tags are missing.")
    s_stat.set_defaults(func=cmd_audit_static)

    s_lean = sub.add_parser("audit-lean", help="Run `lake build`, FinalAudit axiom check & dep graph diff.")
    s_lean.set_defaults(func=cmd_audit_lean)

    s_amend = sub.add_parser("amend", help="Execute controlled RFC amendment & invalidate downstream nodes.")
    s_amend.add_argument("--node", required=True, help="Target DAG node ID.")
    s_amend.add_argument("--reason", required=True, help="Mathematical reason or counterexample.")
    s_amend.add_argument("--diff", required=True, help="Concise summary of statement/def change.")
    s_amend.add_argument("--approver", required=True, help="Human reviewer / auditor identity.")
    s_amend.add_argument("--no-refreeze", action="store_true")
    s_amend.add_argument("--readonly", action="store_true")
    s_amend.set_defaults(func=cmd_amend)

    s_hooks = sub.add_parser("install-hooks", help="Install git pre-commit freeze-protection hook.")
    s_hooks.set_defaults(func=cmd_install_hooks)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args.root.resolve(), args))


if __name__ == "__main__":
    sys.exit(main())
