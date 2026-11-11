# Developed by Iana Kulichenko, Pavel Vokhmyanin and Denis Rakhmankin (evolve_alpha).
"""Behavioral look-ahead detection for factor programs: prefix-replay consistency.

A causal factor must give the same value at bar t no matter how much future data sits below
that row. The check runs entrypoint twice, on the full panel and on a truncated prefix, and
compares the overlapping tail rows. Any full-history normalization (global z-score over time,
whole-sample rank along the time axis, min/max over the full series, backfill, centered
windows) changes the prefix values and is caught here, including forms no regex can see.

A static pattern scan over the source complements the replay: it points at the offending line
and also covers library calls that the replay could miss on a lucky draw.

Replay cuts the date grid at 80% of its length by default, and never before the tenth bar.
A panel with fewer than 20 distinct dates is not replayed and returns ok False with an
error message. Kept for the
comparison are the last 60 dates shared by the full and the prefix runs, over their common
columns. Here a value counts as a mismatch when its absolute difference exceeds atol plus
rtol times the prefix value. Missing values are compared as a pattern, so a NaN present in
only one of the two runs also fails the check. Any exception raised by candidate code is
caught and reported in the error field, with ok left False. Negative shifts, backward
fills, centered windows and time reversal are among the patterns the static scan flags
line by line. Keeping the scan in this module lets Stage 2 check archived factors from runs
that predate the evolution-time guard. In compare_prefix_frames the same comparison runs on
two ready matrices, so candidate code is not called again in the trusted process. Neither
check alone is enough for check_factor_code, which returns ok only when the replay passes
and the static scan finds nothing.
"""
from __future__ import annotations

import re
from typing import Any, Callable

import pandas as pd

# Keep in sync with gigaevo.programs.constants.DANGEROUS_PATTERNS (evolution-time guard).
# Re-declared here so Stage 2 can scan archived factors from runs that predate the guard.
LOOKAHEAD_PATTERNS: tuple[tuple[str, str], ...] = (
    (r"\.shift\s*\(\s*-", "negative shift reads the future"),
    (r"pct_change\s*\(\s*-", "negative pct_change reads the future"),
    (r"\.diff\s*\(\s*-", "negative diff reads the future"),
    (r"shift\s*\(\s*periods\s*=\s*-", "negative shift reads the future"),
    (r"\bSHIFT\s*\([^)]*,\s*-", "SHIFT with negative periods reads the future"),
    (r"\bDELTA\s*\([^)]*,\s*-", "DELTA with negative periods reads the future"),
    (r"\.bfill\s*\(", "backward fill pulls future values into the past"),
    (r"backfill", "backward fill pulls future values into the past"),
    (r"method\s*=\s*['\"]bfill['\"]", "backward fill pulls future values into the past"),
    (r"\.interpolate\s*\(", "interpolation fills interior NaNs using later points"),
    (r"center\s*=\s*True", "centered rolling windows average future bars"),
    (r"\[\s*::\s*-1\s*\]", "time-axis reversal turns trailing windows into leading ones"),
    (r"sort_index\s*\([^)]*ascending\s*=\s*False", "descending time index reverses causality"),
    # point-in-time universe guard (2026-07-24): a numeric-constant fill of a structural
    # cross-sectional NaN (unstack('secid').fillna(0)) injects a not-yet-listed name into
    # past cross-sections. Numeric literal only; .fillna(method=)/.ffill()/.bfill()/
    # .fillna(series) do not match. The behavioral prefix-replay below is the ground truth;
    # this points at the offending line.
    (r"\.fillna\s*\(\s*[-+]?\.?\d", "constant cross-sectional fillna injects a not-yet-listed name (point-in-time leak)"),
    # partition-escape guards (2026-07-09 leak audit, C1): self-loaded data bypasses the
    # fitness-span slice and is INVISIBLE to the prefix replay (identical in full and
    # truncated runs) — a hard static gate is the only defense at this layer
    (r"read_parquet", "self-loading data files escapes the fitness partition"),
    (r"read_csv", "self-loading data files escapes the fitness partition"),
    (r"read_pickle", "self-loading data files escapes the fitness partition"),
    (r"read_hdf", "self-loading data files escapes the fitness partition"),
    (r"load_panel", "project loaders expose partitions the fitness never saw"),
    (r"panel_loader", "project loaders expose partitions the fitness never saw"),
    (r"(?:from|import)\s+foundation\b", "foundation modules expose partition boundaries and loaders"),
    (r"foundation\.", "foundation modules expose partition boundaries and loaders"),
    (r"(?:from|import)\s+splits\b", "partition boundaries are invisible to factor code by contract"),
    (r"\bpathlib\b", "filesystem access escapes the handed panel"),
    # partition-boundary date literals (M1): date-conditioning around fitness/gate/
    # holdout boundaries smuggles world knowledge of specific years into causal code
    (r"['\"]20[2-3]\d-\d{2}-\d{2}['\"]", "hardcoded 2020+ date literal (boundary conditioning)"),
    (r"Timestamp\s*\(\s*['\"]20[2-3]\d", "hardcoded 2020+ Timestamp (boundary conditioning)"),
)


