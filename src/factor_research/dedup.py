# Developed by Iana Kulichenko, Pavel Vokhmyanin and Denis Rakhmankin (evolve_alpha).
"""Structural duplicate control for factor programs (QuantaAlpha-style AST redundancy).

Numeric correlation on return series (pool.admit) catches behavioral clones; this module
catches FORM clones: mutants that rename variables, shuffle statements, or nudge a window
(252 -> 250) while keeping the same expression tree. Each program is reduced to a canonical
multiset of Merkle subtree hashes (variable names normalized away, numeric constants bucketed
on a log scale, string constants like panel column names kept verbatim), and two programs are
compared by the weighted Jaccard overlap of those multisets. Greedy dedup keeps the
best-scoring representative of every near-clone cluster.

Kept verbatim are string constants such as panel column names, while every lowercase
variable collapses to one label. Uppercase module-level names are treated as helper
operators and keep their identity in the label. Log2 buckets group numeric constants, so
250 and 252 share a label while 21 and 252 do not. If the source fails to parse or has no
entrypoint function, the signature is an empty multiset. Child hashes are joined with the
node label, and a SHA-1 digest cut to 16 hex characters names each subtree. Hence two
programs that differ only in lowercase variable names or in the entrypoint docstring get
identical signatures. Empty signatures give a similarity of zero, so an unparsable program
never counts as a duplicate. Near-clones are dropped when the weighted Jaccard overlap with
an already kept program reaches 0.95 by default. Keeping the best-scoring representative
follows from visiting the candidates in descending score order. Only the closest kept
program is reported for each dropped one, together with the similarity rounded to four
digits.
"""
from __future__ import annotations

import ast
import hashlib
import math
from collections import Counter
from typing import Any

# Role split with the numeric correlation gate: this layer kills RENAME-clones (identical
# canonical trees, similarity ~1.0: renamed variables, docstring edits, window nudges inside
# one log2 bucket), while small REAL formula tweaks (0.90-0.91 on the exp_1 archive) pass and
# are judged behaviorally by the 0.70 return-correlation gate. Calibration 2026-07-02: legit
# different seeds sharing the residualization prelude reach 0.913, so the cut sits above.
DEFAULT_THRESHOLD = 0.95


def _bucket_number(x: float) -> str:
    """Bucket a numeric constant on a log2 scale: 250 and 252 collide, 21 and 252 do not."""
    if x == 0:
        return "NUM:0"
    return f"NUM:{'-' if x < 0 else ''}{round(math.log2(abs(x)))}"


def _label(node: ast.AST) -> str:
    """Canonical node label: keep operators/column names, normalize variables and numbers."""
    if isinstance(node, ast.Constant):
        if isinstance(node.value, (int, float)):
            return _bucket_number(float(node.value))
        return f"CONST:{node.value!r}"          # panel column strings stay meaningful
    if isinstance(node, ast.Name):
        # helper operators are UPPERCASE module-level names; local variables normalize to VAR
        return f"OP:{node.id}" if node.id.isupper() else "VAR"
    if isinstance(node, ast.Attribute):
        return f"ATTR:{node.attr}"              # .shift / .rolling / .unstack identity matters
    if isinstance(node, ast.arg):
        return "ARG"
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return "FUNC"
    return type(node).__name__


def _strip_docstring(fn: ast.FunctionDef) -> None:
    if (fn.body and isinstance(fn.body[0], ast.Expr)
            and isinstance(fn.body[0].value, ast.Constant)
            and isinstance(fn.body[0].value.value, str)):
        fn.body = fn.body[1:]


def _subtree_hashes(node: ast.AST, out: Counter) -> str:
    child_hashes = [_subtree_hashes(c, out) for c in ast.iter_child_nodes(node)]
    digest = hashlib.sha1(
        (_label(node) + "(" + ",".join(child_hashes) + ")").encode()).hexdigest()[:16]
    out[digest] += 1
    return digest


def signature(code: str) -> Counter:
    """Multiset of canonical subtree hashes of the factor's entrypoint (empty on parse error)."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return Counter()
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "entrypoint":
            _strip_docstring(node)
            sig: Counter = Counter()
            _subtree_hashes(node, sig)
            return sig
    return Counter()


def similarity(sig_a: Counter, sig_b: Counter) -> float:
    """Weighted Jaccard overlap of two subtree-hash multisets, in [0, 1]."""
    if not sig_a or not sig_b:
        return 0.0
    keys = set(sig_a) | set(sig_b)
    inter = sum(min(sig_a[k], sig_b[k]) for k in keys)
    union = sum(max(sig_a[k], sig_b[k]) for k in keys)
    return inter / union if union else 0.0


def code_similarity(code_a: str, code_b: str) -> float:
    """Convenience: structural similarity of two factor sources."""
    return similarity(signature(code_a), signature(code_b))


def dedup_codes(
    codes: dict[str, str],
    scores: dict[str, float],
    *,
    threshold: float = DEFAULT_THRESHOLD,
) -> tuple[list[str], dict[str, dict[str, Any]]]:
    """Greedy structural dedup: keep the best-scoring representative of each clone cluster.

    Candidates are visited in descending score order; a candidate is dropped when its
    structural similarity to an already-kept program reaches the threshold.

    Returns:
        (kept ids in score order, {dropped id: {"dup_of": kept id, "similarity": s}}).
    """
    order = sorted(codes, key=lambda k: scores.get(k, float("-inf")), reverse=True)
    sigs = {fid: signature(codes[fid]) for fid in order}
    kept: list[str] = []
    dropped: dict[str, dict[str, Any]] = {}
    for fid in order:
        twin, best = None, 0.0
        for kid in kept:
            s = similarity(sigs[fid], sigs[kid])
            if s > best:
                twin, best = kid, s
        if twin is not None and best >= threshold:
            dropped[fid] = {"dup_of": twin, "similarity": round(best, 4)}
        else:
            kept.append(fid)
    return kept, dropped
