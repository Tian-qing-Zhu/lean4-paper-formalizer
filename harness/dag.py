"""Blueprint DAG validation, topological scheduling, LaTeX sync, and blast-radius analysis."""

from __future__ import annotations

import json
import re
from collections import defaultdict, deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .config import PROVED_DEP_STATUSES, PROVED_KINDS, VALID_KINDS, VALID_STATUSES


@dataclass
class DagReport:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    layers: list[list[str]] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def load_dag(root: Path) -> dict[str, Any]:
    dag_path = root / "blueprint" / "dag.json"
    if not dag_path.exists():
        raise FileNotFoundError(f"Missing DAG file: {dag_path}")
    return json.loads(dag_path.read_text(encoding="utf-8"))


def save_dag(root: Path, dag: dict[str, Any]) -> None:
    dag_path = root / "blueprint" / "dag.json"
    dag_path.write_text(json.dumps(dag, indent=2) + "\n", encoding="utf-8")


def parse_blueprint_tex(tex_path: Path) -> dict[str, dict[str, Any]]:
    """
    Parse `blueprint/src/content.tex` for environments annotated with
    \\label{...}, \\lean{...}, and \\uses{...}.
    Returns mapping: label -> {"lean": [...], "uses": [...], "env": str}.
    """
    if not tex_path.exists():
        return {}
    text = tex_path.read_text(encoding="utf-8")
    env_pattern = re.compile(
        r"\\begin\{(definition|lemma|proposition|theorem|corollary|hypothesis)\}(.*?)\\end\{\1\}",
        re.DOTALL,
    )
    items: dict[str, dict[str, Any]] = {}
    for match in env_pattern.finditer(text):
        env_kind, body = match.group(1), match.group(2)
        label_m = re.search(r"\\label\{([^}]+)\}", body)
        if not label_m:
            continue
        label = label_m.group(1).strip()
        lean_decls: list[str] = []
        for lm in re.finditer(r"\\lean\{([^}]+)\}", body):
            lean_decls.extend(x.strip() for x in lm.group(1).split(",") if x.strip())
        uses: list[str] = []
        for um in re.finditer(r"\\uses\{([^}]+)\}", body):
            uses.extend(x.strip() for x in um.group(1).split(",") if x.strip())
        items[label] = {"env": env_kind, "lean": lean_decls, "uses": uses}
    return items


