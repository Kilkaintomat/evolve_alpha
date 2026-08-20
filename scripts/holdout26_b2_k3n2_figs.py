#!/usr/bin/env python
"""Фигуры отчёта «Книга B2 exp_22 k3/drop2 за 2026 год» (docs/holdout26_b2_k3n2_src).

Данные: experiments/holdout26_b2/trades_2026/ (equity_daily, legs_daily,
positions_daily, trades, prices_2026) и experiments/holdout26_b2/sweep_fit/
(benchmarks_w202601). Скрипт идемпотентный: при отсутствии входа фигура
пропускается с warnings.warn.
"""
from __future__ import annotations

import math
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "experiments" / "holdout26_b2" / "trades_2026"
BENCH = ROOT / "experiments" / "holdout26_b2" / "sweep_fit" / "benchmarks_w202601.csv"
SRC = ROOT / "docs" / "holdout26_b2_k3n2_src"
FIGS = SRC / "figs"

INK = "#20242B"
MUT = "#6A7280"
GRID = "#E3E6EA"
C_BLUE = "#2F6DA3"
C_RED = "#7A1F12"
C_GREEN = "#1E5631"
C_NAVY = "#1F3A6E"

# шрифт документа: PT Serif из fonts/ каталога отчёта, единый со схемами
_FAMILY = "DejaVu Sans"
for _ttf in sorted((SRC / "fonts").glob("PTSerif-*.ttf")):
    font_manager.fontManager.addfont(str(_ttf))
    _FAMILY = "PT Serif"

plt.rcParams.update({
    "figure.dpi": 150, "savefig.bbox": "tight", "pdf.fonttype": 42,
    "font.family": _FAMILY, "font.size": 9,
    "mathtext.fontset": "custom", "mathtext.rm": _FAMILY,
    "mathtext.it": f"{_FAMILY}:italic", "mathtext.bf": f"{_FAMILY}:bold",
    "mathtext.cal": f"{_FAMILY}:italic", "mathtext.sf": _FAMILY,
    "mathtext.tt": "Ubuntu Mono", "mathtext.default": "it",
    "axes.titlesize": 9.5, "axes.labelsize": 8.8,
    "axes.edgecolor": MUT, "axes.linewidth": 0.7,
    "axes.spines.top": False, "axes.spines.right": False,
    "xtick.color": MUT, "ytick.color": MUT, "xtick.labelsize": 8,
    "ytick.labelsize": 8, "text.color": INK, "axes.labelcolor": INK,
    "grid.color": GRID, "grid.linewidth": 0.6,
})

PERIOD = "январь–июль 2026"


def _save(fig, name: str) -> None:
    FIGS.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGS / name)
    plt.close(fig)
    print("wrote", name)


def _load(name: str, **kw) -> pd.DataFrame | None:
    p = DATA / name
    if not p.is_file():
        warnings.warn(f"нет {p}")
        return None
    return pd.read_csv(p, **kw)


def _month_axis(ax) -> None:
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%m"))


def fig_equity() -> None:
    eq = _load("equity_daily.csv", index_col=0, parse_dates=True)
    if eq is None or not BENCH.is_file():
        return
    bench = pd.read_csv(BENCH, parse_dates=["begin"], index_col="begin")
    bp = (1.0 + bench).cumprod()
    fig, ax = plt.subplots(figsize=(8.4, 3.4))
    ax.plot(eq.index, eq["equity"], color=C_GREEN, lw=1.6,
            label="B2 exp_22 k3/drop2")
    ax.plot(bp.index, bp["mcftrr_ret"], color="#444444", ls="--", lw=1.2,
            label="MCFTRR (полная доходность)")
    ax.plot(bp.index, bp["ruonia_ret"], color="#444444", ls=":", lw=1.2,
            label="RUONIA")
    for s, c in ((eq["equity"], C_GREEN), (bp["mcftrr_ret"], "#444444"),
                 (bp["ruonia_ret"], "#444444")):
        ax.annotate(f"{(s.iloc[-1] - 1) * 100:+.1f}%", (s.index[-1], s.iloc[-1]),
                    xytext=(4, 0), textcoords="offset points", color=c,
                    fontsize=8, va="center")
    ax.set_ylabel("капитал, старт = 1")
    ax.set_xlabel("2026 год, месяц")
    _month_axis(ax)
    ax.grid(axis="y", alpha=0.7)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    ax.set_title(f"Портфель top k=3 drop n=2 и бенчмарки, {PERIOD}", fontsize=9)
    _save(fig, "fig_equity_2026.pdf")


