"""Figures and summary tables for the ts_alpha report (matplotlib, PNG 200dpi).

Figures mirror the paper's presentation: portfolio equity vs benchmarks,
drawdowns, 90-day rolling Sharpe and correlation, per-stock accuracy with
Wald confidence bands (stocks sorted by accuracy), sleeve decomposition.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .config import RunPaths
from .metrics import slice_mask

INK = "#1A1A1A"
ACCENT = "#2E7D5B"
BAD = "#B03A2E"
GREY = "#8A9296"
BLUE = "#2F5D8A"

plt.rcParams.update({
    "figure.dpi": 110, "savefig.dpi": 200, "font.size": 9,
    "axes.edgecolor": GREY, "axes.labelcolor": INK, "text.color": INK,
    "xtick.color": INK, "ytick.color": INK, "axes.grid": True,
    "grid.color": "#E3E7E9", "grid.linewidth": 0.6, "axes.axisbelow": True,
    "legend.frameon": False,
})


def _cum(pnl: pd.Series) -> pd.Series:
    return (1.0 + pnl.fillna(0.0)).cumprod() - 1.0


def _drawdown(pnl: pd.Series) -> pd.Series:
    path = (1.0 + pnl.fillna(0.0)).cumprod()
    return path / path.cummax() - 1.0


def _run_label(paths: RunPaths) -> str:
    """Тип бэктеста и источник признаков в подписи графика (правило проекта).

    Источник берётся из паспорта прогона: у прогонов на признаках эволюции его
    пишет ts_alpha_exp_features.py, у прогонов на сидах пула остаётся пул из
    конфигурации контура.
    """
    src = ""
    meta_f = paths.root / "run_meta.json"
    if meta_f.is_file():
        meta = json.loads(meta_f.read_text())
        src = meta.get("feature_source") or ""
        if not src:
            cfg = meta.get("config") or {}
            src = f"сиды {cfg.get('pool', '?')}, {cfg.get('n_features', '?')} признаков"
    # две строки: одной подпись не влезает в ширину фигуры и обрезается справа
    head = ("Бэктест: per-stock сигнал -1/0/+1, портфель MDDEW (режим B), "
            "3 б.п. за ногу, T+1")
    return f"{head}\nПризнаки: {src}" if src else head


def make_figures(paths: RunPaths, panel: pd.DataFrame) -> None:
    port = pd.read_parquet(paths.portfolio / "mddew_daily.parquet")
    bench = pd.read_parquet(paths.portfolio / "benchmarks.parquet")
    active = port["combined"].ne(0).cummax()
    if not active.any():
        return
    idx = port.index[active]
    combined = port["combined"].loc[idx]
    b = bench.reindex(idx)

    # 1. equity vs benchmarks
    fig, ax = plt.subplots(figsize=(8.2, 3.4))
    ax.plot(idx, 100 * _cum(combined), color=ACCENT, lw=1.6, label="MDDEW")
    ax.plot(idx, 100 * _cum(b["mcftrr"]), color=BLUE, lw=1.1, label="MCFTRR")
    ax.plot(idx, 100 * _cum(b["universe_ew"]), color=GREY, lw=1.1,
            label="Вселенная EW")
    ax.plot(idx, 100 * _cum(b["ruonia"]), color=INK, lw=0.9, ls="--",
            label="RUONIA")
    ax.set_ylabel("Накопленная доходность, %")
    ax.set_title(_run_label(paths), fontsize=8, color=GREY, loc="left")
    ax.legend(ncol=4, loc="upper left")
    fig.tight_layout()
    fig.savefig(paths.figs / "fig_portfolio_equity.png")
    plt.close(fig)

    # 2. drawdowns
    fig, ax = plt.subplots(figsize=(8.2, 2.6))
    ax.fill_between(idx, 100 * _drawdown(combined), 0, color=ACCENT, alpha=0.55,
                    label="MDDEW")
    ax.fill_between(idx, 100 * _drawdown(b["mcftrr"]), 0, color=BLUE, alpha=0.30,
                    label="MCFTRR")
    ax.set_ylabel("Просадка, %")
    ax.legend(loc="lower left", ncol=2)
    fig.tight_layout()
    fig.savefig(paths.figs / "fig_portfolio_drawdown.png")
    plt.close(fig)

    # 3. rolling sharpe + rolling correlation
    fig, axes = plt.subplots(2, 1, figsize=(8.2, 4.6), sharex=True)
    roll = 90
    for series, color, label in ((combined, ACCENT, "MDDEW"),
                                 (b["mcftrr"], BLUE, "MCFTRR")):
        rs = (series.rolling(roll).mean() / series.rolling(roll).std()
              * np.sqrt(252))
        axes[0].plot(idx, rs, color=color, lw=1.1, label=label)
    axes[0].axhline(0, color=GREY, lw=0.7)
    axes[0].set_ylabel(f"Sharpe {roll}д")
    axes[0].legend(ncol=2, loc="upper left")
    corr = combined.rolling(roll).corr(b["mcftrr"])
    axes[1].plot(idx, 100 * corr, color=INK, lw=1.0)
    axes[1].axhline(0, color=GREY, lw=0.7)
    axes[1].set_ylabel("Корреляция, %")
    fig.tight_layout()
    fig.savefig(paths.figs / "fig_rolling.png")
    plt.close(fig)

    # 4. sleeves
    fig, ax = plt.subplots(figsize=(8.2, 3.0))
    ax.plot(idx, 100 * _cum(port["long"].loc[idx]), color=ACCENT, lw=1.2,
            label="Лонг-нога")
    ax.plot(idx, 100 * _cum(port["short"].loc[idx]), color=BAD, lw=1.2,
            label="Шорт-нога")
    ax.plot(idx, 100 * _cum(combined), color=INK, lw=1.4, label="Портфель")
    ax.set_ylabel("Накопленная доходность, %")
    ax.legend(ncol=3, loc="upper left")
    fig.tight_layout()
    fig.savefig(paths.figs / "fig_sleeves.png")
    plt.close(fig)

    # 5. accuracy with Wald CI, stocks sorted (paper Fig. 2 style), full slice
    acc = pd.read_csv(paths.backtest / "accuracy.csv")
    acc = acc[(acc["slice"] == "full") & (acc["variant"] == "per_stock")]
    fig, axes = plt.subplots(1, 2, figsize=(8.6, 3.2), sharey=True)
    for ax, side, title in ((axes[0], "long", "Лонг-сигналы"),
                            (axes[1], "short", "Шорт-сигналы")):
        sub = acc[acc[f"n_{side}"] >= 30].sort_values(f"acc_{side}")
        x = np.arange(len(sub))
        ax.fill_between(x, 100 * sub[f"ci_lo_{side}"], 100 * sub[f"ci_hi_{side}"],
                        color=ACCENT, alpha=0.25, label="95% ДИ (Вальд)")
        ax.plot(x, 100 * sub[f"acc_{side}"], color=ACCENT, lw=1.4,
                label="Точность")
        ax.axhline(50, color=BAD, lw=0.8, ls="--")
        ax.set_title(title, fontsize=9)
        ax.set_xlabel("Акции (по возрастанию точности)")
    axes[0].set_ylabel("Точность, %")
    axes[0].legend(loc="upper left")
    fig.tight_layout()
    fig.savefig(paths.figs / "fig_accuracy_ci.png")
    plt.close(fig)


def make_summary(paths: RunPaths) -> None:
    """Short markdown digest of the run (the PDF is built separately)."""
    cards = json.loads((paths.portfolio / "portfolio_metrics.json").read_text())
    lines = ["# ts_alpha: сводка прогона", ""]
    for variant, per_slice in cards.items():
        lines.append(f"## {variant}")
        for which, legs in per_slice.items():
            for leg, card in legs.items():
                if not isinstance(card, dict):
                    continue
                lines.append(
                    f"- {which}/{leg}: net_pnl {card.get('net_pnl', float('nan')):+.3f}, "
                    f"sharpe {card.get('sharpe', float('nan')):.2f}, "
                    f"mdd {card.get('max_drawdown', float('nan')):.3f}, "
                    f"calmar {card.get('calmar', float('nan')):.2f}")
        lines.append("")
    (paths.root / "report.md").write_text("\n".join(lines))
