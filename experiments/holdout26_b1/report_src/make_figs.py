#!/usr/bin/env python
"""Фигуры отчёта holdout26_b1: капитал, просадка, помесячные доходности,
пер-эксповые фигуры в стиле fig_growth_compare_* на окне холдаута.

Данные: exp_NN/daily_p21.csv, daily_nosign.csv (две смеси), benchmarks_daily.csv
(mcftrr_ret / imoex_ret / ruonia_ret), factor_equity.csv (equity каждого фактора),
factor_select_martin.csv (ранжирование топ-5 по Martin на SELECT 2023-2024,
основная панель: выбор подсветки для холдаута out-of-sample).

Нормировка всех кривых: path = equity / equity[первый бар], та же, что у метрик
в topk_sim (net_pnl, mdd, calmar считаются от первого бара окна). Комиссия входа
3 бп списана до старта пути, поэтому кривые сходятся с таблицей.

Бенчмарки MCFTRR и RUONIA на каждой фигуре (правило проекта); ценовой IMOEX
(без дивидендов) добавлен справочно и подписан. Тип бэктеста в заголовке каждой
фигуры.

Запуск: .venv/bin/python experiments/holdout26_b1/report_src/make_figs.py
"""
from __future__ import annotations

import warnings
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parents[1]
FIGS = Path(__file__).resolve().parent / "figs"
FIGS.mkdir(exist_ok=True)

INK = "#20242B"
MUT = "#6A7280"
GRID = "#E3E6EA"
C_BLUE = "#2F6DA3"
C_RED = "#7A1F12"
C_GREEN = "#1E5631"
C_NAVY = "#1F3A6E"

BOOKS = {22: ("exp_22 (F2 IC)", C_BLUE),
         23: ("exp_23 (F3 ICIR)", "#B4622B"),
         24: ("exp_24 (F4 ricir)", C_GREEN)}
BENCH_STYLE = {"mcftrr_ret": ("MCFTRR", "#444444", "--"),
               "imoex_ret": ("IMOEX ценовой", MUT, "-."),
               "ruonia_ret": ("RUONIA", "#8A8983", ":")}
NOSIGN_LS = (0, (5, 2))
TOP_COLORS = [C_BLUE, "#B4622B", C_GREEN, "#6B3FA0", "#8F7A1E"]

plt.rcParams.update({
    "figure.dpi": 150, "savefig.bbox": "tight", "pdf.fonttype": 42,
    "font.size": 9, "axes.titlesize": 10, "axes.labelsize": 9,
    "axes.edgecolor": MUT, "axes.linewidth": 0.7,
    "axes.spines.top": False, "axes.spines.right": False,
    "xtick.color": MUT, "ytick.color": MUT,
    "text.color": INK, "axes.labelcolor": INK,
    "grid.color": GRID, "grid.linewidth": 0.6,
})


def _save(fig, name: str) -> None:
    fig.savefig(FIGS / name)
    plt.close(fig)
    print(f"wrote {name}")


def _path(equity: pd.Series) -> pd.Series:
    return equity / equity.iloc[0]


def load():
    daily = {(e, mix): pd.read_csv(BASE / f"exp_{e}/daily_{mix}.csv",
                                   index_col=0, parse_dates=True)
             for e in BOOKS for mix in ("p21", "nosign")}
    bench = pd.read_csv(BASE / "exp_22/benchmarks_daily.csv", index_col=0, parse_dates=True)
    return daily, bench


def bench_paths(bench: pd.DataFrame) -> dict[str, tuple[pd.Series, str, str]]:
    return {label: ((1 + bench[col].fillna(0)).cumprod(), c, ls)
            for col, (label, c, ls) in BENCH_STYLE.items()}


def equity(daily, bench):
    fig, ax = plt.subplots(figsize=(8.4, 4.2))
    ax.grid(axis="y", alpha=0.7)
    ax.set_axisbelow(True)
    for e, (label, c) in BOOKS.items():
        for mix, ls, lw in (("p21", "-", 1.9), ("nosign", NOSIGN_LS, 1.2)):
            eq = _path(daily[(e, mix)]["equity"])
            tag = "П-21" if mix == "p21" else "без знаков"
            ax.plot(eq.index, eq, color=c, lw=lw, ls=ls,
                    label=f"{label} {tag} ({eq.iloc[-1]-1:+.1%})",
                    solid_capstyle="round")
    for label, (eq, c, ls) in bench_paths(bench).items():
        ax.plot(eq.index, eq, color=c, lw=1.5, ls=ls,
                label=f"{label} ({eq.iloc[-1]-1:+.1%})")
    ax.axhline(1.0, color=MUT, lw=0.7)
    ax.set_ylabel("капитал, старт = 1")
    ax.set_title("Капитал шести портфелей top k=10 drop n=1 и бенчмарков, "
                 "март–июль 2026", fontsize=9, loc="left")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d.%m"))
    ax.legend(loc="lower left", frameon=False, fontsize=7, ncol=2)
    _save(fig, "equity.pdf")