def fig_dd() -> None:
    eq = _load("equity_daily.csv", index_col=0, parse_dates=True)
    if eq is None or not BENCH.is_file():
        return
    bench = pd.read_csv(BENCH, parse_dates=["begin"], index_col="begin")
    mc = (1.0 + bench["mcftrr_ret"]).cumprod()
    dd_b = eq["equity"] / eq["equity"].cummax() - 1.0
    dd_m = mc / mc.cummax() - 1.0
    fig, ax = plt.subplots(figsize=(8.4, 2.6))
    ax.fill_between(dd_b.index, dd_b * 100, 0, color=C_GREEN, alpha=0.35, lw=0)
    ax.plot(dd_b.index, dd_b * 100, color=C_GREEN, lw=1.2,
            label="B2 exp_22 k3/drop2")
    ax.plot(dd_m.index, dd_m * 100, color="#444444", ls="--", lw=1.1,
            label="MCFTRR")
    ax.annotate(f"минимум {dd_b.min() * 100:.1f}%",
                (dd_b.idxmin(), dd_b.min() * 100), xytext=(6, -2),
                textcoords="offset points", color=C_GREEN, fontsize=8)
    ax.set_ylabel("просадка, %")
    ax.set_xlabel("2026 год, месяц")
    _month_axis(ax)
    ax.grid(axis="y", alpha=0.7)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=8, loc="lower left")
    ax.set_title(f"Просадка от максимума, top k=3 drop n=2, {PERIOD}", fontsize=9)
    _save(fig, "fig_dd_2026.pdf")


def fig_legs() -> None:
    legs = _load("legs_daily.csv", parse_dates=["date"], index_col="date")
    if legs is None:
        return
    fig, ax = plt.subplots(figsize=(8.4, 3.0))
    cum_l = legs["long_pnl"].cumsum() * 100
    cum_s = legs["short_pnl"].cumsum() * 100
    cum_f = -legs["fee"].cumsum() * 100
    cum_net = cum_l + cum_s + cum_f
    ax.plot(cum_l.index, cum_l, color=C_BLUE, lw=1.4, label="длинные позиции")
    ax.plot(cum_s.index, cum_s, color=C_RED, lw=1.4, label="короткие позиции")
    ax.plot(cum_f.index, cum_f, color=MUT, lw=1.1, ls=":", label="комиссия")
    ax.plot(cum_net.index, cum_net, color=C_GREEN, lw=1.8, label="итог net")
    for s, c, dy in ((cum_l, C_BLUE, 0), (cum_s, C_RED, 7), (cum_f, MUT, 0),
                     (cum_net, C_GREEN, -7)):
        ax.annotate(f"{s.iloc[-1]:+.1f}", (s.index[-1], s.iloc[-1]),
                    xytext=(4, dy), textcoords="offset points", color=c,
                    fontsize=8, va="center")
    ax.axhline(0, color=MUT, lw=0.7)
    ax.set_ylabel("накопленный вклад, п.п.")
    ax.set_xlabel("2026 год, месяц")
    _month_axis(ax)
    ax.grid(axis="y", alpha=0.7)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    ax.set_title(f"Вклад длинных и коротких позиций, top k=3 drop n=2, {PERIOD}", fontsize=9)
    _save(fig, "fig_legs_2026.pdf")


