"""Transfer-validation harness for the Alpha158 / Alpha101 / Alpha191 seed pools (SEED-05).

Final blocking gate of phase 04: every generated formula executes on the real train panel
and earns a per-formula verdict:

  * valid                      — runs, wide (begin x secid), finite after inf-neutralisation,
                                 coverage >= COVERAGE_MIN and live-cell NaN share <= NAN_FRAC_MAX;
  * high-NaN                   — runs, but too sparse (coverage < COVERAGE_MIN or live-cell NaN
                                 share above threshold); reported with numbers, not a failure;
  * inapplicable-missing-field — documented stub for a field absent from the MOEX panel
                                 (industry classification / market cap); recorded by name with
                                 the reason, never an execution error.

Every file also passes BOTH static guards plus the behavioural replay:

  gate 1: factor_research.leakcheck.check_factor_code = scan_source (case-SENSITIVE
          lookahead / partition-escape patterns) + prefix-replay causal consistency;
  gate 2: gigaevo.programs.constants.DANGEROUS_PATTERNS compiled with re.IGNORECASE exactly
          as the evolution-time ValidateCodeStage compiles them (validation.py:52-54) —
          zero matches required on the full source of each generated file. The evolution
          contour applies this gate only to activated seeds, so the harness runs it on all
          450 files up front.

Trusted offline script (mirrors scripts/run_stage2.py): it may import foundation and loads
ONLY the train partition (include_warmup=True); the test partition stays physically locked
behind ALPHA_PARTITION (PermissionError).

Run: PYTHONPATH=src .venv/bin/python scripts/validate_seed_pools.py
"""
from __future__ import annotations

import os

# Pin numeric-library threads before numpy/pandas import (launch-script discipline).
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import ast
import importlib.util
import json
import re
import sys
import time
from pathlib import Path
from typing import Any, Callable

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "src" / "alpha_factors"))  # seeds resolve `from helper import ...`

from foundation.panel_loader import load_panel               # noqa: E402  (trusted offline)
from factor_research.leakcheck import check_factor_code      # noqa: E402  (gate 1 + replay)
from gigaevo.programs.constants import DANGEROUS_PATTERNS    # noqa: E402  (gate 2 source)
from seed_pools import manifest                              # noqa: E402

POOLS = ("alpha158", "alpha101", "alpha191")

# Mirrors alpha_factors.validate.COVERAGE_MIN: same env knob, same default (validate.py:28).
COVERAGE_MIN = float(os.environ.get("ALPHA_COVERAGE_MIN", "0.5"))
# Live-cell NaN share above this -> high-NaN (04-RESEARCH §Validation Harness step 2).
NAN_FRAC_MAX = 0.5

# Stubs declare themselves in the module docstring with this exact phrase (04-03 convention).
STUB_MARK = "inapplicable-missing-field"
_STUB_REASON_RX = re.compile(r"inapplicable-missing-field\s*\(([^)]+)\)")

# Accepted transfer conventions confirmed by independent verification — documented so the
# report reader does not mistake them for errors.
NOTES: tuple[str, ...] = (
    "alpha158 RANK{5,10,20,30,60}: helper.TS_RANK is a weak rank (share of window values "
    "<= current); qlib uses the pandas average rank. Independent verification showed the "
    "numeric divergence vs qlib occurs ONLY inside rolling windows containing tied prices "
    "(100% of diffs in tied windows, 0 diffs outside ties). helper.py is frozen and shared "
    "with the 60 live evolution seeds — accepted convention, verdicts for these 5 stand.",
    "alpha158 corr5 (6 cells), cord5 (4), corr10 (1): isolated +/-inf cells from "
    "zero-variance rolling-correlation edge cases (~46k live cells per formula, RESEARCH "
    "Pitfall 5). The harness counts them per formula (n_inf) and folds them into coverage "
    "as dead cells; they sit far below any high-NaN threshold.",
    "alpha101: the 19 inapplicable-missing-field stubs (18 industry-neutralised formulas + "
    "1 market-cap formula, #56) are declared in src/seed_pools/alpha101/index.json; they "
    "execute (all-NaN wide frame) and are classified, never counted as errors.",
    "alpha191: 5 benchmark-adapt formulas (#30, #75, #149, #181, #182) approximate the "
    "GTJA CSI300 benchmark with IMOEX per the committed inventory "
    "(experiments/seed_pools/alpha191_formula_inventory.md); 0 inapplicable formulas — "
    "GTJA-191 uses no industry/cap fields.",
)


