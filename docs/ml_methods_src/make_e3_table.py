"""Portfolio-metric table for the E-3 cross-sectional section of the report.

Book B1, variants F1..F5 (exp_21..25): daily return streams
  VAL : experiments/comparison_e3/partition_cards/exp_<e>_daily_val[close].csv
  TEST: experiments/exp_<e>/champion/daily_holdout[close].csv
Benchmarks IMOEX (mcftrr total-return index) and RUONIA from the panel.
Metrics via ts_alpha.metrics.stream_metrics (raw Sharpe/Sortino convention).

Output: gen/tab_e3_portfolio.tex
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from ts_alpha.metrics import stream_metrics  # noqa: E402

VARIANTS = [(21, "F1 net\\_pnl"), (22, "F2 IC"), (23, "F3 ICIR"),
            (24, "F4 ricir"), (25, "F5 martin\\_recency")]
COLS = ["net_pnl", "cagr", "sharpe", "sortino", "max_drawdown", "calmar"]


def variant_stream(e: int, which: str) -> pd.Series:
    if which == "val":
        f = ROOT / "experiments" / "comparison_e3" / "partition_cards" / \
            f"exp_{e}_daily_val[close].csv"
    else:
        f = ROOT / "experiments" / f"exp_{e}" / "champion" / "daily_holdout[close].csv"
    df = pd.read_csv(f, parse_dates=["date"]).set_index("date")
    return df["ret"].astype(float).dropna()


def bench_streams() -> tuple[pd.Series, pd.Series]:
    parts = [pd.read_parquet(ROOT / "data" / "panel" / f"{p}.parquet",
                             columns=["mcftrr", "ruonia"]) for p in ("val", "test")]
    ctx = pd.concat(parts).groupby(level="begin").first().sort_index()
    imoex = ctx["mcftrr"].pct_change()
    ruonia = ctx["ruonia"].astype(float) / 100.0 / 252.0   # годовая ставка -> дневная
    return imoex, ruonia


def fmt_pct(v: float) -> str:
    return f"{v * 100:+.1f}" if np.isfinite(v) else "--"


def fmt_ratio(v: float) -> str:
    return f"{v:+.2f}" if np.isfinite(v) else "--"


def row_tex(label: str, c: dict, *, ratios: bool = True) -> str:
    parts = [label, fmt_pct(c["net_pnl"]), fmt_pct(c["cagr"])]
    parts += ([fmt_ratio(c["sharpe"]), fmt_ratio(c["sortino"])] if ratios else ["--", "--"])
    parts.append(f"{c['max_drawdown'] * 100:.1f}")
    parts.append(fmt_ratio(c["calmar"]) if ratios else "--")
    return " & ".join(parts) + r"\\"


def main() -> None:
    imoex, ruonia = bench_streams()
    spans = {"val": ("2023-01-01", "2024-12-31"), "test": ("2025-01-01", "2026-06-01")}
    lines = [
        r"\begin{tabular}{lrrrrrr}", r"\toprule",
        r"Вариант & PnL, \% & CAGR, \% & Шарп & Сортино & MDD, \% & Кальмар\\",
        r"\midrule",
    ]
    for which, title in (("val", "VAL 2023--2024"), ("test", "TEST 2025--2026")):
        lines.append(rf"\multicolumn{{7}}{{l}}{{\itshape {title}}}\\")
        for e, label in VARIANTS:
            c = stream_metrics(variant_stream(e, which))
            lines.append(row_tex(f"{label} (exp\\_{e})", c))
        lo, hi = spans[which]
        im = imoex.loc[lo:hi].dropna()
        ru = ruonia.loc[lo:hi].dropna()
        lines.append(row_tex("IMOEX (mcftrr)", stream_metrics(im)))
        lines.append(row_tex("RUONIA", stream_metrics(ru), ratios=False))
        if which == "val":
            lines.append(r"\midrule")
    lines += [r"\bottomrule", r"\end{tabular}"]
    out = Path(__file__).parent / "gen" / "tab_e3_portfolio.tex"
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"written {out}")


if __name__ == "__main__":
    main()
