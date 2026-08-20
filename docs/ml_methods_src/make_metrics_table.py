"""Portfolio-metric table for the ML methods report.

Recomputes per-stock mode-A pnl from the bench signal files
(experiments/ts_alpha_bench/<model>_w504/signals_<sid>.parquet) with the
CURRENT ts_alpha.metrics code, so Sharpe and Sortino follow the raw (no
RUONIA deduction) convention. The bench_metrics.csv on disk predates that
convention for Sortino and is not reused here.

Output: gen/tab_bench_portfolio.tex (median across stocks per model,
window 504, slices VAL and TEST).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from ts_alpha.exec_modes import mode_a_stream          # noqa: E402
from ts_alpha.metrics import stream_metrics, slice_mask  # noqa: E402

BENCH = ROOT / "experiments" / "ts_alpha_bench"
FEE = 3e-4
WINDOW = "w504"
MODELS = [("lgbm", "LightGBM"), ("xgb", "XGBoost"), ("catboost", "CatBoost"),
          ("rf", "Random Forest"), ("logreg", "LogReg"),
          ("lstm", "LSTM"), ("gru", "GRU"), ("alstm", "ALSTM")]
COLS = ["net_pnl", "cagr", "sharpe", "sortino", "max_drawdown", "calmar"]


def load_returns() -> pd.DataFrame:
    parts = [pd.read_parquet(ROOT / "data" / "panel" / f"{p}.parquet",
                             columns=["ret"]) for p in ("train", "val", "test")]
    ret = pd.concat(parts)["ret"].unstack("secid")
    return ret.sort_index()


def main() -> None:
    ret_wide = load_returns()
    rows = []
    for key, label in MODELS:
        d = BENCH / f"{key}_{WINDOW}"
        cards = {"val": [], "test": []}
        for f in sorted(d.glob("signals_*.parquet")):
            sid = f.stem.replace("signals_", "")
            if sid not in ret_wide.columns:
                continue
            sig = pd.read_parquet(f)["s"]
            ret = ret_wide[sid]          # full calendar, as in the bench runner
            pnl = mode_a_stream(sig.reindex(ret.index).fillna(0.0), ret, FEE)
            for which in ("val", "test"):
                m = slice_mask(pnl.index, which)
                sl = pnl[m.values]
                # деградировавший поток (модель неактивна на срезе) не входит в
                # медианы: bench_metrics.csv писал для них NaN, та же конвенция
                if float(sl.std()) < 1e-9:
                    continue
                cards[which].append(stream_metrics(sl))
        for which in ("val", "test"):
            med = pd.DataFrame(cards[which])[COLS].median()
            rows.append({"model": label, "slice": which, **med.to_dict()})
    tab = pd.DataFrame(rows)

    def fmt_pct(v: float) -> str:
        return f"{v * 100:+.1f}" if np.isfinite(v) else "--"

    def fmt_ratio(v: float) -> str:
        return f"{v:+.2f}" if np.isfinite(v) else "--"

    lines = [
        r"\begin{tabular}{lrrrrrr}", r"\toprule",
        r"Модель & PnL, \% & CAGR, \% & Шарп & Сортино & MDD, \% & Кальмар\\",
        r"\midrule",
    ]
    for which, title in (("val", "VAL 2023--2024"), ("test", "TEST 2025--2026")):
        lines.append(rf"\multicolumn{{7}}{{l}}{{\itshape {title}}}\\")
        for _, r in tab[tab["slice"] == which].iterrows():
            lines.append(
                f"{r['model']} & {fmt_pct(r['net_pnl'])} & {fmt_pct(r['cagr'])} & "
                f"{fmt_ratio(r['sharpe'])} & {fmt_ratio(r['sortino'])} & "
                f"{r['max_drawdown'] * 100:.1f} & {fmt_ratio(r['calmar'])}\\\\")
        if which == "val":
            lines.append(r"\midrule")
    lines += [r"\bottomrule", r"\end{tabular}"]
    out = Path(__file__).parent / "gen" / "tab_bench_portfolio.tex"
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"written {out}")
    print(tab.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