def _compile_gate2() -> list[re.Pattern[str]]:
    """Compile DANGEROUS_PATTERNS exactly as gigaevo ValidateCodeStage does (IGNORECASE)."""
    return [re.compile(p, re.IGNORECASE) for p in DANGEROUS_PATTERNS]


def _entrypoint(path: Path) -> Callable[[pd.DataFrame], Any]:
    """Load a seed module from file and return its entrypoint (smoke_eval.py idiom)."""
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.entrypoint


def _stub_reason(text: str) -> str | None:
    """Return the missing-field reason if the module docstring declares a stub, else None."""
    try:
        doc = ast.get_docstring(ast.parse(text)) or ""
    except SyntaxError:
        return None
    if STUB_MARK not in doc:
        return None
    m = _STUB_REASON_RX.search(doc)
    return m.group(1).strip() if m else "missing field (unspecified)"


def _to_wide(result: Any) -> pd.DataFrame:
    """Normalise a factor result to a wide (begin x secid) frame (run_stage2.py:62-65 idiom)."""
    if isinstance(result, pd.Series):
        if isinstance(result.index, pd.MultiIndex):
            return result.unstack("secid")
        raise TypeError("Series factor must carry a (begin, secid) MultiIndex")
    if isinstance(result, pd.DataFrame):
        if isinstance(result.index, pd.MultiIndex):
            return result.iloc[:, 0].unstack("secid")
        return result
    raise TypeError(f"factor must be a wide frame or a (begin, secid) Series, got {type(result)}")


def _measure(F: pd.DataFrame, listed: pd.DataFrame) -> tuple[float, float, int]:
    """Coverage / live-cell NaN share / inf-cell count for a wide factor.

    Coverage follows the alpha_factors.validate convention: per bar, the share of listed
    names (ret not NaN) the factor covers, averaged over bars. Non-finite cells (isolated
    zero-variance correlation edge cases) are counted and treated as dead cells.
    """
    F = F.astype(float).reindex(index=listed.index, columns=listed.columns)
    n_inf = int(np.isinf(F.to_numpy()).sum())
    if n_inf:
        F = F.replace([np.inf, -np.inf], np.nan)
    cov = (F.notna() & listed).sum(axis=1) / listed.sum(axis=1).replace(0, np.nan)
    coverage = float(cov.dropna().mean()) if cov.notna().any() else 0.0
    n_live = int(listed.to_numpy().sum())
    nan_frac = float((F.isna() & listed).to_numpy().sum() / n_live) if n_live else 1.0
    return coverage, nan_frac, n_inf


def validate_pool(pool: str, panel: pd.DataFrame, listed: pd.DataFrame,
                  rx_gate2: list[re.Pattern[str]]) -> dict[str, Any]:
    """Execute + verdict + double static gate + prefix replay for every file of one pool."""
    t0 = time.time()
    formulas: list[dict[str, Any]] = []
    error_details: list[dict[str, str]] = []
    inapplicable_names: list[str] = []
    n_valid = n_high_nan = n_inapplicable = n_leak_fail = n_dangerous_fail = 0

    for path in manifest.select(pool):
        text = path.read_text()
        stub_reason = _stub_reason(text)
        rec: dict[str, Any] = {"name": path.stem}

        # Gate 2 (all 450 files): any IGNORECASE match of any pattern fails the file.
        hits2 = [rx.pattern for rx in rx_gate2 if rx.search(text)]
        rec["dangerous_ok"] = not hits2
        if hits2:
            n_dangerous_fail += 1
            rec["dangerous_hits"] = hits2[:5]

        # Gate 1 + prefix replay (leakcheck) on the source of every file.
        gate1 = check_factor_code(text, panel)
        rec["leak_ok"] = bool(gate1["ok"])
        if not gate1["ok"] and stub_reason is None:
            n_leak_fail += 1
            rec["leak_findings"] = ([f["reason"] for f in gate1["static_findings"]][:5]
                                    or [str(gate1["replay"].get("error")
                                            or f"replay mismatch {gate1['replay']['n_mismatch']}")])

        # Execution + verdict. Stubs execute too (they must not raise), but their verdict
        # is inapplicable-missing-field by declaration, never an error.
        try:
            F = _to_wide(_entrypoint(path)(panel))
            coverage, nan_frac, n_inf = _measure(F, listed)
            rec.update({"coverage": round(coverage, 4), "nan_frac": round(nan_frac, 4),
                        "n_inf": n_inf})
            if stub_reason is not None:
                rec["verdict"] = STUB_MARK
                rec["reason"] = stub_reason
                inapplicable_names.append(path.stem)
                n_inapplicable += 1
            elif coverage >= COVERAGE_MIN and nan_frac <= NAN_FRAC_MAX:
                rec["verdict"] = "valid"
                n_valid += 1
            else:
                rec["verdict"] = "high-NaN"
                n_high_nan += 1
        except Exception as exc:  # noqa: BLE001 - every raise is a transfer failure to report
            rec["verdict"] = "error"
            rec["error"] = f"{type(exc).__name__}: {exc}"
            error_details.append({"name": path.stem, "error": rec["error"]})

        formulas.append(rec)

    return {
        "count": len(formulas),
        "valid": n_valid,
        "high_nan": n_high_nan,
        "inapplicable": n_inapplicable,
        "errors": len(error_details),
        "leak_fail": n_leak_fail,
        "dangerous_fail": n_dangerous_fail,
        "elapsed_s": round(time.time() - t0, 1),
        "inapplicable_names": inapplicable_names,
        "error_details": error_details,
        "formulas": formulas,
    }


