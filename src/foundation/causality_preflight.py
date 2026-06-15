"""Static apply-time look-ahead preflight.

Under the post-merge prefix-only walk-forward architecture, the strategy can
never see future rows: foundation iterates the apply window and calls
`apply_fn` with `df.iloc[max(0, t+1-train_window) : t+1]`. The behavioral
prefix-replay that this module previously performed is therefore unnecessary
for catching look-ahead bias.

What remains useful, and is preserved here:

- `diagnose_apply_lookahead_patterns`: heuristic static analysis that flags
  the most common leak vectors (polyfit, full-window aggregates without a
  rolling/expanding prefix). The strict AST guard already raises on the same
  patterns (rules 10/11/12); these hints add machine-readable source
  locations for agent feedback when the guard or runtime rejects a candidate.
- `run_causality_preflight`: a JSON-safe report (same shape as before — `ok`,
  `findings`, `static_hints`, `settings`, `checked_pairs`) that callers
  (executor pre-exec hook, evaluate_strategy_windows.py) already consume.
"""
from __future__ import annotations

import ast
import contextlib
import io
import importlib
import os
from pathlib import Path
import sys
import types
from typing import Any


_GLOBAL_AGG_METHODS: frozenset[str] = frozenset({
    "mean", "std", "var", "median", "quantile", "min", "max",
    "corr", "cov", "skew", "kurt", "polyfit",
})
_ROLLING_SAFE_METHODS: frozenset[str] = frozenset({"rolling", "expanding", "ewm"})


def _safe_snippet(source: str, line: int) -> str:
    lines = source.splitlines()
    if 1 <= line <= len(lines):
        return lines[line - 1].strip()
    return ""


def _call_name(node: ast.Call) -> str:
    func = node.func
    if isinstance(func, ast.Name):
        return func.id
    if isinstance(func, ast.Attribute):
        return func.attr
    return ""


def _chain_has_safe_rolling(node: ast.AST) -> bool:
    current = node
    while isinstance(current, ast.Call):
        func = current.func
        if isinstance(func, ast.Attribute):
            if func.attr in _ROLLING_SAFE_METHODS:
                return True
            current = func.value
            continue
        break
    while isinstance(current, ast.Attribute):
        current = current.value
        if isinstance(current, ast.Call):
            return _chain_has_safe_rolling(current)
    return False


def _collect_function_defs(tree: ast.AST) -> dict[str, ast.FunctionDef | ast.AsyncFunctionDef]:
    return {
        node.name: node
        for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }


def _collect_apply_roots(tree: ast.AST, funcs: dict[str, ast.FunctionDef | ast.AsyncFunctionDef]) -> list[str]:
    roots: list[str] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        is_runner = (
            isinstance(func, ast.Name) and func.id == "run_strategy_on_partition"
        ) or (
            isinstance(func, ast.Attribute) and func.attr == "run_strategy_on_partition"
        )
        if not is_runner:
            continue
        for kw in node.keywords:
            if kw.arg == "apply_fn" and isinstance(kw.value, ast.Name):
                roots.append(kw.value.id)
    if not roots and "apply" in funcs:
        roots.append("apply")
    return roots


def _reachable_functions(
    roots: list[str],
    funcs: dict[str, ast.FunctionDef | ast.AsyncFunctionDef],
) -> list[str]:
    seen: set[str] = set()
    stack = list(roots)
    while stack:
        name = stack.pop()
        if name in seen or name not in funcs:
            continue
        seen.add(name)
        for node in ast.walk(funcs[name]):
            if not isinstance(node, ast.Call):
                continue
            called = _call_name(node)
            if called in funcs and called not in seen:
                stack.append(called)
    return [name for name in roots if name in seen] + sorted(seen - set(roots))


def diagnose_apply_lookahead_patterns(
    source: str,
    *,
    max_findings: int = 8,
) -> list[dict[str, Any]]:
    """Return likely source locations for forbidden model-fitting in apply.

    Heuristic static analysis. AST guard rule 10 already raises on these
    patterns; these structured hints provide machine-readable source
    locations so a rejecting executor can surface a helpful message to
    the LLM agent.

    Note: full-window aggregate checks (.std()/.mean()/.var() etc) were
    removed 2026-05-21. The Paris-strict architecture passes apply only
    a prefix slice ≤100 rows ending at the target date, so any aggregate
    on that slice is a local statistic of past N days, not a future leak.
    """
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []

    funcs = _collect_function_defs(tree)
    names = _reachable_functions(_collect_apply_roots(tree, funcs), funcs)
    findings: list[dict[str, Any]] = []
    for name in names:
        func = funcs.get(name)
        if func is None:
            continue
        for node in ast.walk(func):
            if not isinstance(node, ast.Call):
                continue
            call_name = _call_name(node)
            if call_name == "polyfit":
                line = int(getattr(node, "lineno", 0) or 0)
                findings.append({
                    "kind": "full_window_regression",
                    "function": name,
                    "line": line,
                    "col": int(getattr(node, "col_offset", 0) or 0),
                    "message": (
                        "np.polyfit/polyfit inside apply call-chain fits a model "
                        "on the prefix slice. Fitting belongs in tune; use a "
                        "pre-tuned coefficient or rolling/expanding stats here."
                    ),
                    "snippet": _safe_snippet(source, line),
                })
                continue
            if len(findings) >= max_findings:
                return findings
    return findings


