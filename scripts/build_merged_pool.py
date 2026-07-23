#!/usr/bin/env python3
"""Build a deduplicated union pool from seed_pools/{alpha158,alpha101,alpha191}.

Strict structural dedup (approved design 2026-07-23):
  * duplicate = identical canonical AST signature of `entrypoint` (plus any
    referenced module-level helper funcs). Local variable names are canonicalized
    positionally; operator/helper names and every numeric/string constant are kept
    literal; docstrings and comments are dropped.
  * threshold = exact (1.0). Different window constants (beta10/20/30, ma5/10/20)
    keep distinct signatures, so window families are never collapsed.
  * keep-priority: alpha158 is the base (priority 1) and is taken in full, then
    alpha101, then alpha191. An alpha158 factor is never dropped; only 101/191
    factors that structurally duplicate an already-kept factor are removed.

Output: src/seed_pools/alpha_<N>/ (N = kept count) with surviving seed_*.py copied
verbatim, __init__.py, index.json (via manifest.write_manifest), and DEDUP_REPORT.md
(drops + sign/affine-equal pairs + top structural near-duplicate pairs, both report-only).

Pure stdlib. No panel data needed. Run from the project root:
    PYTHONPATH=src gigaevo_env/bin/python scripts/build_merged_pool.py
"""
from __future__ import annotations

import ast
import copy
import json
import shutil
import sys
from collections import Counter, defaultdict
from datetime import datetime
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED_POOLS = HERE.parent / "src" / "seed_pools"
POOLS = ["alpha158", "alpha101", "alpha191"]  # keep-priority order; alpha158 = base

sys.path.insert(0, str(HERE.parent / "src"))
from seed_pools.manifest import write_manifest  # noqa: E402


# --- AST canonicalization ----------------------------------------------------