def fig_beta() -> None:
    eq = _load("equity_daily.csv", index_col=0, parse_dates=True)
    if eq is None or not BENCH.is_file():
        return
    bench = pd.read_csv(BENCH, parse_dates=["begin"], index_col="begin")
    net = eq["net"]
    mkt = bench["imoex_ret"].reindex(net.index).fillna(0.0)
    win = 60
    betas = []
    for i in range(len(net)):
        lo = max(0, i - win + 1)
        x = mkt.iloc[lo:i + 1].to_numpy()
        y = net.iloc[lo:i + 1].to_numpy()
        if len(x) < 30 or np.var(x) <= 0:
            betas.append(np.nan)
            continue
        xc = x - x.mean()
        betas.append(float(xc @ (y - y.mean()) / (xc @ xc)))
    beta_roll = pd.Series(betas, index=net.index)
    t0, t1 = net.index[0], net.index[-1]
    import json
    beta_full = json.loads((DATA / "summary.json").read_text())[
        "metrics"]["realized_beta"]
    fig, ax = plt.subplots(figsize=(8.4, 2.6))
    ax.plot(beta_roll.index, beta_roll, color=C_NAVY, lw=1.4,
            label="бета, окно 60 торговых дней")
    ax.axhline(0, color=MUT, lw=0.7)
    ax.axhline(beta_full, color=C_RED, ls="--", lw=1.0)
    ax.annotate(f"бета за окно целиком {beta_full:+.2f}",
                (beta_roll.index[10], beta_full), xytext=(0, 5),
                textcoords="offset points", color=C_RED, fontsize=8)
    ax.set_ylabel("реализованная бета к IMOEX")
    ax.set_xlabel("2026 год, месяц")
    ax.set_xlim(t0, t1)
    _month_axis(ax)
    ax.grid(axis="y", alpha=0.7)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    ax.set_title(f"Реализованная бета портфеля, top k=3 drop n=2, {PERIOD}", fontsize=9)
    _save(fig, "fig_beta_2026.pdf")




def fig_positions() -> None:
    trades = _load("trades.csv", parse_dates=["entry_date", "exit_date"])
    eq = _load("equity_daily.csv", index_col=0, parse_dates=True)
    if trades is None or eq is None:
        return
    t0, t1 = eq.index[0], eq.index[-1]
    # порядок: от самой прибыльной бумаги к самой убыточной
    contrib = trades.groupby("ticker")["net_pnl_pct"].sum().sort_values(
        ascending=False)
    order = contrib.index.tolist()
    ypos = {t: i for i, t in enumerate(order)}
    n_ep = trades.groupby("ticker").size()

    fig, (ax, axc) = plt.subplots(
        1, 2, figsize=(8.6, 0.235 * len(order) + 1.6), sharey=True,
        gridspec_kw={"width_ratios": [1, 0.42], "wspace": 0.03})

    for tr in trades.itertuples():
        y = ypos[tr.ticker]
        a = max(tr.entry_date, t0)
        b = tr.exit_date if pd.notna(tr.exit_date) else t1
        c = C_BLUE if tr.side == "long" else C_RED
        ax.plot([a, b], [y, y], color=c, lw=3.4, solid_capstyle="butt")
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels(order, fontsize=7.2)
    ax.set_ylim(-0.9, len(order) - 0.1)
    ax.invert_yaxis()
    ax.set_xlim(t0, t1)
    _month_axis(ax)
    ax.set_xlabel("2026 год, месяц")
    ax.grid(axis="x", alpha=0.6)
    ax.set_axisbelow(True)
    from matplotlib.lines import Line2D
    ax.legend(handles=[Line2D([], [], color=C_BLUE, lw=3, label="длинная позиция"),
                       Line2D([], [], color=C_RED, lw=3, label="короткая позиция")],
              frameon=False, fontsize=8, ncol=2, loc="lower left",
              bbox_to_anchor=(0.0, 1.002))
    ax.set_title("когда бумага была в портфеле", fontsize=9, pad=20, loc="left")

    # правая панель: сколько бумага принесла за период
    vals = contrib.to_numpy()
    yy = np.arange(len(order))
    axc.barh(yy, vals, height=0.58, color=C_NAVY, zorder=3)
    lim = float(np.abs(vals).max()) * 1.9
    for y, v, tk in zip(yy, vals, order):
        axc.annotate(f"{v:+.1f}", (v, y), xytext=(4 if v >= 0 else -4, 0),
                     textcoords="offset points", fontsize=6.8, color=INK,
                     va="center", ha="left" if v >= 0 else "right")
        axc.annotate(f"{n_ep[tk]}", (lim * 0.98, y), fontsize=6.6, color=MUT,
                     va="center", ha="right")
    axc.axvline(0, color=MUT, lw=0.8, zorder=2)
    axc.set_xlim(-lim, lim)
    axc.set_xticks([-5, 0, 5])
    axc.set_xlabel("вклад, п.п.")
    axc.grid(axis="x", alpha=0.6)
    axc.set_axisbelow(True)
    axc.tick_params(labelsize=7)
    axc.set_title("итог за период и число эпизодов (серым)", fontsize=9,
                  pad=20, loc="left")
    _save(fig, "fig_positions_2026.pdf")