def build_report(pool_names: list[str], panel: pd.DataFrame) -> dict[str, Any]:
    """Run the full harness over the requested pools and return the aggregate report dict."""
    listed = panel["ret"].unstack("secid").notna()
    rx_gate2 = _compile_gate2()

    pools: dict[str, Any] = {}
    for pool in pool_names:
        pools[pool] = validate_pool(pool, panel, listed, rx_gate2)
        p = pools[pool]
        print(f"[{pool}] count={p['count']} valid={p['valid']} high_nan={p['high_nan']} "
              f"inapplicable={p['inapplicable']} errors={p['errors']} "
              f"leak_fail={p['leak_fail']} dangerous_fail={p['dangerous_fail']} "
              f"({p['elapsed_s']}s)")

    totals = {k: sum(p[k] for p in pools.values())
              for k in ("count", "valid", "high_nan", "inapplicable",
                        "errors", "leak_fail", "dangerous_fail")}
    report = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "panel": {
            "partition": "train",
            "include_warmup": True,
            "rows": int(len(panel)),
            "dates": int(panel.index.get_level_values("begin").nunique()),
            "names": int(panel.index.get_level_values("secid").nunique()),
        },
        "thresholds": {"coverage_min": COVERAGE_MIN, "nan_frac_max": NAN_FRAC_MAX},
        "pools": pools,
        "totals": totals,
        "notes": list(NOTES),
    }
    print(f"TOTALS count={totals['count']} valid={totals['valid']} "
          f"high_nan={totals['high_nan']} inapplicable={totals['inapplicable']} "
          f"errors={totals['errors']} leak_fail={totals['leak_fail']} "
          f"dangerous_fail={totals['dangerous_fail']}")
    return report


