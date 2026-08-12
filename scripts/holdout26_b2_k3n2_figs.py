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

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "experiments" / "holdout26_b2" / "trades_2026"
BENCH = ROOT / "experiments" / "holdout26_b2" / "sweep_fit" / "benchmarks_w202601.csv"
FIGS = ROOT / "docs" / "holdout26_b2_k3n2_src" / "figs"

INK = "#20242B"
MUT = "#6A7280"
GRID = "#E3E6EA"
C_BLUE = "#2F6DA3"
C_RED = "#7A1F12"
C_GREEN = "#1E5631"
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


def fig_signal() -> None:
    """Качественная схема сигнала: значения -> ранги -> центрирование ->
    смесь 347 факторов. Данные условные, картинка поясняющая."""
    rng = np.random.default_rng(3)
    n = 8
    raw = np.array([0.2, 0.9, 1.4, 2.1, 2.6, 3.4, 4.2, 11.0])
    order = np.arange(n)
    ranks = (order + 1) / (n + 1)
    centered = ranks - ranks.mean()

    fig, (ax0, ax1, ax2) = plt.subplots(
        1, 3, figsize=(8.8, 3.3), gridspec_kw={"width_ratios": [1, 1, 1.35]})

    # Панель 1: значения одного фактора -> процентильные ранги
    y_raw = raw / raw.max()
    y_rank = ranks
    for i in range(n):
        ax0.plot([0, 1], [y_raw[i], y_rank[i]], color=MUT, lw=0.8)
        ax0.plot([0], [y_raw[i]], marker="o", ms=4, color=INK)
        ax0.plot([1], [y_rank[i]], marker="o", ms=4, color=C_NAVY)
    ax0.text(0, 1.13, "значения\nфактора", ha="center", fontsize=8.5,
             color=INK)
    ax0.text(1, 1.13, "ранги\n$p$", ha="center", fontsize=8.5, color=C_NAVY)
    ax0.annotate("выброс сжат: ранг не знает\nвеличину, только порядок",
                 xy=(0.03, 1.0), xytext=(0.34, 0.86), fontsize=7.5,
                 color=INK,
                 arrowprops=dict(arrowstyle="->", color=MUT, lw=0.8))
    ax0.set_xlim(-0.35, 1.35)
    ax0.set_ylim(-0.06, 1.24)
    ax0.set_xticks([])
    ax0.set_yticks([])
    for sp in ax0.spines.values():
        sp.set_visible(False)
    ax0.set_title("шаг 1: ранжирование бумаг", fontsize=9)

    # Панель 2: центрирование рангов
    xs = np.arange(n)
    ax1.bar(xs, centered, width=0.62,
            color=[C_BLUE if v > 0 else C_RED for v in centered])
    ax1.axhline(0, color=MUT, lw=0.8)
    ax1.annotate("$p - \\bar p$: выше среднего плюс,\nниже минус; сумма = 0",
                 (0.03, 0.86), xycoords="axes fraction", fontsize=7.5,
                 color=INK)
    ax1.set_xticks([])
    ax1.set_yticks([-0.4, 0, 0.4])
    ax1.set_xlabel("бумаги, по возрастанию ранга")
    ax1.set_ylim(-0.55, 0.62)
    ax1.grid(axis="y", alpha=0.6)
    ax1.set_axisbelow(True)
    ax1.set_title("шаг 2: центрирование", fontsize=9)

    # Панель 3: смесь = среднее центрированных рангов 347 факторов
    strength = np.linspace(-0.30, 0.30, n) + rng.normal(0, 0.02, n)
    strength.sort()
    for i in range(n):
        dots = np.clip(strength[i] + rng.normal(0, 0.16, 30), -0.5, 0.5)
        ax2.plot(np.full(30, i) + rng.uniform(-0.16, 0.16, 30), dots,
                 ls="none", marker=".", ms=2.4, color=MUT, alpha=0.55)
    cols = [C_RED] * 3 + ["#B9BEC6"] * (n - 6) + [C_BLUE] * 3
    ax2.bar(xs, strength, width=0.56, color=cols, zorder=3)
    ax2.axhline(0, color=MUT, lw=0.8)
    ax2.annotate("продажа:\nтройка снизу", (0.4, -0.43), fontsize=7.5,
                 color=C_RED)
    ax2.annotate("покупка:\nтройка сверху", (n - 3.4, 0.38), fontsize=7.5,
                 color=C_BLUE)
    ax2.annotate("точки: вклады отдельных факторов\nстолбик: их среднее,"
                 " сигнал $s_i$", (0.02, 0.03), xycoords="axes fraction",
                 fontsize=7.5, color=INK)
    ax2.set_xticks([])
    ax2.set_yticks([-0.4, 0, 0.4])
    ax2.set_xlabel("бумаги, по возрастанию сигнала")
    ax2.set_ylim(-0.62, 0.62)
    ax2.grid(axis="y", alpha=0.6)
    ax2.set_axisbelow(True)
    ax2.set_title("шаг 3: смесь 347 факторов", fontsize=9)

    fig.tight_layout()
    _save(fig, "fig_signal_2026.pdf")


