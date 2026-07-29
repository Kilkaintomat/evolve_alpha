"""Render the Alpha191 (GTJA) seed pool FROM the committed formula inventory.

The single source of truth is `experiments/seed_pools/alpha191_formula_inventory.md` — OUR DSL
transcription of the 191 Guotai-Junan Alpha191 formulas (Plan 04-04 Task 1). This script parses
that table and emits one `entrypoint(panel) -> factor` seed file per formula into
`src/seed_pools/alpha191/`, citing `GTJA #N` in each docstring. It never ports the unlicensed
wpwpwp reference code; it only materialises the inventory rows we already committed.

Run: `PYTHONPATH=src .venv/bin/python scripts/gen_alpha191.py`
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INVENTORY = ROOT / "experiments" / "seed_pools" / "alpha191_formula_inventory.md"
POOL_DIR = ROOT / "src" / "seed_pools" / "alpha191"

# Operator vocabularies (kept in sync with helper.__all__ and seed_pools.ops.__all__); used only
# to emit minimal, correct import lines per seed. Matching is word-boundary so TS_RANK never
# pulls in a bare RANK import, etc.
HELPER_OPS = ("RANK", "ZSCORE", "SCALE", "TS_MEAN", "TS_STD", "TS_SKEW", "TS_MAX", "TS_MIN",
              "TS_SUM", "TS_RANK", "TS_ARGMAX", "TS_ARGMIN", "EMA", "DELTA", "SHIFT",
              "DECAYLINEAR", "REGBETA", "CORR", "TS_CORR", "SIGN", "LOG")
POOL_OPS = ("COVARIANCE", "SIGNEDPOWER", "PRODUCT", "SLOPE_T", "RSQUARE_T", "RESI_T", "QUANTILE",
            "GREATER", "LESS", "IMAX", "IMIN", "SMA_CN", "WMA_CN", "COUNT", "SUMIF", "HIGHDAY",
            "LOWDAY", "REGRESI")

# field token -> prelude line; ret/pc depend on c (declared first when needed)
VARMAP = {
    "c": 'c = panel["close"].unstack("secid")',
    "o": 'o = panel["open"].unstack("secid")',
    "h": 'h = panel["high"].unstack("secid")',
    "l": 'l = panel["low"].unstack("secid")',
    "v": 'v = panel["volume"].unstack("secid")',
    "vw": 'vw = panel["vwap"].unstack("secid")',
    "val": 'val = panel["value"].unstack("secid")',
    # fill_method=None: пропущенный бар обязан остаться NaN. С протяжкой (умолчание pandas,
    # к тому же deprecated) день без сделок превращается в нулевую доходность, а весь ход
    # цены за простой садится на первый бар после него.
    "ret": "ret = c.pct_change(fill_method=None)",
    "pc": "pc = c.shift(1)",
    "bm": 'bm = panel["imoex"].groupby(level="begin").first()',
    # Уровень индекса и его доходность это разные величины. Формулы, где бенчмарк входит
    # признаком дня (выше/ниже вчерашнего), берут уровень; рыночная модель (#30, #149)
    # регрессирует доходность бумаги на ДОХОДНОСТЬ индекса, иначе наклон получается
    # порядка 1e-6 и бетой не является.
    "bmret": "bmret = bm.pct_change(fill_method=None)",
}
_ORDER = ["c", "o", "h", "l", "v", "vw", "val", "ret", "pc", "bm", "bmret"]

# Neutralise evolution/leak guard triggers that could appear in English docstring prose. Both
# gigaevo.programs.constants.DANGEROUS_PATTERNS (re.IGNORECASE) and factor_research.leakcheck
# scan docstrings, so a stray "open(" / "foundation" / 2020-date would silently reject the seed.
_DOC_SUBS: tuple[tuple[str, str], ...] = (
    (r"\bfoundation\b", "research substrate"),
    (r"\bpathlib\b", "path-lib"),
    (r"panel_loader", "panel-loader"),
    (r"load_panel", "load-panel"),
    (r"read_parquet", "read-parquet"),
    (r"read_csv", "read-csv"),
    (r"read_pickle", "read-pickle"),
    (r"read_hdf", "read-hdf"),
    (r"\bbackfill\b", "back-fill"),
    (r"\.bfill\s*\(", "back-fill "),
    (r"\.interpolate\s*\(", "interpolate "),
    (r"center\s*=\s*True", "centered"),
    (r"\[\s*::\s*-1\s*\]", "reversed"),
    (r"\b(open|file|input|eval|exec|raw_input)\s*\(", r"\1 "),
    (r"['\"]20[2-3]\d-\d{2}-\d{2}['\"]", "a recent date"),
)


def _sanitise_doc(text: str) -> str:
    """Make docstring prose safe for both static guards (see _DOC_SUBS)."""
    for pat, rep in _DOC_SUBS:
        text = re.sub(pat, rep, text, flags=re.IGNORECASE)
    return " ".join(text.split())  # collapse whitespace/newlines


def _load_inventory(path: Path = INVENTORY) -> list[dict]:
    """Parse the committed inventory markdown table into rows (the ONLY source of formula bodies)."""
    rows: list[dict] = []
    for line in path.read_text().splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 6 or not cells[0].isdigit():
            continue
        num, expr, fields, cls, conf, prov = cells[:6]
        rows.append({
            "num": int(num), "expr": expr, "fields": fields.split(),
            "cls": cls, "conf": conf, "prov": prov,
        })
    return rows


def _imports(expr: str) -> list[str]:
    lines = []
    used_h = [n for n in HELPER_OPS if re.search(rf"\b{n}\b", expr)]
    used_p = [n for n in POOL_OPS if re.search(rf"\b{n}\b", expr)]
    if "np." in expr:
        lines.append("import numpy as np")
    lines.append("import pandas as pd")
    lines.append("")
    if used_h:
        lines.append(f"from helper import {', '.join(used_h)}")
    if used_p:
        lines.append(f"from seed_pools.ops import {', '.join(used_p)}")
    return lines


def _prelude(fields: list[str]) -> list[str]:
    need = set(fields)
    if "ret" in need or "pc" in need:
        need.add("c")
    if "bmret" in need:
        need.add("bm")
    return [f"    {VARMAP[t]}" for t in _ORDER if t in need]


def _docstring(row: dict) -> str:
    n, cls, fields = row["num"], row["cls"], " ".join(row["fields"])
    note = ""
    m = re.search(r" — (.*)$", row["prov"])
    if m:
        note = " " + m.group(1)
    if cls == "benchmark-adapt":
        head = f"GTJA #{n} (benchmark-adapt): Guotai-Junan Alpha191 factor, adapted to the IMOEX benchmark (bm)."
    elif cls == "inapplicable-missing-field":
        head = f"GTJA #{n} (inapplicable-missing-field): Guotai-Junan Alpha191 factor; a required field is absent from the MOEX panel."
    else:
        head = f"GTJA #{n}: Guotai-Junan Alpha191 factor."
    body = f"{head}{note} Data: {fields}."
    return _sanitise_doc(body)


def _render(row: dict) -> str:
    doc = _docstring(row)
    lines = [f'"""{doc}"""', "from __future__ import annotations", ""]
    lines += _imports(row["expr"])
    lines += ["", "", "def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:"]
    if row["cls"] == "inapplicable-missing-field":
        # documented stub: all-NaN wide frame (recorded inapplicable-missing-field, not an error)
        lines += ['    c = panel["close"].unstack("secid")', "    return c * float('nan')"]
    else:
        lines += _prelude(row["fields"])
        lines += [f"    return {row['expr']}"]
    return "\n".join(lines) + "\n"


def _fname(num: int) -> str:
    return f"seed_a191_{num:03d}.py"


def generate() -> list[dict]:
    from seed_pools.manifest import write_manifest

    POOL_DIR.mkdir(parents=True, exist_ok=True)
    rows = _load_inventory()
    assert len(rows) == 191, f"inventory has {len(rows)} rows, expected 191"
    written: list[str] = []
    for row in rows:
        path = POOL_DIR / _fname(row["num"])
        path.write_text(_render(row))
        written.append(path.name)
    write_manifest("alpha191", written)
    _augment_manifest(rows)
    return rows


def _augment_manifest(rows: list[dict]) -> None:
    """Add benchmark_adapt / inapplicable disposition lists (from the inventory) to index.json."""
    index = POOL_DIR / "index.json"
    data = json.loads(index.read_text())
    data["benchmark_adapt"] = [_fname(r["num"]) for r in rows if r["cls"] == "benchmark-adapt"]
    data["inapplicable"] = [_fname(r["num"]) for r in rows
                            if r["cls"] == "inapplicable-missing-field"]
    index.write_text(json.dumps(data, indent=2, ensure_ascii=False))


def _smoke(rows: list[dict], n: int) -> int:
    """Execute a representative sample through check_factor_code (scan + prefix-replay), fail-loud.

    The sample is forced to include >=1 benchmark-adapt (#182), >=1 SMA_CN formula, and
    >=3 low-confidence formulas — the rows Plan 04-05 cross-checks first.
    """
    sys.path.insert(0, str(ROOT / "src"))
    sys.path.insert(0, str(ROOT / "src" / "alpha_factors"))  # resolve `from helper import ...`
    from foundation.panel_loader import load_panel
    from factor_research.leakcheck import check_factor_code

    by_num = {r["num"]: r for r in rows}
    picked: list[int] = []

    def add(num: int) -> None:
        if num in by_num and num not in picked:
            picked.append(num)

    add(182)  # benchmark-adapt using imoex
    for r in rows:  # a second benchmark-adapt if present
        if r["cls"] == "benchmark-adapt":
            add(r["num"])
            break
    for r in rows:  # >=1 SMA_CN formula
        if "SMA_CN" in r["expr"]:
            add(r["num"])
            break
    lows = [r["num"] for r in rows if r["conf"] == "low"]
    for num in lows[:3]:  # >=3 low-confidence
        add(num)
    # fill with evenly spaced formulas up to n
    step = max(1, len(rows) // max(1, n))
    for r in rows[::step]:
        if len(picked) >= n:
            break
        add(r["num"])
    picked = sorted(picked)[:max(n, len(picked))]

    panel = load_panel("train", include_warmup=True)
    print(f"smoke: panel {panel.shape}, {len(picked)} seeds: {picked}")
    failures: list[tuple[int, str]] = []
    for num in picked:
        code = (POOL_DIR / _fname(num)).read_text()
        res = check_factor_code(code, panel)
        conf = by_num[num]["conf"]
        cls = by_num[num]["cls"]
        if not res["ok"]:
            why = (res["static_findings"][0]["reason"] if res["static_findings"]
                   else res["replay"].get("error") or f"replay mismatch {res['replay']}")
            failures.append((num, why))
            print(f"  #{num:3d} [{cls}/{conf}] FAIL: {why}")
        else:
            print(f"  #{num:3d} [{cls}/{conf}] ok")
    if failures:
        print(f"\nSMOKE FAILED ({len(failures)} seed(s) must execute and be causal):")
        for num, why in failures:
            print(f"  #{num}: {why}")
        return 1
    print(f"\nsmoke OK: {len(picked)}/{len(picked)} seeds clean (scan + prefix-replay)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Render the Alpha191 seed pool from the inventory.")
    ap.add_argument("--smoke", type=int, metavar="N", default=0,
                    help="after generating, run N sampled seeds through check_factor_code (fail-loud)")
    args = ap.parse_args()
    rows = generate()
    print(f"generated {len(rows)} Alpha191 seeds into {POOL_DIR.relative_to(ROOT)}")
    if args.smoke:
        return _smoke(rows, args.smoke)
    return 0


if __name__ == "__main__":
    sys.exit(main())
