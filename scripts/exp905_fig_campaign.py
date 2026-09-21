#!/usr/bin/env python
"""exp_905: капитал и просадка на окне кампании 2023-2024.

Читает готовые ряды campaign_test_<arm>.csv. Ничего не считает и окно не открывает:
ряды уже посчитаны прогонами cutout_wf_rankers.

Ось календарная: окно кампании — сплошные два года, в отличие от склейки дыр.

Запуск:
    .venv/bin/python scripts/exp905_fig_campaign.py
"""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT / "experiments" / "exp_905"
OUT = EXP / "selectors" / "k_curve" / "figs"
IMOEX = ROOT / "data" / "raw" / "imoex.csv"

SERIES = [
    (EXP / "selectors/k_curve/runs_ctest/cluster_rep-8", "equal_rank",
     "кластеры 8, equal_rank", "#c1472b", "-"),
    (EXP / "selectors/k_curve/runs_ctest/cluster_rep-8", "ic_blend",
     "кластеры 8, ic_blend", "#c1472b", "--"),
    (EXP / "cutout_wf_ctest", "equal_rank",
     "вся библиотека 131, equal_rank", "#1b5e9c", "-"),
    (EXP / "cutout_wf_ctest", "ic_blend",
     "вся библиотека 131, ic_blend", "#1b5e9c", "--"),
]


def load(d: Path, arm: str) -> pd.Series | None:
    p = d / f"campaign_test_{arm}.csv"
    if not p.is_file():
        return None
    s = pd.read_csv(p, parse_dates=["begin"]).set_index("begin")["net"]
    return s


def metrics(net: pd.Series) -> dict:
    eq = (1.0 + net).cumprod()
    dd = eq / eq.cummax() - 1.0
    ann = 252.0
    sd = float(net.std(ddof=1))
    return {"net_pnl": float(eq.iloc[-1] - 1.0),
            "sharpe": float(net.mean() / sd * np.sqrt(ann)) if sd > 0 else float("nan"),
            "mdd": float(dd.min()), "n_days": int(len(net))}


def main() -> int:
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12.5, 8), sharex=True,
                                   gridspec_kw={"height_ratios": [2, 1]})
    table = []
    for d, arm, label, color, ls in SERIES:
        net = load(d, arm)
        if net is None:
            print(f"  пропуск: нет {d.name}/campaign_test_{arm}.csv")
            continue
        eq = (1.0 + net).cumprod()
        dd = (eq / eq.cummax() - 1.0) * 100
        m = metrics(net)
        table.append({"ряд": label, **m})
        ax1.plot(eq.index, eq.values, color=color, ls=ls, lw=1.8,
                 label=f"{label}: {m['net_pnl']*100:+.1f}%")
        ax2.plot(dd.index, dd.values, color=color, ls=ls, lw=1.4)

    if IMOEX.is_file():
        ix = pd.read_csv(IMOEX, parse_dates=["date"]).set_index("date")["close"]
        ix = ix.loc["2023-01-03":"2024-12-30"]
        if len(ix):
            ixn = ix / ix.iloc[0]
            ax1.plot(ixn.index, ixn.values, color="#777777", ls=":", lw=1.8,
                     label=f"IMOEX: {(ixn.iloc[-1]-1)*100:+.1f}%")

    ax1.axhline(1.0, color="#bbbbbb", lw=0.8)
    ax1.set_ylabel("капитал")
    ax1.set_title("exp_905 на окне 2023–2024: капитал и просадка\n"
                  "книга B2, три имени на ногу, две замены, 3 бп; "
                  "обучение только на барах левее 2023 года", fontsize=11)
    ax1.grid(alpha=0.25)
    ax1.legend(fontsize=8.5, loc="upper left")
    ax2.set_ylabel("просадка, %")
    ax2.grid(alpha=0.25)
    ax2.xaxis.set_major_locator(mdates.MonthLocator(interval=3))
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%m.%Y"))
    plt.setp(ax2.get_xticklabels(), rotation=0, ha="center")
    fig.tight_layout()

    OUT.mkdir(parents=True, exist_ok=True)
    for ext in ("png", "pdf"):
        p = OUT / f"campaign_2023_2024_equity_dd.{ext}"
        fig.savefig(p, dpi=160 if ext == "png" else None, bbox_inches="tight")
        print(f"wrote {p}")
    df = pd.DataFrame(table)
    df.to_csv(OUT / "campaign_2023_2024_metrics.csv", index=False)
    print()
    print(df.assign(net_pnl=lambda x: (x.net_pnl*100).round(1),
                    sharpe=lambda x: x.sharpe.round(2),
                    mdd=lambda x: (x.mdd*100).round(1)).to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
