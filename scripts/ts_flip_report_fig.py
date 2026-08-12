#!/usr/bin/env python
"""Фигура флип-эксперимента для отчёта docs/ts_method_results_src.

Заменяет сырую 10-панельную фигуру experiments/ts_flip_summary/figs/
portfolio_equity_flip_test.pdf компактной двухпанельной в стиле отчёта:

    слева   эквити портфеля MDDEW на TEST 2025--2026, десять наборов
            исходным знаком и десять перевёрнутым, бенчмарки RUONIA и
            IMOEX (MCFTRR);
    справа  PnL полного периода: исходный знак против перевёрнутого,
            линия y = -x (зеркало без издержек).

Читает experiments/<run>{,_flip}/portfolio/mddew_daily.parquet,
experiments/ts_alpha_v1/portfolio/benchmarks.parquet и
experiments/ts_flip_summary/portfolio_flip.csv. Пишет
docs/ts_method_results_src/figs/fig_flip_test.pdf.

Запуск: .venv/bin/python scripts/ts_flip_report_fig.py
"""
from __future__ import annotations

import warnings
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT / "experiments"
OUT = ROOT / "docs" / "ts_method_results_src" / "figs"
FLIP_CSV = EXP / "ts_flip_summary" / "portfolio_flip.csv"

RUNS = ["ts_alpha_v1", "ts_alpha_v2_all448", "ts_alpha_v3_tsic"] + \
       [f"ts_alpha_exp{e}" for e in range(21, 28)]
TEST_START = "2025-01-01"

INK = "#20242B"
MUT = "#6A7280"
GRID = "#E3E6EA"
C_BLUE = "#2F6DA3"
C_RED = "#7A1F12"

plt.rcParams.update({
    "figure.dpi": 150, "savefig.bbox": "tight", "pdf.fonttype": 42,
    "font.size": 9, "axes.titlesize": 10, "axes.labelsize": 9,
    "axes.edgecolor": MUT, "axes.linewidth": 0.7,
    "axes.spines.top": False, "axes.spines.right": False,
    "xtick.color": MUT, "ytick.color": MUT,
    "text.color": INK, "axes.labelcolor": INK,
    "grid.color": GRID, "grid.linewidth": 0.6,
})

STAMP = ("бэктест: портфель MDDEW (режим B, обе ноги), 3 б.п., T+1; "
         "TEST 2025-01..2026-06")


def _test_equity(run: str) -> pd.Series | None:
    f = EXP / run / "portfolio" / "mddew_daily.parquet"
    if not f.exists():
        warnings.warn(f"нет {f}, прогон пропущен")
        return None
    s = pd.read_parquet(f)["combined"].astype(float)
    s = s[s.ne(0).cummax()].fillna(0.0)
    s = s[s.index >= TEST_START]
    if not len(s):
        return None
    return ((1.0 + s).cumprod() - 1.0) * 100.0


def _panel_equity(ax) -> None:
    span_lo = span_hi = None
    for run in RUNS:
        for suffix, color in (("", C_BLUE), ("_flip", C_RED)):
            eq = _test_equity(run + suffix)
            if eq is None:
                continue
            ax.plot(eq.index, eq.values, color=color, lw=0.8, alpha=0.55,
                    zorder=2)
            span_lo = eq.index[0] if span_lo is None else min(span_lo, eq.index[0])
            span_hi = eq.index[-1] if span_hi is None else max(span_hi, eq.index[-1])

    bench = pd.read_parquet(EXP / "ts_alpha_v1" / "portfolio"
                            / "benchmarks.parquet")
    bench = bench[(bench.index >= span_lo) & (bench.index <= span_hi)].copy()
    bench.iloc[0] = 0.0
    handles = [plt.Line2D([], [], color=C_BLUE, lw=1.4,
                          label="исходный знак (10 наборов)"),
               plt.Line2D([], [], color=C_RED, lw=1.4,
                          label="перевёрнутый знак (10 наборов)")]
    for col, name, ls in (("ruonia", "RUONIA", (0, (4, 2))),
                          ("mcftrr", "IMOEX (MCFTRR)", (0, (5, 2, 1, 2)))):
        eq = ((1.0 + bench[col].fillna(0.0)).cumprod() - 1.0) * 100.0
        (h,) = ax.plot(eq.index, eq.values, color=MUT, ls=ls, lw=1.3,
                       zorder=3, label=f"{name}: {eq.iloc[-1]:+.1f}%")
        handles.append(h)

    ax.axhline(0, color=MUT, lw=0.6)
    ax.set_ylabel("накопленная доходность, %")
    ax.grid(axis="y", alpha=0.7)
    ax.set_axisbelow(True)
    ax.xaxis.set_major_locator(mdates.AutoDateLocator(minticks=4, maxticks=7))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%m.%y"))
    ax.legend(handles=handles, frameon=False, fontsize=7.3, loc="upper left")
    ax.set_title(STAMP, loc="left", fontsize=7.5, color=MUT, pad=8)


def _panel_scatter(ax) -> None:
    df = pd.read_csv(FLIP_CSV)
    full = df[df["срез"] == "full"].pivot(index="run", columns="вариант",
                                          values="net_pnl") * 100.0
    x = full["исходный знак"]
    y = full["перевёрнутый знак"]
    ax.scatter(x, y, s=26, color=C_BLUE, zorder=3)

    lo = min(x.min(), y.min()) - 6
    hi = max(x.max(), y.max()) + 6
    ax.plot([lo, hi], [-lo, -hi], color=C_RED, ls="--", lw=1.0, zorder=2)
    ax.annotate("зеркало без издержек:\ny = −x", xy=(lo + 4, -(lo + 4) - 4),
                fontsize=7.5, color=C_RED, ha="left", va="top")

    v1x, v1y = x["ts_alpha_v1"], y["ts_alpha_v1"]
    ax.annotate("v1: единственный набор, где флип\n"
                f"мягче исходного (−25% → −15%)",
                xy=(v1x, v1y), xytext=(lo + 2, -4), fontsize=7.5,
                ha="left", va="top", color=INK,
                arrowprops=dict(arrowstyle="-", color=MUT, lw=0.7, shrinkB=4))

    ax.axhline(0, color=MUT, lw=0.6)
    ax.axvline(0, color=MUT, lw=0.6)
    ax.set_xlabel("PnL исходного знака, %")
    ax.set_ylabel("PnL перевёрнутого знака, %")
    ax.grid(alpha=0.7)
    ax.set_axisbelow(True)
    ax.set_title("полный период 2015--2026: все точки ниже зеркала",
                 loc="left", fontsize=7.5, color=MUT, pad=8)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.4, 3.5),
                                   gridspec_kw={"width_ratios": [1.35, 1.0]})
    _panel_equity(ax1)
    _panel_scatter(ax2)
    fig.tight_layout()
    fig.savefig(OUT / "fig_flip_test.pdf")
    plt.close(fig)
    print("wrote fig_flip_test.pdf")


if __name__ == "__main__":
    main()
