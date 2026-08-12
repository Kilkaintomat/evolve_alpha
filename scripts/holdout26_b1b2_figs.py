#!/usr/bin/env python
"""Фигуры отчёта «B1 против B2 по пяти окнам» (docs/holdout26_b1b2_src).

Данные: fit-свипы experiments/holdout26_b{1,2}/sweep_fit (знаки FIT
2014-2022), пара k=10/drop-1 у обеих книг. Скрипт идемпотентный: при
отсутствии входа фигура пропускается с warnings.warn.
"""
from __future__ import annotations

import json
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
FIGS = ROOT / "docs" / "holdout26_b1b2_src" / "figs"

INK = "#20242B"
MUT = "#6A7280"
GRID = "#E3E6EA"
C_BLUE = "#2F6DA3"   # книга B1
C_RED = "#7A1F12"
C_GREEN = "#1E5631"  # книга B2
C_NAVY = "#1F3A6E"

plt.rcParams.update({
    "figure.dpi": 150, "savefig.bbox": "tight", "pdf.fonttype": 42,
    "font.size": 9, "axes.titlesize": 10, "axes.labelsize": 9,
    "axes.edgecolor": MUT, "axes.linewidth": 0.7,
    "axes.spines.top": False, "axes.spines.right": False,
    "xtick.color": MUT, "ytick.color": MUT,
    "text.color": INK, "axes.labelcolor": INK,
    "grid.color": GRID, "grid.linewidth": 0.6,
})

SETS = ["exp_22", "exp_23", "exp_24", "pool_a158", "pool_a448"]
SET_RU = {"exp_22": "exp_22", "exp_23": "exp_23", "exp_24": "exp_24",
          "pool_a158": "alpha158", "pool_a448": "alpha_448"}
WINS = ["full", "val", "w202501", "w202601", "w202603"]
WIN_RU = {"full": "full 2014--07.2026", "val": "VAL 2023--2024",
          "w202501": "TEST 01.25--07.26", "w202601": "01--07.2026",
          "w202603": "03--07.2026"}
TAG = "k10n1"
BOOK_LABEL = {"b1": "B1 long-only", "b2": "B2 бета-нейтр."}
BT_NOTE = ("бэктест: пара top-10/drop-1, комиссия 3 бп, исполнение close t+1;\n"
           "B1 long-only, B2 бета-нейтральная (10 имён на ногу), знаки FIT")


def _save(fig, name: str) -> None:
    FIGS.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGS / name)
    plt.close(fig)
    print("wrote", name)


def _metrics(book: str, s: str) -> dict:
    p = ROOT / "experiments" / f"holdout26_{book}" / "sweep_fit" / s / "metrics.json"
    return json.loads(p.read_text())["windows"]


def _equity(book: str, s: str, win: str) -> pd.Series | None:
    p = (ROOT / "experiments" / f"holdout26_{book}" / "sweep_fit" / s
         / f"equity_{win}.csv")
    if not p.is_file():
        return None
    df = pd.read_csv(p, parse_dates=["begin"], index_col="begin")
    return df[TAG] if TAG in df.columns else None


def _bench_paths(win: str) -> pd.DataFrame | None:
    p = ROOT / "experiments" / "holdout26_b1" / "sweep_fit" / f"benchmarks_{win}.csv"
    if not p.is_file():
        return None
    df = pd.read_csv(p, parse_dates=["begin"], index_col="begin")
    return (1.0 + df).cumprod()


def _bench_json(win: str) -> dict:
    p = ROOT / "experiments" / "holdout26_b1" / "sweep_fit" / f"benchmarks_{win}.json"
    return json.loads(p.read_text())