def scan_source(code: str) -> list[dict[str, Any]]:
    """Static scan of factor source for known look-ahead patterns.

    Returns a list of findings: {pattern, reason, line, snippet}.
    """
    findings: list[dict[str, Any]] = []
    lines = code.splitlines()
    for pattern, reason in LOOKAHEAD_PATTERNS:
        rx = re.compile(pattern)
        for i, line in enumerate(lines, 1):
            if rx.search(line):
                findings.append({"pattern": pattern, "reason": reason,
                                 "line": i, "snippet": line.strip()[:120]})
    return findings


def _to_wide(result: Any) -> pd.DataFrame:
    if isinstance(result, pd.DataFrame):
        if isinstance(result.index, pd.MultiIndex):
            return result.iloc[:, 0].unstack("secid")
        return result
    if isinstance(result, pd.Series) and isinstance(result.index, pd.MultiIndex):
        return result.unstack("secid")
    raise TypeError("factor must return a wide (begin x secid) frame or a (begin, secid) Series")


def prefix_consistency(
    entrypoint: Callable[[pd.DataFrame], Any],
    panel: pd.DataFrame,
    *,
    cut_frac: float = 0.8,
    n_check: int = 60,
    rtol: float = 1e-6,
    atol: float = 1e-9,
) -> dict[str, Any]:
    """Replay the factor on a truncated panel and compare the overlapping tail.

    Args:
        entrypoint: the factor function, entrypoint(panel) -> wide factor.
        panel: full (begin, secid) panel the factor normally sees.
        cut_frac: fraction of the date grid kept in the prefix run.
        n_check: how many of the prefix's most recent bars to compare (the
            freshest rows are the most sensitive to full-sample statistics).
        rtol / atol: numeric tolerance for value comparison.

    Returns:
        {ok, max_abs_diff, n_mismatch, n_nan_mismatch, rows_checked, cut_date, error}.
        ok is False on any value or NaN-pattern mismatch, and on failure to run.
    """
    out: dict[str, Any] = {"ok": False, "max_abs_diff": float("nan"), "n_mismatch": 0,
                           "n_nan_mismatch": 0, "rows_checked": 0, "cut_date": None,
                           "error": None}
    try:
        begins = pd.DatetimeIndex(panel.index.get_level_values("begin").unique()).sort_values()
        if len(begins) < 20:
            out["error"] = "panel too short for a prefix check"
            return out
        cut_pos = max(10, int(len(begins) * cut_frac))
        cut = begins[cut_pos - 1]
        out["cut_date"] = str(cut)[:10]

        prefix = panel[panel.index.get_level_values("begin") <= cut]
        F_full = _to_wide(entrypoint(panel)).astype(float)
        F_pref = _to_wide(entrypoint(prefix)).astype(float)

        common_dates = F_pref.index.intersection(F_full.index).sort_values()[-n_check:]
        common_cols = F_pref.columns.intersection(F_full.columns)
        if len(common_dates) == 0 or len(common_cols) == 0:
            out["error"] = "no overlapping rows between full and prefix factor"
            return out

        a = F_full.loc[common_dates, common_cols]
        b = F_pref.loc[common_dates, common_cols]
        both = a.notna() & b.notna()
        nan_mismatch = int((a.notna() ^ b.notna()).values.sum())
        diff = (a - b).abs()
        tol = atol + rtol * b.abs()
        bad = (diff > tol) & both
        max_diff = float(diff.where(both).max().max()) if both.values.any() else 0.0

        out.update({
            "ok": (int(bad.values.sum()) == 0 and nan_mismatch == 0),
            "max_abs_diff": max_diff,
            "n_mismatch": int(bad.values.sum()),
            "n_nan_mismatch": nan_mismatch,
            "rows_checked": int(len(common_dates)),
        })
        return out
    except Exception as exc:  # noqa: BLE001 - candidate code is untrusted
        out["error"] = f"{type(exc).__name__}: {exc}"
        return out