def _parse(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"))


def _module_funcs(tree: ast.Module) -> dict[str, ast.FunctionDef]:
    return {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}


def _bound_names(func: ast.FunctionDef) -> list[str]:
    """Names local to the function: params + every Store target + except aliases."""
    names: list[str] = []
    seen: set[str] = set()

    def add(n: str) -> None:
        if n not in seen:
            seen.add(n)
            names.append(n)

    a = func.args
    for arg in [*a.posonlyargs, *a.args, *a.kwonlyargs]:
        add(arg.arg)
    if a.vararg:
        add(a.vararg.arg)
    if a.kwarg:
        add(a.kwarg.arg)
    for node in ast.walk(func):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            add(node.id)
        elif isinstance(node, ast.ExceptHandler) and node.name:
            add(node.name)
    return names


def _strip_docstring(func: ast.FunctionDef) -> None:
    b = func.body
    if (b and isinstance(b[0], ast.Expr) and isinstance(b[0].value, ast.Constant)
            and isinstance(b[0].value.value, str)):
        del func.body[0]


def _canon_tree(func: ast.FunctionDef) -> ast.FunctionDef:
    """Copy `func`, drop its docstring, rename its locals to positional tokens.

    Free names (RANK, np, pd, TS_CORR, helper names) and constants stay literal, so
    two factors identical up to variable naming produce the same dump, while different
    operators or window constants stay distinct.
    """
    f = copy.deepcopy(func)
    _strip_docstring(f)
    tok = {n: f"V{i}" for i, n in enumerate(_bound_names(f))}

    class Rename(ast.NodeTransformer):
        def visit_Name(self, node: ast.Name):
            if node.id in tok:
                node.id = tok[node.id]
            return node

        def visit_arg(self, node: ast.arg):
            if node.arg in tok:
                node.arg = tok[node.arg]
            return node

        def visit_ExceptHandler(self, node: ast.ExceptHandler):
            self.generic_visit(node)
            if node.name in tok:
                node.name = tok[node.name]
            return node

    f = Rename().visit(f)
    ast.fix_missing_locations(f)
    return f


def _referenced_helpers(ep: ast.FunctionDef, funcs: dict[str, ast.FunctionDef]) -> set[str]:
    ref: set[str] = set()
    stack = [ep]
    while stack:
        for node in ast.walk(stack.pop()):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                nm = node.func.id
                if nm in funcs and nm != "entrypoint" and nm not in ref:
                    ref.add(nm)
                    stack.append(funcs[nm])
    return ref


def _signature_of(ep: ast.FunctionDef, funcs: dict[str, ast.FunctionDef]) -> str:
    ref = _referenced_helpers(ep, funcs)
    ep_dump = ast.dump(_canon_tree(ep), annotate_fields=False)
    helpers = sorted((h, ast.dump(_canon_tree(funcs[h]), annotate_fields=False)) for h in ref)
    return json.dumps([ep_dump, helpers], ensure_ascii=False)


def signature(path: Path) -> str | None:
    funcs = _module_funcs(_parse(path))
    ep = funcs.get("entrypoint")
    return None if ep is None else _signature_of(ep, funcs)


def _strip_affine(expr: ast.expr) -> ast.expr:
    """Peel a leading sign / affine wrapper: -X, k*X, X*k, X+k, X-k, k+X, k-X."""
    changed = True
    while changed:
        changed = False
        if isinstance(expr, ast.UnaryOp) and isinstance(expr.op, ast.USub):
            expr, changed = expr.operand, True
        elif isinstance(expr, ast.BinOp) and isinstance(expr.op, (ast.Add, ast.Sub, ast.Mult)):
            for side in (expr.right, expr.left):
                if isinstance(side, ast.Constant) and isinstance(side.value, (int, float)) \
                        and not isinstance(side.value, bool):
                    expr = expr.left if side is expr.right else expr.right
                    changed = True
                    break
    return expr


def affine_signature(path: Path) -> str | None:
    funcs = _module_funcs(_parse(path))
    ep = funcs.get("entrypoint")
    if ep is None:
        return None
    ep = copy.deepcopy(ep)
    returns = [n for n in ep.body if isinstance(n, ast.Return) and n.value is not None]
    if returns:
        returns[-1].value = _strip_affine(returns[-1].value)
    funcs = {**funcs, "entrypoint": ep}
    return _signature_of(ep, funcs)


def features(path: Path) -> set[str]:
    funcs = _module_funcs(_parse(path))
    ep = funcs.get("entrypoint")
    if ep is None:
        return set()
    feats: set[str] = set()
    for node in ast.walk(_canon_tree(ep)):
        feats.add(type(node).__name__)
        if isinstance(node, ast.Name):
            feats.add(f"name:{node.id}")
        elif isinstance(node, ast.Constant):
            feats.add(f"const:{node.value!r}")
    return feats


def jaccard(a: set[str], b: set[str]) -> float:
    if not a and not b:
        return 1.0
    return len(a & b) / len(a | b)


# --- reporting ---------------------------------------------------------------

def _tag(p: Path, pool_of: dict[Path, str]) -> str:
    return f"{p.name} [{pool_of[p]}]"


def _write_report(out: Path, pool_files, kept, drops, pool_of, aff_pairs, near_top, n) -> None:
    kept_by_pool = Counter(pool_of[p] for p in kept)
    lines = [
        f"# DEDUP_REPORT — alpha_{n}",
        "",
        f"Generated: {datetime.now().isoformat(timespec='seconds')}",
        "",
        "Structural dedup (exact canonical-AST signature of `entrypoint` + referenced "
        "helpers; locals renamed positionally; constants/operators literal). alpha158 is "
        "the base (priority 1) and kept in full; only alpha101/alpha191 factors that "
        "structurally duplicate an already-kept factor are removed.",
        "",
        "## Counts",
        "",
        "| pool | input | kept | dropped |",
        "|---|---|---|---|",
    ]
    for pool in POOLS:
        inp = len(pool_files[pool])
        k = kept_by_pool.get(pool, 0)
        lines.append(f"| {pool} | {inp} | {k} | {inp - k} |")
    total_in = sum(len(pool_files[p]) for p in POOLS)
    lines += [
        f"| **total** | **{total_in}** | **{n}** | **{total_in - n}** |",
        "",
        f"## Removed structural duplicates ({len(drops)})",
        "",
    ]
    if drops:
        lines.append("Each removed factor is byte-for-formula identical (canonical) to the kept one:")
        lines.append("")
        lines.append("| removed | duplicate of (kept) |")
        lines.append("|---|---|")
        for dropped, keptp in drops:
            lines.append(f"| {_tag(dropped, pool_of)} | {_tag(keptp, pool_of)} |")
    else:
        lines.append("None. Expected: alpha101 (WorldQuant dialect) and alpha191 (GTJA dialect: "
                     "SMA_CN/DECAYLINEAR) express overlapping formulas with different operator "
                     "vocabularies, so exact structural equality is rare. Cross-family redundancy "
                     "is better found by the behavioural (numeric) method, which needs panel data.")
    lines += [
        "",
        f"## Sign / affine-equal pairs — report only, NOT removed ({len(aff_pairs)})",
        "",
        "Pairs whose `entrypoint` is identical after peeling a leading sign or affine wrapper "
        "on the returned expression (`f` vs `-f`, `RANK(x)` vs `RANK(x)-0.5`). Same information "
        "up to orientation/scale; enable folding if you want them merged too.",
        "",
    ]
    if aff_pairs:
        lines.append("| a | b | cross-family |")
        lines.append("|---|---|---|")
        for a, b in aff_pairs:
            xf = "yes" if pool_of[a] != pool_of[b] else "no"
            lines.append(f"| {_tag(a, pool_of)} | {_tag(b, pool_of)} | {xf} |")
    else:
        lines.append("None.")
    lines += [
        "",
        f"## Top structural near-duplicate pairs 0.8 <= sim < 1.0 — report only ({len(near_top)} shown)",
        "",
        "Jaccard similarity over canonical-AST node/name/const features. Candidates for manual "
        "review; not auto-removed (a fuzzy threshold would wrongly collapse window families).",
        "",
    ]
    if near_top:
        lines.append("| sim | a | b | cross-family |")
        lines.append("|---|---|---|---|")
        for j, a, b in near_top:
            xf = "yes" if pool_of[a] != pool_of[b] else "no"
            lines.append(f"| {j:.3f} | {_tag(a, pool_of)} | {_tag(b, pool_of)} | {xf} |")
    else:
        lines.append("None in range.")
    lines.append("")
    (out / "DEDUP_REPORT.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    pool_files: dict[str, list[Path]] = {}
    pool_of: dict[Path, str] = {}
    for pool in POOLS:
        idx = json.loads((SEED_POOLS / pool / "index.json").read_text())
        fs = [SEED_POOLS / pool / name for name in idx["files"]]
        pool_files[pool] = fs
        for p in fs:
            pool_of[p] = pool

    all_paths = [p for pool in POOLS for p in pool_files[pool]]
    sig_of = {p: signature(p) for p in all_paths}
    aff_of = {p: affine_signature(p) for p in all_paths}
    feat_of = {p: features(p) for p in all_paths}

    missing = [p for p in all_paths if sig_of[p] is None]
    if missing:
        print(f"WARNING: {len(missing)} files without entrypoint (kept as-is): "
              f"{[p.name for p in missing[:5]]}")

    # strict dedup, keep-first in POOLS order (alpha158 base -> never dropped)
    kept: list[Path] = []
    kept_by_sig: dict[str, Path] = {}
    drops: list[tuple[Path, Path]] = []
    for pool in POOLS:
        for p in pool_files[pool]:
            s = sig_of[p]
            if s is not None and s in kept_by_sig:
                drops.append((p, kept_by_sig[s]))
            else:
                if s is not None:
                    kept_by_sig[s] = p
                kept.append(p)

    n = len(kept)
    out = SEED_POOLS / f"alpha_{n}"
    out.mkdir(parents=True, exist_ok=True)
    for p in kept:
        shutil.copy2(p, out / p.name)
    write_manifest(f"alpha_{n}", [p.name for p in kept])
    (out / "__init__.py").write_text(
        f'"""seed_pools.alpha_{n}: deduplicated union of Alpha158/101/191 '
        f'(structural dedup, alpha158 base)."""\n',
        encoding="utf-8",
    )

    # sign/affine-equal pairs (report only): same affine sig, different strict sig
    aff_groups: dict[str, list[Path]] = defaultdict(list)
    for p in all_paths:
        if aff_of[p] is not None:
            aff_groups[aff_of[p]].append(p)
    aff_pairs: list[tuple[Path, Path]] = []
    for g in aff_groups.values():
        if len(g) < 2:
            continue
        for a, b in combinations(g, 2):
            if sig_of[a] != sig_of[b]:
                aff_pairs.append((a, b))
    aff_pairs.sort(key=lambda ab: (pool_of[ab[0]] == pool_of[ab[1]], ab[0].name, ab[1].name))

    # near-duplicate structural pairs 0.8 <= j < 1.0 (report only)
    near: list[tuple[float, Path, Path]] = []
    for a, b in combinations(all_paths, 2):
        if sig_of[a] is not None and sig_of[a] == sig_of[b]:
            continue
        j = jaccard(feat_of[a], feat_of[b])
        if 0.8 <= j < 1.0:
            near.append((j, a, b))
    near.sort(key=lambda x: (pool_of[x[1]] == pool_of[x[2]], -x[0]))
    near_top = near[:40]

    _write_report(out, pool_files, kept, drops, pool_of, aff_pairs, near_top, n)

    kept_by_pool = Counter(pool_of[p] for p in kept)
    print(f"input: {len(all_paths)} "
          f"({', '.join(f'{p}={len(pool_files[p])}' for p in POOLS)})")
    print(f"kept:  {n} "
          f"({', '.join(f'{p}={kept_by_pool.get(p, 0)}' for p in POOLS)})")
    print(f"removed structural duplicates: {len(drops)}")
    for dropped, keptp in drops:
        print(f"    - {_tag(dropped, pool_of)}  ==  {_tag(keptp, pool_of)}")
    print(f"sign/affine-equal pairs (report only): {len(aff_pairs)}")
    print(f"near-duplicate pairs 0.8..<1.0 (report only): {len(near)} (top {len(near_top)} in report)")
    print(f"output: {out}")


if __name__ == "__main__":
    main()
