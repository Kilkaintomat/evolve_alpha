#!/usr/bin/env python
"""Parametric generator for the Alpha158 seed pool (qlib Alpha158DL.get_feature_config()).

Renders standalone entrypoint(panel)->factor seed files into src/seed_pools/alpha158/: 9 KBAR
+ 4 price + 29 rolling families x windows [5,10,20,30,60] = 145 rolling = 158 features. Each
file ports one raw qlib Alpha158 expression to the wide (begin x secid) MOEX panel. Docstrings
are sanitised so no generated file trips either static guard - factor_research.leakcheck
scan_source (case-sensitive, Stage 2) or gigaevo DANGEROUS_PATTERNS (re.IGNORECASE, evolution
time). Nothing is written into initial_programs/ (that would activate the pool as live seeds
and violate SEED-04). Source: microsoft/qlib qlib/contrib/data/loader.py (MIT).

Usage:  PYTHONPATH=src .venv/bin/python scripts/gen_alpha158.py [--out DIR]
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT = ROOT / "src" / "seed_pools" / "alpha158"
WINDOWS = [5, 10, 20, 30, 60]
CITE = "qlib Alpha158DL.get_feature_config()"

# Column-read snippets shared by every seed body (Russian per-line comments per convention).
_RD = {
    "o": 'o = panel["open"].unstack("secid")    # цены открытия',
    "h": 'h = panel["high"].unstack("secid")    # максимумы дня',
    "lo": 'lo = panel["low"].unstack("secid")   # минимумы дня',
    "c": 'c = panel["close"].unstack("secid")   # цены закрытия',
    "v": 'v = panel["volume"].unstack("secid")  # объёмы в штуках',
    "vw": 'vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)',
}

# Docstring sanitisation: replace any substring that would trip either static guard. Both sets
# are scanned over docstring prose (DANGEROUS_PATTERNS compiles with re.IGNORECASE), so phrases
# like "the open (auction) price" or the tokens pathlib/foundation silently reject the seed.
_DOC_SUBS: tuple[tuple[str, str], ...] = (
    (r"open\s*\(", "opening "),            # \bopen\s*\(   (DANGEROUS_PATTERNS)
    (r"input\s*\(", "field "),             # \binput\s*\(
    (r"file\s*\(", "series "),             # \bfile\s*\(
    (r"eval\s*\(", "assessment "),         # \beval\s*\(
    (r"exec\s*\(", "run "),                # \bexec\s*\(
    (r"import\s+os\b", "system access"),   # \bimport\s+os\b
    (r"pathlib", "path-lib"),              # leakcheck \bpathlib\b
    (r"foundation", "base-layer"),         # leakcheck foundation / foundation.
    (r"panel_loader", "panel-source"),     # leakcheck panel_loader
    (r"load_panel", "panel-fetch"),        # leakcheck load_panel
    (r"read_(parquet|csv|pickle|hdf)", r"read-\1"),  # leakcheck self-load guards
    (r"(20[2-3]\d)-(\d{2})-(\d{2})", r"\1.\2.\3"),   # break 2020+ date literal (M1)
)


def _sanitise_doc(s: str) -> str:
    """Strip substrings that would trip leakcheck.scan_source or DANGEROUS_PATTERNS (IGNORECASE)."""
    for pat, repl in _DOC_SUBS:
        s = re.sub(pat, repl, s, flags=re.IGNORECASE)
    return s


def _imports(helper_ops: list[str], pool_ops: list[str]) -> list[str]:
    """Build operator import lines: bare `helper` + `seed_pools.ops` (both on the evolution path)."""
    out: list[str] = []
    if helper_ops:
        out.append("from helper import " + ", ".join(helper_ops))
    if pool_ops:
        out.append("from seed_pools.ops import " + ", ".join(pool_ops))
    return out


def _render(name: str, imports: list[str], doc: str, body_lines: list[str]) -> str:
    """Assemble one seed source: sanitised docstring + future import + pandas + ops + entrypoint."""
    lines = [f'"""{_sanitise_doc(doc)}"""', "from __future__ import annotations", "",
             "import pandas as pd"]
    if imports:
        lines += ["", *imports]
    lines += ["", "", "def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:"]
    lines += ["    " + b for b in body_lines]
    return "\n".join(lines) + "\n"


def _write(out_dir: Path, filename: str, source: str) -> None:
    """Create out_dir if needed and write one seed file."""
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / filename).write_text(source)


# --- family 1: KBAR (9) + raw price (4) ----------------------------------------

def _kbar_price_specs() -> list[tuple[str, str, list[str], list[str], list[str], str]]:
    """9 hard-coded KBAR features + 4 raw-price features (qlib Alpha158 kbar + price groups).

    Each tuple is (stem, docstring, helper_ops, pool_ops, read_keys, return_expr). eps=1e-12 on
    the (high-low) denominators exactly mirrors the qlib loader expressions.
    """
    return [
        ("kmid",
         f"Alpha158 KMID: candle body, close minus open over open. {CITE} feature; sign and size "
         f"of the daily body normalised by the opening level. Data: open, close.",
         [], [], ["o", "c"], "(c - o) / o"),
        ("klen",
         f"Alpha158 KLEN: candle range, high minus low over open. {CITE} feature; total daily "
         f"amplitude normalised by the opening level. Data: open, high, low.",
         [], [], ["o", "h", "lo"], "(h - lo) / o"),
        ("kmid2",
         f"Alpha158 KMID2: body over range, close minus open over high minus low. {CITE} feature; "
         f"where the close sits inside the day range. Data: open, high, low, close.",
         [], [], ["o", "h", "lo", "c"], "(c - o) / (h - lo + 1e-12)"),
        ("kup",
         f"Alpha158 KUP: upper shadow, high minus the greater of open and close over open. {CITE} "
         f"feature; length of the upper wick above the body. Data: open, high, close.",
         [], ["GREATER"], ["o", "h", "c"], "(h - GREATER(o, c)) / o"),
        ("kup2",
         f"Alpha158 KUP2: upper shadow over range. {CITE} feature; upper wick normalised by the "
         f"day range. Data: open, high, low, close.",
         [], ["GREATER"], ["o", "h", "lo", "c"], "(h - GREATER(o, c)) / (h - lo + 1e-12)"),
        ("klow",
         f"Alpha158 KLOW: lower shadow, the lesser of open and close minus low over open. {CITE} "
         f"feature; length of the lower wick below the body. Data: open, low, close.",
         [], ["LESS"], ["o", "lo", "c"], "(LESS(o, c) - lo) / o"),
        ("klow2",
         f"Alpha158 KLOW2: lower shadow over range. {CITE} feature; lower wick normalised by the "
         f"day range. Data: open, high, low, close.",
         [], ["LESS"], ["o", "h", "lo", "c"], "(LESS(o, c) - lo) / (h - lo + 1e-12)"),
        ("ksft",
         f"Alpha158 KSFT: shift, twice close minus high minus low over open. {CITE} feature; close "
         f"position versus the day midpoint. Data: open, high, low, close.",
         [], [], ["o", "h", "lo", "c"], "(2 * c - h - lo) / o"),
        ("ksft2",
         f"Alpha158 KSFT2: shift over range, twice close minus high minus low over high minus low. "
         f"{CITE} feature; close-to-midpoint normalised by the day range. Data: high, low, close.",
         [], [], ["h", "lo", "c"], "(2 * c - h - lo) / (h - lo + 1e-12)"),
        ("open0",
         f"Alpha158 OPEN0: opening price over close. {CITE} feature; raw open level relative to the "
         f"latest close. Data: open, close.",
         [], [], ["o", "c"], "o / c"),
        ("high0",
         f"Alpha158 HIGH0: high over close. {CITE} feature; raw high level relative to the latest "
         f"close. Data: high, close.",
         [], [], ["h", "c"], "h / c"),
        ("low0",
         f"Alpha158 LOW0: low over close. {CITE} feature; raw low level relative to the latest "
         f"close. Data: low, close.",
         [], [], ["lo", "c"], "lo / c"),
        ("vwap0",
         f"Alpha158 VWAP0: vwap over close. {CITE} feature; volume-weighted average price relative "
         f"to the latest close. Data: vwap, close.",
         [], [], ["vw", "c"], "vw / c"),
    ]


def _emit(out_dir: Path, stem: str, doc: str, helper_ops: list[str], pool_ops: list[str],
          reads: list[str], extra: list[str], ret: str) -> str:
    """Render + write one seed from a family spec; return its filename (with .py)."""
    body = [_RD[k] for k in reads] + list(extra)
    body += [f"return {ret}  # итоговый признак Alpha158 (wide begin x secid)"]
    filename = f"seed_a158_{stem}.py"
    _write(out_dir, filename, _render(stem.upper(), _imports(helper_ops, pool_ops), doc, body))
    return filename


# --- family 2: 29 rolling operators x windows [5,10,20,30,60] (145) -------------

def _rolling_family_specs() -> list[tuple[str, list[str], list[str], list[str], list[str], str, str]]:
    """The 29 rolling Alpha158 families, one template each (parametrised by window {d}).

    Each tuple is (fam, helper_ops, pool_ops, read_keys, extra_body_lines, return_expr, doc);
    "{d}" is substituted per window. Every expression is the raw qlib loader definition (÷close
    or ÷volume normalisations, eps=1e-12), ported to trailing wide-frame operators. qlib defines
    ROC as Ref($close,d)/$close (past-over-current), reproduced verbatim here.
    """
    cite = "qlib Alpha158DL.get_feature_config()"
    return [
        ("roc", ["SHIFT"], [], ["c"], [], "SHIFT(c, {d}) / c",
         f"Alpha158 ROC{{d}}: rate of change, close {{d}} bars ago over the latest close. {cite} "
         f"feature; trailing price ratio, past-over-current per qlib. Data: close."),
        ("ma", ["TS_MEAN"], [], ["c"], [], "TS_MEAN(c, {d}) / c",
         f"Alpha158 MA{{d}}: simple moving average of close over {{d}} bars, over the latest close. "
         f"{cite} feature; trend level with the price unit removed. Data: close."),
        ("std", ["TS_STD"], [], ["c"], [], "TS_STD(c, {d}) / c",
         f"Alpha158 STD{{d}}: standard deviation of close over {{d}} bars, over the latest close. "
         f"{cite} feature; realised volatility of the price level. Data: close."),
        ("beta", [], ["SLOPE_T"], ["c"], [], "SLOPE_T(c, {d}) / c",
         f"Alpha158 BETA{{d}}: slope of close on the time ramp over {{d}} bars, over close. {cite} "
         f"feature; trend speed per bar with the price unit removed. Data: close."),
        ("rsqr", [], ["RSQUARE_T"], ["c"], [], "RSQUARE_T(c, {d})",
         f"Alpha158 RSQR{{d}}: R-squared of close on the time ramp over {{d}} bars. {cite} feature; "
         f"how linear the trend is over the window. Data: close."),
        ("resi", [], ["RESI_T"], ["c"], [], "RESI_T(c, {d}) / c",
         f"Alpha158 RESI{{d}}: residual of close on the time ramp at the current bar over {{d}} bars, "
         f"over close. {cite} feature; deviation from the fitted trend. Data: close."),
        ("max", ["TS_MAX"], [], ["h", "c"], [], "TS_MAX(h, {d}) / c",
         f"Alpha158 MAX{{d}}: highest high over {{d}} bars, over the latest close. {cite} feature; "
         f"upper channel level normalised. Data: high, close."),
        ("min", ["TS_MIN"], [], ["lo", "c"], [], "TS_MIN(lo, {d}) / c",
         f"Alpha158 MIN{{d}}: lowest low over {{d}} bars, over the latest close. {cite} feature; "
         f"lower channel level normalised. Data: low, close."),
        ("qtlu", [], ["QUANTILE"], ["c"], [], "QUANTILE(c, {d}, 0.8) / c",
         f"Alpha158 QTLU{{d}}: 80th percentile of close over {{d}} bars, over the latest close. "
         f"{cite} feature; upper quantile band of the price. Data: close."),
        ("qtld", [], ["QUANTILE"], ["c"], [], "QUANTILE(c, {d}, 0.2) / c",
         f"Alpha158 QTLD{{d}}: 20th percentile of close over {{d}} bars, over the latest close. "
         f"{cite} feature; lower quantile band of the price. Data: close."),
        ("rank", ["TS_RANK"], [], ["c"], [], "TS_RANK(c, {d})",
         f"Alpha158 RANK{{d}}: percentile of the current close within its trailing {{d}} bars. "
         f"{cite} feature; time-series rank of the price level. Data: close."),
        ("rsv", ["TS_MAX", "TS_MIN"], [], ["h", "lo", "c"], [],
         "(c - TS_MIN(lo, {d})) / (TS_MAX(h, {d}) - TS_MIN(lo, {d}) + 1e-12)",
         f"Alpha158 RSV{{d}}: where the close sits in the {{d}}-bar high-low channel, in [0, 1]. "
         f"{cite} feature; stochastic channel position. Data: high, low, close."),
        ("imax", [], ["IMAX"], ["h"], [], "IMAX(h, {d}) / {d}",
         f"Alpha158 IMAX{{d}}: position of the highest high inside the {{d}}-bar window over {{d}}. "
         f"{cite} feature; Aroon-style recency of the high. Data: high."),
        ("imin", [], ["IMIN"], ["lo"], [], "IMIN(lo, {d}) / {d}",
         f"Alpha158 IMIN{{d}}: position of the lowest low inside the {{d}}-bar window over {{d}}. "
         f"{cite} feature; Aroon-style recency of the low. Data: low."),
        ("imxd", [], ["IMAX", "IMIN"], ["h", "lo"], [], "(IMAX(h, {d}) - IMIN(lo, {d})) / {d}",
         f"Alpha158 IMXD{{d}}: signed gap between the high and low positions in the {{d}}-bar window "
         f"over {{d}}. {cite} feature; Aroon oscillator proxy. Data: high, low."),
        ("corr", ["TS_CORR", "LOG"], [], ["c", "v"], [], "TS_CORR(c, LOG(v + 1), {d})",
         f"Alpha158 CORR{{d}}: correlation of close with log volume over {{d}} bars. {cite} feature; "
         f"price-volume co-movement. Data: close, volume."),
        ("cord", ["TS_CORR", "LOG", "SHIFT"], [], ["c", "v"],
         ["pr = c / SHIFT(c, 1)                # дневное отношение цен",
          "vr = LOG(v / SHIFT(v, 1) + 1)       # лог-отношение объёмов"],
         "TS_CORR(pr, vr, {d})",
         f"Alpha158 CORD{{d}}: correlation of the price ratio with the log volume ratio over {{d}} "
         f"bars. {cite} feature; change-vs-change price-volume link. Data: close, volume."),
        ("cntp", ["TS_MEAN", "SHIFT"], [], ["c"],
         ["up = (c > SHIFT(c, 1)).astype(float)  # индикатор дня роста"],
         "TS_MEAN(up, {d})",
         f"Alpha158 CNTP{{d}}: share of up days over the past {{d}} bars. {cite} feature; fraction "
         f"of rising closes. Data: close."),
        ("cntn", ["TS_MEAN", "SHIFT"], [], ["c"],
         ["dn = (c < SHIFT(c, 1)).astype(float)  # индикатор дня падения"],
         "TS_MEAN(dn, {d})",
         f"Alpha158 CNTN{{d}}: share of down days over the past {{d}} bars. {cite} feature; fraction "
         f"of falling closes. Data: close."),
        ("cntd", ["TS_MEAN", "SHIFT"], [], ["c"],
         ["up = (c > SHIFT(c, 1)).astype(float)  # дни роста",
          "dn = (c < SHIFT(c, 1)).astype(float)  # дни падения"],
         "TS_MEAN(up, {d}) - TS_MEAN(dn, {d})",
         f"Alpha158 CNTD{{d}}: up-day share minus down-day share over {{d}} bars. {cite} feature; "
         f"net directional count. Data: close."),
        ("sump", ["TS_SUM", "SHIFT"], ["GREATER"], ["c"],
         ["dc = c - SHIFT(c, 1)                 # дневное приращение close"],
         "TS_SUM(GREATER(dc, 0.0), {d}) / (TS_SUM(dc.abs(), {d}) + 1e-12)",
         f"Alpha158 SUMP{{d}}: total gain over the absolute total move across {{d}} bars. {cite} "
         f"feature; RSI-style up ratio. Data: close."),
        ("sumn", ["TS_SUM", "SHIFT"], ["GREATER"], ["c"],
         ["dc = c - SHIFT(c, 1)                 # дневное приращение close"],
         "TS_SUM(GREATER(-dc, 0.0), {d}) / (TS_SUM(dc.abs(), {d}) + 1e-12)",
         f"Alpha158 SUMN{{d}}: total loss over the absolute total move across {{d}} bars. {cite} "
         f"feature; RSI-style down ratio. Data: close."),
        ("sumd", ["TS_SUM", "SHIFT"], ["GREATER"], ["c"],
         ["dc = c - SHIFT(c, 1)                 # дневное приращение close"],
         "(TS_SUM(GREATER(dc, 0.0), {d}) - TS_SUM(GREATER(-dc, 0.0), {d})) / (TS_SUM(dc.abs(), {d}) + 1e-12)",
         f"Alpha158 SUMD{{d}}: gain minus loss over the absolute total move across {{d}} bars. "
         f"{cite} feature; RSI-style net ratio. Data: close."),
        ("vma", ["TS_MEAN"], [], ["v"], [], "TS_MEAN(v, {d}) / (v + 1e-12)",
         f"Alpha158 VMA{{d}}: volume moving average over {{d}} bars, over the latest volume. {cite} "
         f"feature; volume trend normalised. Data: volume."),
        ("vstd", ["TS_STD"], [], ["v"], [], "TS_STD(v, {d}) / (v + 1e-12)",
         f"Alpha158 VSTD{{d}}: volume standard deviation over {{d}} bars, over the latest volume. "
         f"{cite} feature; volume volatility normalised. Data: volume."),
        ("wvma", ["TS_STD", "TS_MEAN", "SHIFT"], [], ["c", "v"],
         ["wv = (c / SHIFT(c, 1) - 1.0).abs() * v  # ход цены, взвешенный объёмом"],
         "TS_STD(wv, {d}) / (TS_MEAN(wv, {d}) + 1e-12)",
         f"Alpha158 WVMA{{d}}: volume-weighted price-move volatility over {{d}} bars. {cite} feature; "
         f"dispersion over mean of |price move| times volume. Data: close, volume."),
        ("vsump", ["TS_SUM", "SHIFT"], ["GREATER"], ["v"],
         ["dv = v - SHIFT(v, 1)                 # дневное приращение объёма"],
         "TS_SUM(GREATER(dv, 0.0), {d}) / (TS_SUM(dv.abs(), {d}) + 1e-12)",
         f"Alpha158 VSUMP{{d}}: total volume rise over the absolute total volume move across {{d}} "
         f"bars. {cite} feature; volume RSI up ratio. Data: volume."),
        ("vsumn", ["TS_SUM", "SHIFT"], ["GREATER"], ["v"],
         ["dv = v - SHIFT(v, 1)                 # дневное приращение объёма"],
         "TS_SUM(GREATER(-dv, 0.0), {d}) / (TS_SUM(dv.abs(), {d}) + 1e-12)",
         f"Alpha158 VSUMN{{d}}: total volume drop over the absolute total volume move across {{d}} "
         f"bars. {cite} feature; volume RSI down ratio. Data: volume."),
        ("vsumd", ["TS_SUM", "SHIFT"], ["GREATER"], ["v"],
         ["dv = v - SHIFT(v, 1)                 # дневное приращение объёма"],
         "(TS_SUM(GREATER(dv, 0.0), {d}) - TS_SUM(GREATER(-dv, 0.0), {d})) / (TS_SUM(dv.abs(), {d}) + 1e-12)",
         f"Alpha158 VSUMD{{d}}: volume rise minus drop over the absolute total volume move across "
         f"{{d}} bars. {cite} feature; volume RSI net ratio. Data: volume."),
    ]


def generate(out_dir: Path) -> list[str]:
    """Generate all 158 Alpha158 seeds (13 KBAR+price, 145 rolling); return the filenames."""
    files: list[str] = []
    for stem, doc, hops, pops, reads, ret in _kbar_price_specs():
        files.append(_emit(out_dir, stem, doc, hops, pops, reads, [], ret))
    for fam, hops, pops, reads, extra_t, ret_t, doc_t in _rolling_family_specs():
        for d in WINDOWS:
            ds = str(d)
            doc = doc_t.replace("{d}", ds)
            extra = [e.replace("{d}", ds) for e in extra_t]
            ret = ret_t.replace("{d}", ds)
            files.append(_emit(out_dir, f"{fam}{d}", doc, hops, pops, reads, extra, ret))
    return files


# --- smoke: run a representative subset on the real train panel ----------------

# One representative per structural pattern; the first 12 cover every new pool operator
# (GREATER, LESS, SLOPE_T, RSQUARE_T, RESI_T, QUANTILE, IMAX, IMIN) plus TS_CORR/LOG and the
# volume-weighted family, so `--smoke 12` exercises the whole operator kit.
REPRESENTATIVES = [
    "seed_a158_kmid",    # KBAR arithmetic body
    "seed_a158_kup",     # GREATER (elementwise max of open, close)
    "seed_a158_klow",    # LESS (elementwise min of open, close)
    "seed_a158_vwap0",   # raw price ratio (vwap / close)
    "seed_a158_beta20",  # SLOPE_T (regression on the time ramp)
    "seed_a158_rsqr20",  # RSQUARE_T
    "seed_a158_resi20",  # RESI_T
    "seed_a158_qtlu20",  # QUANTILE (0.8)
    "seed_a158_imax20",  # IMAX (index of the max inside the window)
    "seed_a158_imin20",  # IMIN
    "seed_a158_corr20",  # TS_CORR of close with LOG(volume + 1)
    "seed_a158_wvma20",  # volume-weighted price-move volatility
    "seed_a158_sump20",  # GREATER + TS_SUM (RSI-style up ratio)
    "seed_a158_rsv20",   # stochastic channel position
    "seed_a158_cord20",  # change-vs-change price-volume correlation
    "seed_a158_ma20",    # TS_MEAN
]


def smoke(n: int, out_dir: Path) -> None:
    """Execute N representative seeds on the real train panel and prove they are causal.

    Loads load_panel("train", include_warmup=True) - the FITNESS_PARTITION seeds see during
    evolution; test stays physically locked. Runs each representative's entrypoint via importlib
    and check_factor_code (static scan + prefix replay). Any exception or a failed leak check
    exits non-zero, mirroring scripts/smoke_eval.py's fail-loud contract.
    """
    import importlib.util

    src = ROOT / "src"
    sys.path.insert(0, str(src / "alpha_factors"))   # resolve `from helper import ...`
    sys.path.insert(0, str(src))                     # resolve `from seed_pools.ops import ...`
    from foundation.panel_loader import load_panel
    from factor_research.leakcheck import check_factor_code
    import pandas as pd

    panel = load_panel("train", include_warmup=True)   # never load_panel("test")
    names = panel.index.get_level_values("secid").nunique()
    print(f"panel {panel.shape} names {names}")
    reps = REPRESENTATIVES[:n]
    failures: list[tuple[str, str]] = []
    for stem in reps:
        path = out_dir / f"{stem}.py"
        try:
            spec = importlib.util.spec_from_file_location(stem, path)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            wide = mod.entrypoint(panel)
            wide = wide if isinstance(wide, pd.DataFrame) else wide.unstack("secid")
            res = check_factor_code(path.read_text(), panel)
            leak_ok = bool(res["ok"])
            cov = float(wide.notna().to_numpy().mean())
        except Exception as exc:  # noqa: BLE001 - a seed must never raise
            failures.append((stem, repr(exc)))
            print(f"{stem:22s} ERROR {exc!r:.100}")
            continue
        print(f"{stem:22s} shape={wide.shape} coverage={cov:.2f} leak={'ok' if leak_ok else 'FAIL'}")
        if not leak_ok:
            why = (res["static_findings"][0]["reason"] if res["static_findings"]
                   else f"replay {res['replay'].get('error') or res['replay']}")
            failures.append((stem, f"leak: {why}"))
    if failures:
        print("\nSMOKE FAILURES (each seed must execute and be causal):")
        for stem, why in failures:
            print(f"  {stem}: {why}")
        sys.exit(1)
    print(f"\nsmoke ok: {len(reps)} representative Alpha158 seeds execute and are causal on train")


def main() -> None:
    ap = argparse.ArgumentParser(description="Generate the Alpha158 seed pool.")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT,
                    help="output directory for the seed files")
    ap.add_argument("--smoke", type=int, default=0, metavar="N",
                    help="run N representative seeds on the train panel instead of generating")
    args = ap.parse_args()
    if args.smoke:
        smoke(args.smoke, args.out)
        return
    files = generate(args.out)
    from seed_pools.manifest import write_manifest

    index = write_manifest("alpha158", files)
    print(f"generated {len(files)} Alpha158 seeds -> {args.out}")
    print(f"manifest ({len(files)}) -> {index}")


if __name__ == "__main__":
    main()