def compare_prefix_frames(full: Any, prefix: Any, *, n_check: int = 60,
                          rtol: float = 1e-6, atol: float = 1e-9) -> dict[str, Any]:
    """Сравнить фактор, посчитанный на полной панели и на её префиксе (П-14).

    Тот же расчёт, что внутри prefix_consistency, но по ГОТОВЫМ матрицам: цепочка
    оценки считает фактор на префиксе отдельной песочницей и сравнивает
    результаты здесь, без повторного вызова кода кандидата в доверенном процессе.
    """
    out: dict[str, Any] = {"ok": False, "max_abs_diff": float("nan"), "n_mismatch": 0,
                           "n_nan_mismatch": 0, "rows_checked": 0, "error": None}
    try:
        a_full = _to_wide(full).astype(float)
        a_pref = _to_wide(prefix).astype(float)
        common_dates = a_pref.index.intersection(a_full.index).sort_values()[-n_check:]
        common_cols = a_pref.columns.intersection(a_full.columns)
        if len(common_dates) == 0 or len(common_cols) == 0:
            out["error"] = "no overlapping rows between full and prefix factor"
            return out
        a = a_full.loc[common_dates, common_cols]
        b = a_pref.loc[common_dates, common_cols]
        both = a.notna() & b.notna()
        nan_mismatch = int((a.notna() ^ b.notna()).values.sum())
        diff = (a - b).abs()
        bad = (diff > (atol + rtol * b.abs())) & both
        out.update({
            "ok": (int(bad.values.sum()) == 0 and nan_mismatch == 0),
            "max_abs_diff": float(diff.where(both).max().max()) if both.values.any() else 0.0,
            "n_mismatch": int(bad.values.sum()),
            "n_nan_mismatch": nan_mismatch,
            "rows_checked": int(len(common_dates)),
        })
        return out
    except Exception as exc:  # noqa: BLE001 - candidate output is untrusted
        out["error"] = f"{type(exc).__name__}: {exc}"
        return out


def check_factor_code(code: str, panel: pd.DataFrame, **kwargs: Any) -> dict[str, Any]:
    """Compile factor source, then run the static scan and the prefix replay.

    Returns {ok, static_findings, replay}; ok requires both checks clean.
    """
    static_findings = scan_source(code)
    ns: dict[str, Any] = {}
    try:
        exec(compile(code, "<factor>", "exec"), ns)
        entry = ns["entrypoint"]
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "static_findings": static_findings,
                "replay": {"ok": False, "error": f"compile/exec failed: {exc!r}"}}
    replay = prefix_consistency(entry, panel, **kwargs)
    return {"ok": replay["ok"] and not static_findings,
            "static_findings": static_findings, "replay": replay}