def fig_equity_windows() -> None:
    """Кривые капитала exp_22: B1 против B2 на каждом из пяти окон."""
    fig, axes = plt.subplots(2, 3, figsize=(8.8, 5.6))
    axes = axes.ravel()
    for i, win in enumerate(WINS):
        ax = axes[i]
        b1 = _equity("b1", "exp_22", win)
        b2 = _equity("b2", "exp_22", win)
        bench = _bench_paths(win)
        if b1 is None or b2 is None or bench is None:
            warnings.warn(f"нет данных окна {win}, панель пропущена")
            ax.set_axis_off()
            continue
        ax.plot(b1.index, b1.values, color=C_BLUE, lw=1.4, label="B1 long-only")
        ax.plot(b2.index, b2.values, color=C_GREEN, lw=1.4, label="B2 бета-нейтр.")
        ax.plot(bench.index, bench["mcftrr_ret"], color="#444444", ls="--",
                lw=1.1, label="MCFTRR")
        ax.plot(bench.index, bench["ruonia_ret"], color="#444444", ls=":",
                lw=1.1, label="RUONIA")
        if win == "full":
            ax.set_yscale("log")
            ax.set_yticks([1, 2, 5, 10, 20])
            ax.set_yticklabels(["1", "2", "5", "10", "20"])
            for s_, c in ((b1, C_BLUE), (b2, C_GREEN)):
                ax.annotate(f"×{s_.iloc[-1]:.1f}", (s_.index[-1], s_.iloc[-1]),
                            xytext=(3, 0), textcoords="offset points",
                            color=c, fontsize=8, va="center")
        else:
            for s_, c in ((b1, C_BLUE), (b2, C_GREEN)):
                ax.annotate(f"{(s_.iloc[-1] - 1) * 100:+.0f}%",
                            (s_.index[-1], s_.iloc[-1]),
                            xytext=(3, 0), textcoords="offset points",
                            color=c, fontsize=8, va="center")
        ax.set_title(WIN_RU[win].replace("--", "–"), fontsize=9)
        ax.grid(axis="y", alpha=0.7)
        ax.set_axisbelow(True)
        loc = mdates.AutoDateLocator(minticks=3, maxticks=5)
        ax.xaxis.set_major_locator(loc)
        ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(loc))
        ax.tick_params(axis="x", labelsize=7)
        ax.tick_params(axis="y", labelsize=7)
        if i % 3 == 0:
            ax.set_ylabel("капитал, старт = 1", fontsize=8)
    ax = axes[5]
    ax.set_axis_off()
    handles, labels = axes[0].get_legend_handles_labels()
    ax.legend(handles, labels, frameon=False, fontsize=9, loc="upper left")
    ax.text(0.0, 0.28, BT_NOTE, fontsize=8, color=INK, va="top",
            transform=ax.transAxes)
    fig.tight_layout()
    _save(fig, "fig_equity_windows.pdf")


def fig_pnl_bars() -> None:
    """Net PnL обеих книг по сетам, панель на окно, бенчмарки линиями."""
    fig, axes = plt.subplots(1, 5, figsize=(9.2, 3.0), sharey=True)
    y = np.arange(len(SETS))
    h = 0.36
    for j, win in enumerate(WINS):
        ax = axes[j]
        v1 = [_metrics("b1", s)[win]["combos"][TAG]["net_pnl"] * 100 for s in SETS]
        v2 = [_metrics("b2", s)[win]["combos"][TAG]["net_pnl"] * 100 for s in SETS]
        ax.barh(y + h / 2, v1, height=h, color=C_BLUE, label="B1")
        ax.barh(y - h / 2, v2, height=h, color=C_GREEN, label="B2")
        bj = _bench_json(win)
        ax.axvline(bj["mcftrr"]["net_pnl"] * 100, color=MUT, ls="--", lw=1.0)
        ax.axvline(bj["ruonia"]["net_pnl"] * 100, color=MUT, ls=":", lw=1.0)
        ax.axvline(0, color=MUT, lw=0.7)
        lo = min(v1 + v2 + [0])
        hi = max(v1 + v2 + [bj["ruonia"]["net_pnl"] * 100])
        pad = 0.34 * (hi - lo)
        ax.set_xlim(lo - pad, hi + pad)
        for yy, vv, cc in [(y + h / 2, v1, C_BLUE), (y - h / 2, v2, C_GREEN)]:
            for yi, vi in zip(yy, vv):
                ax.annotate(f"{vi:+.0f}", (vi, yi), xytext=(2, 0),
                            textcoords="offset points", fontsize=6,
                            color=cc, va="center",
                            ha="left" if vi >= 0 else "right")
        ax.set_title(WIN_RU[win].replace("--", "–"), fontsize=8)
        ax.grid(axis="x", alpha=0.7)
        ax.set_axisbelow(True)
        ax.tick_params(axis="x", labelsize=7)
        if j == 0:
            ax.set_yticks(y)
            ax.set_yticklabels([SET_RU[s] for s in SETS], fontsize=8)
            ax.invert_yaxis()
        ax.set_xlabel("net PnL, %", fontsize=8)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, frameon=False, fontsize=8, ncol=2,
               loc="lower center", bbox_to_anchor=(0.5, -0.08))
    fig.suptitle("пунктир MCFTRR, точки RUONIA; пара top-10/drop-1, "
                 "комиссия 3 бп, знаки FIT", fontsize=8, y=1.0, color=INK)
    fig.tight_layout()
    _save(fig, "fig_pnl_bars.pdf")