def fig_stocks() -> None:
    trades = _load("trades.csv", parse_dates=["entry_date", "exit_date"])
    prices = _load("prices_2026.csv", index_col=0, parse_dates=True)
    eq = _load("equity_daily.csv", index_col=0, parse_dates=True)
    if trades is None or prices is None or eq is None:
        return
    t0, t1 = eq.index[0], eq.index[-1]
    tickers = sorted(prices.columns)
    per_page, ncol, nrow = 12, 3, 4
    n_pages = math.ceil(len(tickers) / per_page)
    for pg in range(n_pages):
        chunk = tickers[pg * per_page:(pg + 1) * per_page]
        fig, axes = plt.subplots(nrow, ncol, figsize=(8.6, 9.6))
        axes = axes.ravel()
        for k, ax in enumerate(axes):
            if k >= len(chunk):
                ax.set_axis_off()
                continue
            tk = chunk[k]
            p = prices[tk].dropna()
            ax.plot(p.index, p.values, color=INK, lw=1.0)
            sub = trades[trades["ticker"] == tk]
            pnl_tk = sub["net_pnl_pct"].sum()
            for tr in sub.itertuples():
                a = max(tr.entry_date, t0)
                b = tr.exit_date if pd.notna(tr.exit_date) else t1
                c = C_BLUE if tr.side == "long" else C_RED
                ax.axvspan(a, b, color=c, alpha=0.16, lw=0)
                if not tr.entered_before_window and tr.entry_date >= t0:
                    ax.plot([tr.entry_date], [p.reindex([tr.entry_date]).iloc[0]],
                            marker="^" if tr.side == "long" else "v",
                            color=c, ms=5)
                if pd.notna(tr.exit_date):
                    ax.plot([tr.exit_date], [p.reindex([tr.exit_date]).iloc[0]],
                            marker="x", color=c, ms=5, mew=1.4)
            ax.set_title(f"{tk}  вклад {pnl_tk:+.2f} п.п.", fontsize=8)
            ax.set_xlim(t0, t1)
            _month_axis(ax)
            ax.tick_params(labelsize=7)
            ax.grid(axis="y", alpha=0.6)
            ax.set_axisbelow(True)
        fig.suptitle(f"Торговля по бумагам, top k=3 drop n=2, {PERIOD}, "
                     f"лист {pg + 1} из {n_pages}", fontsize=9, y=0.995)
        fig.tight_layout(rect=(0, 0, 1, 0.98))
        _save(fig, f"fig_stocks_p{pg + 1}.pdf")


if __name__ == "__main__":
    # fig_signal переехала в holdout26_b2_k3n2_explain_figs.py вместе с
    # остальными схемами; геометрическая fig_projection заменена там же на
    # fig_neutralize с реальным составом книги.
    fig_equity()
    fig_dd()
    fig_legs()
    fig_positions()
    fig_stocks()