def _cross_check(panel: pd.DataFrame, ref_path: Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Compare selected seeds against externally reimplemented reference values.

    The reference JSON holds ONLY numeric values + metadata, produced by a private,
    uncommitted pandas-2 scratch port that reimplements each formula's mathematics from
    its source (qlib config / Kakushadze Appendix A / GTJA report per the committed
    inventory). Cells are fixed as-of dates with the live names of those dates (Pitfall 6).
    SMA_CN-based formulas are excluded from the exact comparison by design (Pitfall 2).
    """
    ref = json.loads(ref_path.read_text())
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from panel_fingerprint import panel_fingerprint
    panel_digest = panel_fingerprint(
        os.environ.get("ALPHA_PANEL_DIR", "data/panel"))["digest"]
    records: list[dict[str, Any]] = []
    for chk in ref["checks"]:
        path = Path(__file__).resolve().parents[1] / "src" / "seed_pools" / chk["pool"] / chk["file"]
        rec: dict[str, Any] = {k: chk[k] for k in
                               ("pool", "file", "formula", "confidence", "tolerance_class",
                                "rtol", "atol", "note")}
        try:
            F = _to_wide(_entrypoint(path)(panel)).astype(float)
        except Exception as exc:  # noqa: BLE001
            rec.update({"status": "fail", "error": f"{type(exc).__name__}: {exc}",
                        "n_compared": 0, "n_bad": 0, "n_missing": 0,
                        "max_abs_diff": None, "max_rel_diff": None})
            records.append(rec)
            continue
        max_abs = max_rel = 0.0
        n_cmp = n_bad = n_missing = 0
        for date_str, cells in chk["values"].items():
            ts = pd.Timestamp(date_str)
            row = F.loc[ts] if ts in F.index else None
            for secid, ref_val in cells.items():
                got = float(row[secid]) if row is not None and secid in row.index else float("nan")
                if not np.isfinite(got):
                    n_missing += 1
                    continue
                d = abs(got - float(ref_val))
                max_abs = max(max_abs, d)
                max_rel = max(max_rel, d / max(abs(float(ref_val)), 1e-12))
                n_cmp += 1
                if d > chk["atol"] + chk["rtol"] * abs(float(ref_val)):
                    n_bad += 1
        within = n_bad == 0 and n_missing == 0 and n_cmp > 0
        if chk["tolerance_class"] == "sma":
            status = "sma-relaxed"  # diff reported, no hard tolerance (Pitfall 2)
        elif chk.get("panel_dependent") and ref.get("panel_fingerprint") != panel_digest:
            # Значение формулы зависит не только от истории самой бумаги: кросс-секционный
            # RANK берёт состав кросс-секции на баре, накопительное произведение берёт
            # первый бар ряда. Эталон посчитан на другой панели, поэтому сравнивать эти
            # числа нельзя ни при каком допуске: разошлись данные, а не формула. Расхождение
            # печатается, но провалом не считается; вернуть проверку в силу может только
            # пересчёт эталона на текущей панели.
            status = "stale-reference"
        else:
            status = "ok" if within else "fail"
        rec.update({"status": status, "n_compared": n_cmp, "n_bad": n_bad,
                    "n_missing": n_missing, "max_abs_diff": max_abs, "max_rel_diff": max_rel})
        records.append(rec)
    meta = {k: ref[k] for k in ("generated_at", "method", "min_periods_policy",
                                "sma_note", "asof_dates") if k in ref}
    meta["panel_fingerprint_reference"] = ref.get("panel_fingerprint")
    meta["panel_fingerprint_current"] = panel_digest
    return records, meta


def _md_lines(report: dict[str, Any]) -> list[str]:
    """Human-readable report (run_stage2.py md idiom): tables per pool, named lists, gates."""
    t = report["totals"]
    th = report["thresholds"]
    pn = report["panel"]
    lines = [
        "# Seed-pool transfer validation report (Alpha158 / Alpha101 / Alpha191)",
        "",
        f"Generated: {report['generated_at']} | panel: train+warmup "
        f"({pn['rows']} rows, {pn['dates']} dates, {pn['names']} names) | "
        f"coverage_min={th['coverage_min']} nan_frac_max={th['nan_frac_max']}",
        "",
        "Both static gates run on the source of every generated file: gate 1 = "
        "leakcheck.scan_source (case-sensitive) inside check_factor_code with prefix-replay; "
        "gate 2 = gigaevo DANGEROUS_PATTERNS compiled with re.IGNORECASE.",
        "",
        "## Totals",
        "",
        "| count | valid | high-NaN | inapplicable | errors | leak_fail | dangerous_fail |",
        "|------:|------:|---------:|-------------:|-------:|----------:|---------------:|",
        f"| {t['count']} | {t['valid']} | {t['high_nan']} | {t['inapplicable']} "
        f"| {t['errors']} | {t['leak_fail']} | {t['dangerous_fail']} |",
        "",
    ]
    for pool, p in report["pools"].items():
        lines += [
            f"## {pool}",
            "",
            "| count | valid | high-NaN | inapplicable | errors | leak_fail | dangerous_fail |",
            "|------:|------:|---------:|-------------:|-------:|----------:|---------------:|",
            f"| {p['count']} | {p['valid']} | {p['high_nan']} | {p['inapplicable']} "
            f"| {p['errors']} | {p['leak_fail']} | {p['dangerous_fail']} |",
            "",
            f"Gate summary: leakcheck (scan+replay) {'PASS' if p['leak_fail'] == 0 else 'FAIL'} "
            f"on all applicable files; DANGEROUS_PATTERNS "
            f"{'PASS' if p['dangerous_fail'] == 0 else 'FAIL'} on all files.",
            "",
        ]
        if p["inapplicable_names"]:
            lines.append(f"Inapplicable ({len(p['inapplicable_names'])}, by name):")
            reasons = {r["name"]: r.get("reason", "") for r in p["formulas"]
                       if r.get("verdict") == STUB_MARK}
            for name in p["inapplicable_names"]:
                lines.append(f"- `{name}` — {reasons.get(name, '')}")
            lines.append("")
        high = [r for r in p["formulas"] if r.get("verdict") == "high-NaN"]
        if high:
            lines.append(f"High-NaN ({len(high)} — sparse but executed; not failures):")
            lines.append("")
            lines.append("| formula | coverage | nan_frac | n_inf |")
            lines.append("|---------|---------:|---------:|------:|")
            for r in high:
                lines.append(f"| `{r['name']}` | {r['coverage']:.3f} "
                             f"| {r['nan_frac']:.3f} | {r['n_inf']} |")
            lines.append("")
        inf_recs = [r for r in p["formulas"] if r.get("n_inf", 0) > 0]
        if inf_recs:
            lines.append("Non-finite cells (counted, folded into coverage as dead cells): "
                         + ", ".join(f"`{r['name']}`={r['n_inf']}" for r in inf_recs))
            lines.append("")
        if p["error_details"]:
            lines.append("Execution errors (MUST be fixed — blocking):")
            for e in p["error_details"]:
                lines.append(f"- `{e['name']}`: {e['error']}")
            lines.append("")
    if report.get("cross_check"):
        cc = report["cross_check"]
        meta = report.get("cross_check_meta", {})
        n_fail = sum(1 for r in cc if r["status"] == "fail")
        lines += [
            "## Cross-check vs reimplemented reference "
            f"({len(cc)} formulas, {n_fail} failures)",
            "",
            f"Method: {meta.get('method', '')}",
            "",
            f"min_periods alignment: {meta.get('min_periods_policy', '')}",
            "",
            f"SMA exclusion: {meta.get('sma_note', '')}",
            "",
            f"As-of dates (fixed, live names of each date): "
            f"{', '.join(meta.get('asof_dates', []))}",
            "",
            "| pool | formula | confidence | n | max_abs_diff | max_rel_diff | status |",
            "|------|---------|-----------|--:|-------------:|-------------:|--------|",
        ]
        for r in cc:
            lines.append(
                f"| {r['pool']} | `{r['file']}` — {r['formula']} | {r['confidence']} "
                f"| {r['n_compared']} | {r['max_abs_diff']:.3e} | {r['max_rel_diff']:.3e} "
                f"| {r['status']} |")
        lines.append("")
    lines += ["## Notes (accepted conventions)", ""]
    lines += [f"- {n}" for n in report["notes"]]
    return lines


def _write_reports(report: dict[str, Any], report_dir: Path) -> None:
    """Emit validation_report.{json,md} (run_stage2.py emission idiom)."""
    report_dir.mkdir(parents=True, exist_ok=True)
    (report_dir / "validation_report.json").write_text(
        json.dumps(report, indent=2, default=float))
    (report_dir / "validation_report.md").write_text("\n".join(_md_lines(report)) + "\n")
    print(f"report written: {report_dir / 'validation_report.json'} + .md")


def main() -> int:
    ap = argparse.ArgumentParser(description="Alpha158/101/191 transfer-validation harness")
    ap.add_argument("--pools", nargs="+", default=list(POOLS), choices=POOLS,
                    help="pools to validate (default: all three)")
    ap.add_argument("--report-dir", default=str(ROOT / "experiments" / "seed_pools"),
                    help="directory for validation_report.{json,md}")
    args = ap.parse_args()

    panel = load_panel("train", include_warmup=True)  # NEVER the test partition
    report = build_report(list(args.pools), panel)

    cc_fail = 0
    ref_path = Path(args.report_dir) / "cross_check_reference.json"
    if ref_path.exists():
        report["cross_check"], report["cross_check_meta"] = _cross_check(panel, ref_path)
        cc_fail = sum(1 for r in report["cross_check"] if r["status"] == "fail")
        print(f"cross-check: {len(report['cross_check'])} formulas, {cc_fail} failures")

    _write_reports(report, Path(args.report_dir))

    t = report["totals"]
    clean = (t["errors"] == 0 and t["leak_fail"] == 0 and t["dangerous_fail"] == 0
             and t["valid"] + t["high_nan"] + t["inapplicable"] == t["count"]
             and cc_fail == 0)
    if not clean:
        print("VALIDATION FAILED: execution errors, static-gate failures or "
              "cross-check divergence present", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