def _capture_callbacks(source: str, *, filename: str) -> dict[str, Any]:
    """Execute the strategy file with a stub `helper.run_strategy_on_partition`
    to capture the tune/apply callbacks. Used as a sanity check that the
    entrypoint runs at all — behavioral verification is no longer performed.
    """
    captured: dict[str, Any] = {}
    old_helper = sys.modules.get("helper")
    real_helper = old_helper
    if real_helper is None or not hasattr(real_helper, "run_strategy_on_partition"):
        try:
            sys.modules.pop("helper", None)
            real_helper = importlib.import_module("helper")
        except Exception:
            real_helper = None
        finally:
            if old_helper is not None:
                sys.modules["helper"] = old_helper
            else:
                sys.modules.pop("helper", None)

    fake_helper = types.ModuleType("helper")
    if real_helper is not None:
        for name in dir(real_helper):
            if not name.startswith("__"):
                try:
                    setattr(fake_helper, name, getattr(real_helper, name))
                except Exception:
                    pass

    def run_strategy_on_partition(**kwargs: Any) -> dict[str, dict]:
        captured.update(kwargs)
        return {}

    fake_helper.run_strategy_on_partition = run_strategy_on_partition  # type: ignore[attr-defined]
    sys.modules["helper"] = fake_helper
    ns: dict[str, Any] = {"__name__": "causality_preflight_strategy", "__file__": filename}
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            exec(compile(source, filename, "exec"), ns)
            entrypoint = ns.get("entrypoint")
            if not callable(entrypoint):
                return {"error": "strategy file does not define callable entrypoint()"}
            entrypoint()
    except Exception as exc:
        return {"error": f"{type(exc).__name__}: {exc}"}
    finally:
        if old_helper is None:
            sys.modules.pop("helper", None)
        else:
            sys.modules["helper"] = old_helper
    return captured


def run_causality_preflight(
    source: str,
    *,
    strategy_path: str | Path | None = None,
    initial_window: int | None = None,
    step: int | None = None,
    performance_window: int | None = None,
    pairs: int = 1,
    partition: str = "test",
) -> dict[str, Any]:
    """Static causality preflight + entrypoint sanity check.

    Returns the same dict shape used by callers (executor pre-exec hook,
    evaluate_strategy_windows.py): `ok`, `findings`, `static_hints`,
    `settings`, optionally `checked_pairs`. Behavioral prefix-replay has been
    removed — the prefix-only walk-forward engine makes it redundant.
    """
    filename = str(strategy_path or "<strategy.py>")
    static_hints = diagnose_apply_lookahead_patterns(source)
    report: dict[str, Any] = {
        "ok": not static_hints,
        "check": "apply_static_lookahead",
        "strategy": filename,
        "findings": [],
        "static_hints": static_hints,
    }
    if static_hints:
        # Promote first static hint to a finding so callers that read findings[0]
        # get a useful message without changing their code path.
        first = dict(static_hints[0])
        first.setdefault("kind", "static_lookahead_hint")
        report["findings"].append(first)
    # Sanity-execute the entrypoint to ensure it produces callable tune_fn /
    # apply_fn. This is cheap (no per-pair data load, no apply loops) and
    # catches accidental crashes at parse-to-runtime time.
    callbacks = _capture_callbacks(source, filename=filename)
    if callbacks.get("error"):
        report["ok"] = False
        report["findings"].insert(0, {
            "kind": "callback_capture_error",
            "message": callbacks["error"],
        })
        return report
    tune_fn = callbacks.get("tune_fn")
    apply_fn = callbacks.get("apply_fn")
    if not callable(tune_fn) or not callable(apply_fn):
        report["ok"] = False
        report["findings"].insert(0, {
            "kind": "missing_callbacks",
            "message": "entrypoint() did not pass callable tune_fn and apply_fn",
        })
        return report

    # Surface window settings for downstream telemetry — same shape as before.
    try:
        from foundation.walkforward import (
            PARIS_INITIAL_WINDOW, PARIS_PERFORMANCE_WINDOW, PARIS_STEP,
        )
        initial = int(initial_window or os.environ.get("ALPHA_PAIRS_PARIS_INITIAL_WINDOW", PARIS_INITIAL_WINDOW))
        step_size = int(step or os.environ.get("ALPHA_PAIRS_PARIS_STEP", PARIS_STEP))
        perf = int(performance_window or os.environ.get(
            "ALPHA_PAIRS_PARIS_PERFORMANCE_WINDOW", PARIS_PERFORMANCE_WINDOW,
        ))
    except Exception:
        initial, step_size, perf = 100, 30, 50
    report["settings"] = {
        "initial_window": initial,
        "step": step_size,
        "performance_window": perf,
        "pairs": pairs,
        "partition": partition,
    }
    report["checked_pairs"] = 0  # behavioral check removed; no per-pair load
    return report


def format_preflight_failure(report: dict[str, Any]) -> str:
    finding = (report.get("findings") or [{}])[0]
    bits = [
        f"{finding.get('kind', 'causality_preflight_failed')}: "
        f"{finding.get('message', 'strategy failed apply causality preflight')}",
    ]
    if finding.get("pair"):
        bits.append(f"pair={finding['pair']}")
    if finding.get("date"):
        bits.append(f"date={finding['date']}")
    likely = finding.get("likely_source") or {}
    if likely.get("line"):
        bits.append(
            f"likely line {likely['line']}: {likely.get('snippet', '').strip()}"
        )
    elif finding.get("line"):
        snippet = finding.get("snippet", "").strip()
        bits.append(f"line {finding['line']}: {snippet}")
    return " | ".join(bits)