def fig_projection() -> None:
    """Геометрия весов: проекция на нейтральную прямую и нормировка длины.
    Схема в координатах весов двух бумаг, подписи разнесены по пустым зонам."""
    import numpy as _np
    u = _np.array([_np.cos(_np.radians(18)), _np.sin(_np.radians(18))])
    x = _np.array([0.35, 1.05])
    wt = float(x @ u) * u

    fig, (ax0, ax1) = plt.subplots(1, 2, figsize=(8.8, 4.2))

    # ---- левая панель: проекция -----------------------------------------
    ax = ax0
    ax.plot([-1.40 * u[0], 1.75 * u[0]], [-1.40 * u[1], 1.75 * u[1]],
            color=MUT, lw=1.1)
    ax.annotate("", xy=tuple(x), xytext=(0, 0),
                arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.7))
    ax.annotate("", xy=tuple(wt), xytext=(0, 0),
                arrowprops=dict(arrowstyle="-|>", color=C_GREEN, lw=2.0))
    ax.plot([x[0], wt[0]], [x[1], wt[1]], color=C_RED, ls="--", lw=1.2)
    n_hat = (x - wt) / _np.linalg.norm(x - wt)
    c0 = wt - 0.10 * u
    ax.plot([c0[0], c0[0] + 0.10 * n_hat[0], wt[0] + 0.10 * n_hat[0]],
            [c0[1], c0[1] + 0.10 * n_hat[1], wt[1] + 0.10 * n_hat[1]],
            color=MUT, lw=0.8)
    ax.plot([0], [0], marker="o", ms=3, color=INK)

    ax.text(0.33, 1.12, "$x$: желаемые позиции", ha="center", va="bottom",
            fontsize=8.5, color=INK)
    ax.text(0.64, 0.70, "проекция: кратчайший сдвиг,\nубирающий связь с рынком",
            ha="left", va="center", fontsize=8.5, color=C_RED)
    ax.text(0.78, 0.02, "$\\tilde w$: нейтральный портфель",
            ha="left", va="top", fontsize=8.5, color=C_GREEN)
    ax.text(-1.40, -0.58, "прямая $N$: все нейтральные\nпортфели "
            "(из уравнений шага 4)", ha="left", va="top",
            fontsize=8.5, color=INK)
    ax.set_xlim(-1.55, 1.95)
    ax.set_ylim(-1.05, 1.50)
    ax.set_title("Шаг 4. Проекция: убираем зависимость от рынка",
                 fontsize=9.5)

    # ---- правая панель: нормировка ---------------------------------------
    ax = ax1
    d = _np.array([[1, 0], [0, 1], [-1, 0], [0, -1], [1, 0]], dtype=float)
    ax.fill(d[:4, 0], d[:4, 1], color=GRID, alpha=0.5, lw=0)
    ax.plot(d[:, 0], d[:, 1], color=MUT, lw=1.1)
    wt2 = 1.55 * u
    w2 = u / _np.abs(u).sum()
    ax.plot([-1.30 * u[0], 1.80 * u[0]], [-1.30 * u[1], 1.80 * u[1]],
            color=MUT, lw=0.7, ls=":")
    ax.annotate("", xy=tuple(wt2), xytext=(0, 0),
                arrowprops=dict(arrowstyle="-|>", color=C_GREEN, lw=2.0))
    ax.annotate("", xy=tuple(w2), xytext=(0, 0),
                arrowprops=dict(arrowstyle="-|>", color=C_NAVY, lw=2.3))
    ax.annotate("", xy=(w2[0] + 0.04, w2[1] + 0.10),
                xytext=(wt2[0] - 0.03, wt2[1] + 0.08),
                arrowprops=dict(arrowstyle="->", color=MUT, lw=0.9,
                                connectionstyle="arc3,rad=0.22"))
    # все подписи колонкой справа от рисунка, на самом графике текста нет
    legend = [
        ("$\\tilde w$: до нормировки", C_GREEN),
        ("$w$: итог, задействован\nровно весь капитал", C_NAVY),
        ("серая стрелка: длина\nсжимается, направление\nне меняется", MUT),
        ("ромб: портфели, целиком\nиспользующие капитал\nбез плеча", INK),
    ]
    y = 1.00
    for txt, col in legend:
        ax.text(1.75, y, txt, ha="left", va="top", fontsize=8.5, color=col)
        y -= 0.20 * (txt.count("\n") + 1) + 0.16
    ax.set_xlim(-1.35, 3.35)
    ax.set_ylim(-1.30, 1.10)
    ax.set_title("Шаг 5. Нормировка: размер под весь капитал",
                 fontsize=9.5)

    for ax in (ax0, ax1):
        ax.set_aspect("equal")
        ax.axhline(0, color=GRID, lw=0.8)
        ax.axvline(0, color=GRID, lw=0.8)
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.set_xlabel("вес бумаги 1", fontsize=8, color=MUT)
        ax.set_ylabel("вес бумаги 2", fontsize=8, color=MUT)
    fig.tight_layout()
    _save(fig, "fig_projection_2026.pdf")


