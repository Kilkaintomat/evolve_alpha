"""Характеристика рынка внутри вырезанных окон розыгрыша.

Читает fit_exclude.spec из run_meta.json прогона (или принимает спеку строкой) и по каждой
дыре считает поведение рынка: доходность индекса, волатильность, просадку внутри окна,
ширину роста по бумагам и кросс-секционный разброс. Диагностика для отчёта, на отбор не
влияет.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from foundation.market_series import market_return
from foundation.panel_loader import load_panel

ANNUAL_BARS = 252.0


def hole_stats(mkt: pd.Series, ret_wide: pd.DataFrame,
               lo: pd.Timestamp, hi: pd.Timestamp) -> dict:
    m = mkt[(mkt.index >= lo) & (mkt.index <= hi)].dropna()
    r = ret_wide[(ret_wide.index >= lo) & (ret_wide.index <= hi)]
    if m.empty:
        return {}
    equity = (1.0 + m).cumprod()
    dd = float((equity / equity.cummax() - 1.0).min())
    names_ret = (1.0 + r).prod(min_count=1) - 1.0
    names_ret = names_ret.dropna()
    return {
        "bars": int(len(m)),
        "mkt_ret": float(equity.iloc[-1] - 1.0),
        "mkt_vol_ann": float(m.std(ddof=1) * np.sqrt(ANNUAL_BARS)),
        "mkt_maxdd": dd,
        "up_days_frac": float((m > 0).mean()),
        "breadth_up": float((names_ret > 0).mean()) if len(names_ret) else float("nan"),
        "xs_disp": float(r.std(axis=1, ddof=1).median()),
        "n_names": int(len(names_ret)),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--meta", action="append", default=[],
                    help="путь к run_meta.json прогона (можно несколько)")
    ap.add_argument("--label", action="append", default=[],
                    help="подпись для каждого --meta, в том же порядке")
    args = ap.parse_args()

    panel = load_panel("train_val", include_warmup=True)
    mkt = market_return(panel)
    ret_wide = panel["ret"].unstack("secid").sort_index()

    for i, meta_path in enumerate(args.meta):
        meta = json.loads(Path(meta_path).read_text())
        label = args.label[i] if i < len(args.label) else meta.get("name", meta_path)
        windows = meta["fit_exclude"]["windows"]
        print(f"\n=== {label}: {len(windows)} дыр, эмбарго "
              f"{meta['fit_exclude']['embargo_bars']} ===")
        print("| # | окно | баров | индекс | вол год | просадка | дней вверх | бумаг вверх | разброс |")
        print("|---|---|---:|---:|---:|---:|---:|---:|---:|")
        rows = []
        for j, (lo, hi) in enumerate(windows):
            s = hole_stats(mkt, ret_wide, pd.Timestamp(lo), pd.Timestamp(hi))
            if not s:
                continue
            rows.append(s)
            print(f"| H{j} | {lo}..{hi} | {s['bars']} | {s['mkt_ret']:+.1%} | "
                  f"{s['mkt_vol_ann']:.1%} | {s['mkt_maxdd']:.1%} | "
                  f"{s['up_days_frac']:.0%} | {s['breadth_up']:.0%} | "
                  f"{s['xs_disp']:.2%} |")
        if rows:
            df = pd.DataFrame(rows)
            print(f"| — | ИТОГО | {int(df['bars'].sum())} | "
                  f"медиана {df['mkt_ret'].median():+.1%} | "
                  f"{df['mkt_vol_ann'].median():.1%} | {df['mkt_maxdd'].median():.1%} | "
                  f"{df['up_days_frac'].median():.0%} | {df['breadth_up'].median():.0%} | "
                  f"{df['xs_disp'].median():.2%} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