def fig_dd() -> None:
    """Просадка exp_22 от максимума капитала: VAL и TEST, обе книги."""
    fig, axes = plt.subplots(1, 2, figsize=(8.2, 2.9), sharey=True)
    for ax, win in zip(axes, ["val", "w202501"]):
        for book, c, lbl in (("b1", C_BLUE, "B1 long-only"),
                             ("b2", C_GREEN, "B2 бета-нейтр.")):
            eq = _equity(book, "exp_22", win)
            if eq is None:
                warnings.warn(f"нет equity {book}/{win}")
                continue
            dd = (eq / eq.cummax() - 1.0) * 100
            ax.plot(dd.index, dd.values, color=c, lw=1.3, label=lbl)
            ax.annotate(f"{dd.min():.0f}%", (dd.idxmin(), dd.min()),
                        xytext=(4, -2), textcoords="offset points",
                        color=c, fontsize=8)
        bench = _bench_paths(win)
        if bench is not None:
            m = bench["mcftrr_ret"]
            dd = (m / m.cummax() - 1.0) * 100
            ax.plot(dd.index, dd.values, color="#444444", ls="--", lw=1.0,
                    label="MCFTRR")
        ax.set_title(WIN_RU[win].replace("--", "–"), fontsize=9)
        ax.grid(axis="y", alpha=0.7)
        ax.set_axisbelow(True)
        ax.tick_params(axis="x", labelsize=7, labelrotation=25)
    axes[0].set_ylabel("просадка от максимума, %")
    axes[0].legend(frameon=False, fontsize=8, loc="lower left")
    fig.tight_layout()
    _save(fig, "fig_dd.pdf")


def fig_beta_b2() -> None:
    """Реализованная бета книги B2 по окнам, точка на сет."""
    fig, ax = plt.subplots(figsize=(7.2, 2.5))
    y = np.arange(len(WINS))
    for i, win in enumerate(WINS):
        vals = [_metrics("b2", s)[win]["combos"][TAG]["b2_realized_beta"]
                for s in SETS]
        ax.scatter(vals, [i] * len(vals), s=26, color=C_GREEN, zorder=3)
        ax.annotate(f"{min(vals):+.2f}..{max(vals):+.2f}",
                    (min(vals), i), xytext=(-6, 0), textcoords="offset points",
                    ha="right", va="center", fontsize=8, color=INK)
    ax.axvline(0, color=MUT, lw=0.8)
    ax.set_yticks(y)
    ax.set_yticklabels([WIN_RU[w].replace("--", "–") for w in WINS],
                       fontsize=8)
    ax.invert_yaxis()
    ax.set_xlim(-0.55, 0.12)
    ax.set_xlabel("реализованная бета к MCFTRR (ex-post)")
    ax.grid(axis="x", alpha=0.7)
    ax.set_axisbelow(True)
    ax.set_title("бэктест: книга B2 бета-нейтральная, top-10/drop-1, 3 бп; "
                 "точки: 5 сетов", fontsize=8)
    fig.tight_layout()
    _save(fig, "fig_beta_b2.pdf")


def fig_risk_scatter() -> None:
    """Риск-доходность на TEST: MDD против net PnL, обе книги, 5 сетов."""
    fig, ax = plt.subplots(figsize=(7.2, 3.2))
    for book, c, mk, lbl in (("b1", C_BLUE, "o", "B1 long-only"),
                             ("b2", C_GREEN, "s", "B2 бета-нейтр.")):
        xs, ys = [], []
        for s in SETS:
            m = _metrics(book, s)["w202501"]["combos"][TAG]
            xs.append(m["max_drawdown"] * 100)
            ys.append(m["net_pnl"] * 100)
            ax.annotate(SET_RU[s], (xs[-1], ys[-1]), xytext=(4, 3),
                        textcoords="offset points", fontsize=7, color=c)
        ax.scatter(xs, ys, s=34, color=c, marker=mk, label=lbl, zorder=3)
    bj = _bench_json("w202501")
    ax.scatter([bj["mcftrr"]["max_drawdown"] * 100],
               [bj["mcftrr"]["net_pnl"] * 100], s=34, color="#444444",
               marker="D", zorder=3)
    ax.annotate("MCFTRR", (bj["mcftrr"]["max_drawdown"] * 100,
                           bj["mcftrr"]["net_pnl"] * 100),
                xytext=(4, 3), textcoords="offset points", fontsize=7,
                color="#444444")
    ru = bj["ruonia"]["net_pnl"] * 100
    ax.axhline(ru, color=MUT, ls=":", lw=1.0)
    ax.set_ylim(top=ru + 8)
    ax.annotate(f"RUONIA {ru:+.1f}%",
                (ax.get_xlim()[0] + 1, ru + 1.5), fontsize=8, color=INK)
    ax.axhline(0, color=MUT, lw=0.7)
    ax.set_xlabel("максимальная просадка, %")
    ax.set_ylabel("net PnL, %")
    ax.grid(axis="both", alpha=0.5)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=8, loc="center right")
    ax.set_title("TEST 01.25–07.26: пара top-10/drop-1, комиссия 3 бп, "
                 "знаки FIT", fontsize=8)
    fig.tight_layout()
    _save(fig, "fig_risk_scatter.pdf")


def main() -> None:
    fig_equity_windows()
    fig_pnl_bars()
    fig_dd()
    fig_beta_b2()
    fig_risk_scatter()


if __name__ == "__main__":
    main()