def fig_positions() -> None:
    trades = _load("trades.csv", parse_dates=["entry_date", "exit_date"])
    eq = _load("equity_daily.csv", index_col=0, parse_dates=True)
    if trades is None or eq is None:
        return
    t0, t1 = eq.index[0], eq.index[-1]
    order = (trades.groupby("ticker")["entry_date"].min().sort_values().index.tolist())
    ypos = {t: i for i, t in enumerate(order)}
    fig, ax = plt.subplots(figsize=(8.4, 0.22 * len(order) + 1.2))
    for tr in trades.itertuples():
        y = ypos[tr.ticker]
        a = max(tr.entry_date, t0)
        b = tr.exit_date if pd.notna(tr.exit_date) else t1
        c = C_BLUE if tr.side == "long" else C_RED
        ax.plot([a, b], [y, y], color=c, lw=3.2, solid_capstyle="butt")
        if not tr.entered_before_window:
            ax.plot([a], [y], marker="|", color=INK, ms=7, mew=1.2)
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels(order, fontsize=7)
    ax.set_ylim(-0.8, len(order) - 0.2)
    ax.invert_yaxis()
    ax.set_xlim(t0, t1)
    _month_axis(ax)
    ax.set_xlabel("2026 год, месяц")
    ax.grid(axis="x", alpha=0.7)
    ax.set_axisbelow(True)
    from matplotlib.lines import Line2D
    ax.legend(handles=[Line2D([], [], color=C_BLUE, lw=3, label="длинная позиция"),
                       Line2D([], [], color=C_RED, lw=3, label="короткая позиция")],
              frameon=False, fontsize=8, ncol=2, loc="lower left",
              bbox_to_anchor=(0.0, 1.005))
    ax.set_title(f"Эпизоды позиций, top k=3 drop n=2, {PERIOD}", fontsize=9, pad=22)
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
    fig_signal()
    fig_projection()
    fig_equity()
    fig_dd()
    fig_legs()
    fig_positions()
    fig_stocks()
