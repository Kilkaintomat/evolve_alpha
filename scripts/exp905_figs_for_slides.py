#!/usr/bin/env python
"""Широкие варианты графиков exp_905 под зону слайда 1700 на 384 пикселя.

Те же данные, что в основных графиках, но раскладка вытянута по горизонтали:
в презентации единственная картинка обязана занимать зону целиком (COMP-38).
Ничего не считает, только рисует.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT / "experiments" / "exp_905"
SEL = EXP / "selectors"
OUT = SEL / "slides"
RATIO = 1700 / 654          # свободная зона под заголовком до подвала

STYLE = {
    "cluster_rep": ("#c1472b", "s", "кластеры"),
    "forward_ic": ("#1b5e9c", "o", "жадный по IC"),
    "greedy_decorr": ("#3f7d3a", "^", "жадный с порогом"),
    "greedy_concentrate": ("#8a6d3b", "v", "на концентрацию"),
}


def selectors() -> None:
    """Качество и разнообразие селекторов, раскладка под зону слайда."""
    d = pd.read_csv(SEL / "set_structure_holes.csv")
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(17, 17 / RATIO))
    for ax, col, p95, ylab, title in (
            (a1, "rankic_hole", "rankic_hole_p95", "RankIC на девяти окнах",
             "качество"),
            (a2, "effective_rank", "effective_rank_p95", "effective rank",
             "разнообразие")):
        r = d[d["rule"] == "random"].sort_values("K")
        ax.fill_between(r["K"], r[col], r[p95], color="#999999", alpha=0.18,
                        label="случайный набор до 95-го процентиля")
        ax.plot(r["K"], r[col], ls="--", color="#666666", lw=1.5, marker="x", ms=4)
        for rule, (c, m, lab) in STYLE.items():
            x = d[d["rule"] == rule].sort_values("K")
            ax.plot(x["K"], x[col], marker=m, color=c, label=lab, lw=1.7, ms=4)
        ax.set_xscale("log")
        ax.set_xticks(sorted(d["K"].unique()))
        ax.get_xaxis().set_major_formatter(mticker.ScalarFormatter())
        ax.set_xlabel("размер набора K")
        ax.set_ylabel(ylab)
        ax.set_title(title, fontsize=13)
        ax.grid(alpha=0.25)
    a2.legend(fontsize=10, loc="upper left", ncol=2)
    fig.tight_layout()
    save(fig, "fig_selectors_wide")


def k_curve() -> None:
    d = pd.read_csv(SEL / "k_curve" / "k_curve.csv")
    fig, axes = plt.subplots(1, 2, figsize=(17, 17 / RATIO), sharey=True)
    for ax, arm in zip(axes, ("equal_rank", "ic_blend")):
        a = d[d["arm"] == arm]
        full = a[a["K"] == a["K"].max()]["sharpe"].iloc[0]
        ax.axhline(full, color="#444444", ls=":", lw=1.6,
                   label=f"вся библиотека ({full:.2f})")
        ax.axhline(0, color="#bbbbbb", lw=0.8, zorder=0)
        for rule, (c, m, lab) in STYLE.items():
            s = a[a["rule"] == rule].sort_values("K")
            ax.plot(s["K"], s["sharpe"], marker=m, color=c, label=lab, lw=1.8, ms=5)
        ax.set_xscale("log")
        ax.set_xticks(sorted(d["K"].unique()))
        ax.get_xaxis().set_major_formatter(mticker.ScalarFormatter())
        ax.set_xlabel("размер набора K")
        ax.set_title(f"метод {arm}", fontsize=10)
        ax.grid(alpha=0.25)
    axes[0].set_ylabel("Sharpe на девяти окнах")
    axes[1].legend(fontsize=8, loc="lower right", ncol=2)
    fig.tight_layout()
    save(fig, "fig_k_curve_wide")


def equity_dd(run_dirs, arm: str, name: str, title: str) -> None:
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(17, 17 / RATIO))
    for d, label, color in run_dirs:
        p = d / f"glued_{arm}.csv"
        if not p.is_file():
            continue
        s = pd.read_csv(p, parse_dates=["begin"])
        eq = s["equity"].to_numpy()
        dd = (eq / np.maximum.accumulate(eq) - 1.0) * 100
        x = np.arange(len(eq))
        a1.plot(x, eq, color=color, lw=1.7,
                label=f"{label}: {(eq[-1]-1)*100:+.1f}%")
        a2.plot(x, dd, color=color, lw=1.4, label=label)
    a1.axhline(1.0, color="#bbbbbb", lw=0.8)
    a1.set_ylabel("капитал"); a1.set_xlabel("бар внутри склейки девяти окон")
    a1.grid(alpha=0.25); a1.legend(fontsize=8, loc="upper left")
    a2.set_ylabel("просадка, %"); a2.set_xlabel("бар внутри склейки девяти окон")
    a2.grid(alpha=0.25)
    fig.suptitle(title, fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    save(fig, name)


def campaign() -> None:
    src = [
        (EXP / "selectors/k_curve/runs_ctest/cluster_rep-8", "equal_rank",
         "кластеры 8, equal_rank", "#c1472b", "-"),
        (EXP / "selectors/k_curve/runs_ctest/cluster_rep-8", "ic_blend",
         "кластеры 8, ic_blend", "#c1472b", "--"),
        (EXP / "cutout_wf_ctest", "equal_rank",
         "библиотека 131, equal_rank", "#1b5e9c", "-"),
        (EXP / "cutout_wf_ctest", "ic_blend",
         "библиотека 131, ic_blend", "#1b5e9c", "--"),
    ]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(17, 17 / RATIO))
    for d, arm, label, color, ls in src:
        p = d / f"campaign_test_{arm}.csv"
        if not p.is_file():
            continue
        s = pd.read_csv(p, parse_dates=["begin"]).set_index("begin")
        eq = (1.0 + s["net"]).cumprod()
        dd = (eq / eq.cummax() - 1.0) * 100
        a1.plot(eq.index, eq.values, color=color, ls=ls, lw=1.7,
                label=f"{label}: {(eq.iloc[-1]-1)*100:+.1f}%")
        a2.plot(dd.index, dd.values, color=color, ls=ls, lw=1.3)
    ix_path = ROOT / "data" / "raw" / "imoex.csv"
    if ix_path.is_file():
        ix = pd.read_csv(ix_path, parse_dates=["date"]).set_index("date")["close"]
        ix = ix.loc["2023-01-03":"2024-12-30"]
        if len(ix):
            n = ix / ix.iloc[0]
            a1.plot(n.index, n.values, color="#777777", ls=":", lw=1.7,
                    label=f"IMOEX: {(n.iloc[-1]-1)*100:+.1f}%")
    for ax in (a1, a2):
        ax.grid(alpha=0.25)
        ax.xaxis.set_major_locator(mdates.MonthLocator(interval=4))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%m.%Y"))
    a1.axhline(1.0, color="#bbbbbb", lw=0.8)
    a1.set_ylabel("капитал"); a1.legend(fontsize=8, loc="upper left")
    a2.set_ylabel("просадка, %")
    fig.tight_layout()
    save(fig, "fig_campaign_wide")


def save(fig, name: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for ext in ("png", "pdf"):
        p = OUT / f"{name}.{ext}"
        fig.savefig(p, dpi=170 if ext == "png" else None)
        print(f"wrote {p.relative_to(ROOT)}")
    plt.close(fig)


def main() -> int:
    selectors()
    k_curve()
    runs = EXP / "selectors" / "k_curve" / "runs"
    equity_dd([(runs / "cluster_rep-8", "кластеры, 8 факторов", "#c1472b"),
               (runs / "cluster_rep-131", "вся библиотека, 131", "#1b5e9c"),
               (runs / "forward_ic-8", "жадный по IC, 8", "#3f7d3a")],
              "equal_rank", "fig_holes_equal_rank_wide",
              "equal_rank на девяти вырезанных окнах")
    campaign()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