def drawdown(daily, bench):
    """Просадки книг П-21 и бенчмарков; вариант без знаков в таблице отчёта."""
    fig, ax = plt.subplots(figsize=(8.4, 3.4))
    ax.grid(axis="y", alpha=0.7)
    ax.set_axisbelow(True)
    rows = [(label, _path(daily[(e, "p21")]["equity"]), c, "-", 1.8)
            for e, (label, c) in BOOKS.items()]
    rows += [(label, eq, c, ls, 1.5) for label, (eq, c, ls) in bench_paths(bench).items()]
    for label, eq, c, ls, lw in rows:
        dd = eq / eq.cummax() - 1.0
        ax.plot(dd.index, dd, color=c, ls=ls, lw=lw, label=label)
        ax.annotate(f"{label} {dd.min():.0%}", (dd.index[-1], dd.iloc[-1]),
                    xytext=(6, 0), textcoords="offset points",
                    color=INK, fontsize=7.5, va="center")
    ax.set_ylabel("просадка от максимума")
    ax.set_title("Просадка от максимума, top k=10 drop n=1, март–июль 2026",
                 fontsize=9, loc="left")
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d.%m"))
    ax.set_xlim(None, bench.index[-1] + pd.Timedelta(days=36))
    ax.legend(loc="lower left", frameon=False, fontsize=7.5)
    _save(fig, "drawdown.pdf")


def monthly(daily, bench):
    cols = {}
    for e, (label, c) in BOOKS.items():
        r = daily[(e, "p21")]["net"].fillna(0)
        cols[label] = (1 + r).groupby(r.index.to_period("M")).prod() - 1
    for col, (label, c, ls) in BENCH_STYLE.items():
        r = bench[col].fillna(0)
        cols[label] = (1 + r).groupby(r.index.to_period("M")).prod() - 1
    df = pd.DataFrame(cols)
    months = [p.strftime("%Y-%m") for p in df.index]
    colors = ([c for _, c in BOOKS.values()]
              + [c for _, c, _ in BENCH_STYLE.values()])
    hatches = [None, None, None, "//", "\\\\", ".."]
    n = len(df.columns)
    width = 0.13
    x = np.arange(len(df))
    fig, ax = plt.subplots(figsize=(8.4, 3.4))
    ax.grid(axis="y", alpha=0.7)
    ax.set_axisbelow(True)
    for i, (name, color, hatch) in enumerate(zip(df.columns, colors, hatches)):
        ax.bar(x + (i - (n - 1) / 2) * (width + 0.01), df[name].to_numpy(), width=width,
               color=color, hatch=hatch, edgecolor="white", linewidth=0.8, label=name)
    ax.axhline(0, color=INK, lw=0.9)
    ax.set_xticks(x, months)
    ax.set_title("Доходность по месяцам, top k=10 drop n=1, март–июль 2026",
                 fontsize=9, loc="left")
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
    ax.set_ylabel("доходность за месяц")
    ax.legend(loc="lower left", frameon=False, fontsize=7, ncol=2)
    _save(fig, "monthly.pdf")


def growth_compare(daily, bench):
    """Пер-эксповая фигура в стиле fig_growth_compare_*: все факторы бледно,
    топ-5 по Martin на SELECT ярко, обе смеси жирно, бенчмарки, лог-шкала."""
    for e, (label, c) in BOOKS.items():
        feq_path = BASE / f"exp_{e}/factor_equity.csv"
        rank_path = BASE / f"exp_{e}/factor_select_martin.csv"
        if not feq_path.exists() or not rank_path.exists():
            warnings.warn(f"growth_compare: нет данных для exp_{e}, фигура пропущена")
            continue
        feq = pd.read_csv(feq_path, index_col=0, parse_dates=True)
        top5 = pd.read_csv(rank_path)["fid"].head(5).tolist()

        fig, ax = plt.subplots(figsize=(8.4, 4.6))
        ax.grid(axis="y", alpha=0.7)
        ax.set_axisbelow(True)
        others = [f for f in feq.columns if f not in top5]
        for fid in others:
            eq = _path(feq[fid].dropna())
            ax.plot(eq.index, eq, color="#C3C9D2", lw=0.5, alpha=0.25,
                    zorder=1, rasterized=True)
        ax.plot([], [], color="#C3C9D2", lw=1.0,
                label=f"прочие отобранные ({len(others)})")
        for label_b, (eq, cb, ls) in bench_paths(bench).items():
            ax.plot(eq.index, eq, color=cb, lw=1.5, ls=ls, zorder=2,
                    label=f"{label_b} (x{eq.iloc[-1]:.2f})")
        for fid, tc in zip(top5, TOP_COLORS):
            if fid not in feq.columns:
                warnings.warn(f"growth_compare exp_{e}: нет equity фактора {fid}")
                continue
            eq = _path(feq[fid].dropna())
            ax.plot(eq.index, eq, color=tc, lw=1.35, zorder=3,
                    label=f"фактор {fid[:8]} (x{eq.iloc[-1]:.2f})")
        for mix, ls, lw, mc in (("p21", "-", 3.0, C_RED),
                                ("nosign", NOSIGN_LS, 2.2, C_NAVY)):
            eq = _path(daily[(e, mix)]["equity"])
            tag = "П-21" if mix == "p21" else "без знаков"
            ax.plot(eq.index, eq, color=mc, lw=lw, ls=ls, zorder=4,
                    label=f"смесь {tag} (x{eq.iloc[-1]:.2f})")
        ax.set_yscale("log")
        ax.yaxis.set_major_formatter(lambda v, _: f"x{v:g}")
        ax.yaxis.set_minor_formatter(lambda v, _: f"x{v:g}")
        ax.set_ylabel("капитал, старт = 1 (лог)")
        ax.set_title(f"exp_{e}: одиночные факторы и смеси, top k=10 drop n=1, "
                     "март–июль 2026", fontsize=9, loc="left")
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%d.%m"))
        ax.legend(loc="lower left", frameon=False, fontsize=7, ncol=2)
        _save(fig, f"growth_compare_{e}.pdf")


def main() -> None:
    daily, bench = load()
    equity(daily, bench)
    drawdown(daily, bench)
    monthly(daily, bench)
    growth_compare(daily, bench)


if __name__ == "__main__":
    main()