def validate_dag(root: Path) -> DagReport:
    report = DagReport()
    dag = load_dag(root)
    nodes = dag.get("nodes", [])
    if not isinstance(nodes, list) or not nodes:
        report.errors.append("dag.json must contain a non-empty 'nodes' list.")
        return report

    by_id: dict[str, dict[str, Any]] = {}
    for idx, node in enumerate(nodes):
        nid = node.get("id")
        if not nid or not isinstance(nid, str):
            report.errors.append(f"Node at index {idx} missing valid string 'id'.")
            continue
        if nid in by_id:
            report.errors.append(f"Duplicate node id: '{nid}'.")
            continue
        by_id[nid] = node

        kind = node.get("kind")
        if kind not in VALID_KINDS:
            report.errors.append(f"Node '{nid}' has invalid kind '{kind}'.")
        status = node.get("status")
        if status not in VALID_STATUSES:
            report.errors.append(f"Node '{nid}' has invalid status '{status}'.")
        if not node.get("paper_ref"):
            report.errors.append(f"Node '{nid}' missing 'paper_ref'.")
        if not node.get("lean_spec"):
            report.errors.append(f"Node '{nid}' missing 'lean_spec'.")
        if not node.get("spec_file"):
            report.errors.append(f"Node '{nid}' missing 'spec_file'.")
        if kind in PROVED_KINDS:
            if not node.get("lean_proof"):
                report.errors.append(f"Proved-kind node '{nid}' missing 'lean_proof'.")
            if not node.get("proof_file"):
                report.errors.append(f"Proved-kind node '{nid}' missing 'proof_file'.")
            if not node.get("nonvacuity_decl"):
                report.warnings.append(
                    f"Node '{nid}' has no 'nonvacuity_decl' registered for Phase 3 sanity gate."
                )
        if kind == "external_hypothesis" and not node.get("citation"):
            report.errors.append(
                f"External hypothesis node '{nid}' must declare a 'citation' field."
            )

    # Edge resolution and Kahn's topological layering
    indegree: dict[str, int] = {nid: 0 for nid in by_id}
    children: dict[str, list[str]] = defaultdict(list)

    for nid, node in by_id.items():
        uses = node.get("uses", [])
        if not isinstance(uses, list):
            report.errors.append(f"Node '{nid}' field 'uses' must be a list.")
            continue
        for dep in uses:
            if dep == nid:
                report.errors.append(f"Self-dependency cycle on node '{nid}'.")
            elif dep not in by_id:
                report.errors.append(f"Node '{nid}' references unknown dependency '{dep}'.")
            else:
                children[dep].append(nid)
                indegree[nid] += 1

    # Compute topological layers (parallelizable DAG frontiers)
    queue: deque[str] = deque(sorted(nid for nid, deg in indegree.items() if deg == 0))
    visited = 0
    layers: list[list[str]] = []
    while queue:
        layer = list(queue)
        layers.append(layer)
        next_q: list[str] = []
        for u in layer:
            visited += 1
            for v in children[u]:
                indegree[v] -= 1
                if indegree[v] == 0:
                    next_q.append(v)
        queue = deque(sorted(next_q))

    if visited != len(by_id):
        stuck = sorted(nid for nid, deg in indegree.items() if deg > 0)
        report.errors.append(f"Cycle detected in DAG involving nodes: {stuck}")
    else:
        report.layers = layers

    # Standing-assumption propagation check
    section_assumptions: dict[str, list[str]] = dag.get("standing_assumptions_by_section", {})
    for nid, node in by_id.items():
        sec = node.get("section")
        if sec and sec in section_assumptions and node.get("kind") in PROVED_KINDS:
            expected = set(section_assumptions[sec])
            actual = set(node.get("standing_assumptions", []))
            missing = sorted(expected - actual)
            if missing:
                report.warnings.append(
                    f"Node '{nid}' (section {sec}) does not list section standing assumptions: {missing}"
                )

    # Cross-check 1-to-1 bijection with blueprint/src/content.tex (if present)
    tex_path = root / "blueprint" / "src" / "content.tex"
    if tex_path.exists():
        tex_items = parse_blueprint_tex(tex_path)
        dag_ids = set(by_id.keys())
        tex_ids = set(tex_items.keys())
        only_dag = sorted(dag_ids - tex_ids)
        only_tex = sorted(tex_ids - dag_ids)
        if only_dag:
            report.errors.append(
                f"Nodes in dag.json missing from blueprint/src/content.tex: {only_dag}"
            )
        if only_tex:
            report.errors.append(
                f"Labels in blueprint/src/content.tex missing from dag.json: {only_tex}"
            )
        for nid in sorted(dag_ids & tex_ids):
            tex_uses = set(tex_items[nid]["uses"])
            dag_uses = set(by_id[nid].get("uses", []))
            if tex_uses != dag_uses:
                report.errors.append(
                    f"Dependency mismatch on '{nid}': dag.json uses={sorted(dag_uses)} "
                    f"vs content.tex \\uses={sorted(tex_uses)}"
                )
            expected_lean = by_id[nid].get("lean_proof") or by_id[nid].get("lean_spec")
            tex_lean = set(tex_items[nid]["lean"])
            if expected_lean and expected_lean not in tex_lean and by_id[nid]["lean_spec"] not in tex_lean:
                report.warnings.append(
                    f"content.tex \\lean{{...}} for '{nid}' ({sorted(tex_lean)}) does not mention '{expected_lean}'."
                )

    return report


def compute_frontier(root: Path) -> list[dict[str, Any]]:
    """
    Return all proved-kind nodes that are NOT yet proved/verified and whose
    dependencies are satisfied (definitions/external hypotheses frozen+, proved kinds proved+).
    """
    dag = load_dag(root)
    by_id = {n["id"]: n for n in dag.get("nodes", [])}
    ready: list[dict[str, Any]] = []

    for node in dag.get("nodes", []):
        if node.get("kind") not in PROVED_KINDS:
            continue
        if node.get("status") in PROVED_DEP_STATUSES:
            continue
        deps_ok = True
        for dep_id in node.get("uses", []):
            dep = by_id[dep_id]
            if dep["kind"] in PROVED_KINDS:
                if dep["status"] not in PROVED_DEP_STATUSES:
                    deps_ok = False
                    break
            else:
                if dep["status"] not in {"frozen", "proved", "verified"}:
                    deps_ok = False
                    break
        if deps_ok:
            ready.append(node)
    return ready


def downstream_blast_radius(dag: dict[str, Any], target_id: str) -> list[str]:
    """Return all nodes transitively depending on `target_id` (excluding target_id)."""
    children: dict[str, list[str]] = defaultdict(list)
    for node in dag.get("nodes", []):
        for dep in node.get("uses", []):
            children[dep].append(node["id"])
    visited: set[str] = set()
    q: deque[str] = deque(children.get(target_id, []))
    while q:
        cur = q.popleft()
        if cur in visited:
            continue
        visited.add(cur)
        for nxt in children.get(cur, []):
            if nxt not in visited:
                q.append(nxt)
    return sorted(visited)
