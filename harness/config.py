"""Central configuration and policy constants for the formalization harness."""

from pathlib import Path

VALID_KINDS = {
    "definition",
    "external_hypothesis",
    "lemma",
    "proposition",
    "theorem",
    "corollary",
}

PROVED_KINDS = {"lemma", "proposition", "theorem", "corollary"}

VALID_STATUSES = {
    "pending",
    "stated",
    "audited",
    "frozen",
    "skeletonized",
    "proved",
    "verified",
    "stale",
}

READY_DEP_STATUSES = {"frozen", "proved", "verified"}
PROVED_DEP_STATUSES = {"proved", "verified"}

FROZEN_RELATIVE_PATTERNS = [
    "Paper/Defs.lean",
    "Paper/ExternalHypotheses.lean",
    "Paper/Statements/**/*.lean",
]

ALLOWED_AXIOMS = {
    "propext",
    "Classical.choice",
    "Quot.sound",
}

# Token patterns forbidden in finalized Proofs/ and Sanity/ code (outside comments/strings).
FORBIDDEN_PROOF_PATTERNS = [
    ("sorry", r"\bsorry\b"),
    ("admit", r"\badmit\b"),
    ("bare_axiom", r"^\s*(?:private\s+|protected\s+)?axiom\b"),
    ("unsafe_decl", r"^\s*unsafe\b"),
    ("implemented_by", r"@\[[^\]]*\bimplemented_by\b"),
    ("native_decide", r"\bnative_decide\b"),
    ("partial_def", r"^\s*(?:private\s+|protected\s+)?partial\b"),
]

# Bare `axiom` is forbidden even in Statements/ and ExternalHypotheses.lean:
# cited results must be explicit `Prop` / `structure` hypotheses.
FORBIDDEN_STATEMENT_PATTERNS = [
    ("bare_axiom", r"^\s*(?:private\s+|protected\s+)?axiom\b"),
    ("unsafe_decl", r"^\s*unsafe\b"),
    ("implemented_by", r"@\[[^\]]*\bimplemented_by\b"),
]


def default_root() -> Path:
    return Path(__file__).resolve().parent.parent
