#!/usr/bin/env python
"""Фигуры holdout26_b2: капитал, просадка, помесячные доходности, разложение по
ногам, сравнение с книгой B1 на том же окне.

Данные: exp_NN/daily_p21.csv, daily_nosign.csv, daily_ls.csv, metrics.json,
benchmarks_daily.csv (пишет scripts/holdout26_b2_selected.py) и готовые B1-ряды
../holdout26_b1/exp_NN/daily_p21.csv (только чтение).

Нормировка всех кривых: path = equity / equity[первый бар]. Бенчмарки MCFTRR и
RUONIA на каждой фигуре (правило проекта); ценовой IMOEX справочно. Тип бэктеста
в заголовке каждой фигуры.

Запуск: .venv/bin/python experiments/holdout26_b2/report_src/make_figs.py
"""
from __future__ import annotations

import json
import warnings
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parents[1]
B1_BASE = BASE.parent / "holdout26_b1"
FIGS = Path(__file__).resolve().parent / "figs"
FIGS.mkdir(parents=True, exist_ok=True)

INK = "#20242B"
MUT = "#6A7280"
GRID = "#E3E6EA"
C_BLUE = "#2F6DA3"
C_RED = "#7A1F12"
C_GREEN = "#1E5631"

BOOKS = {22: ("exp_22 (F2 IC)", C_BLUE),
         23: ("exp_23 (F3 ICIR)", "#B4622B"),
         24: ("exp_24 (F4 ricir)", C_GREEN),
         26: ("exp_26 (F1, эвол. под B2)", "#6B3FA0"),
         27: ("exp_27 (F5, эвол. под B2)", "#8F7A1E")}
BENCH_STYLE = {"mcftrr_ret": ("MCFTRR", "#444444", "--"),
               "imoex_ret": ("IMOEX ценовой", MUT, "-."),
               "ruonia_ret": ("RUONIA", "#8A8983", ":")}
NOSIGN_LS = (0, (5, 2))
TITLE_BOOK = "B2 бета-нейтральная, top-10/bottom-10 drop n=1"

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
    """B2/ls: equity = (1+net).cumprod() уже стартует от 1 виртуального бара до
    окна, первый бар несёт настоящий PnL дрейфующей книги. Нормировка на первый
    бар (как в B1-фигурах, где первый бар нёс только комиссию входа) выкидывала
    бы день и расходилась с таблицей метрик."""
    return equity


def _path_b1(equity: pd.Series) -> pd.Series:
    """B1: конвенция B1-фигур, комиссия входа списана до старта пути."""
    return equity / equity.iloc[0]


def load():
    daily = {}
    for e in BOOKS:
        for mix in ("p21", "nosign", "ls"):
            p = BASE / f"exp_{e}/daily_{mix}.csv"
            if p.exists():
                daily[(e, mix)] = pd.read_csv(p, index_col=0, parse_dates=True)
    bench = pd.read_csv(BASE / "exp_22/benchmarks_daily.csv",
                        index_col=0, parse_dates=True)
    metrics = {e: json.loads((BASE / f"exp_{e}/metrics.json").read_text())
               for e in BOOKS if (BASE / f"exp_{e}/metrics.json").exists()}
    return daily, bench, metrics


def bench_paths(bench: pd.DataFrame) -> dict[str, tuple[pd.Series, str, str]]:
    return {label: ((1 + bench[col].fillna(0)).cumprod(), c, ls)
            for col, (label, c, ls) in BENCH_STYLE.items()}


def equity(daily, bench):
    fig, ax = plt.subplots(figsize=(8.4, 4.6))
    ax.grid(axis="y", alpha=0.7)
    ax.set_axisbelow(True)
    for e, (label, c) in BOOKS.items():
        for mix, ls, lw in (("p21", "-", 1.9), ("nosign", NOSIGN_LS, 1.1)):
            if (e, mix) not in daily:
                continue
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
    ax.set_title(f"Капитал портфелей, {TITLE_BOOK}, март–июль 2026",
                 fontsize=9, loc="left")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d.%m"))
    ax.legend(loc="upper left", frameon=False, fontsize=6.5, ncol=2)
    _save(fig, "equity.pdf")


def equity_ls(daily, bench):
    """Долларо-нейтральное наложение ls (без бета-нейтрализации) на композите p21."""
    fig, ax = plt.subplots(figsize=(8.4, 4.2))
    ax.grid(axis="y", alpha=0.7)
    ax.set_axisbelow(True)
    for e, (label, c) in BOOKS.items():
        if (e, "ls") not in daily:
            continue
        eq = _path(daily[(e, "ls")]["equity"])
        ax.plot(eq.index, eq, color=c, lw=1.9,
                label=f"{label} ({eq.iloc[-1]-1:+.1%})", solid_capstyle="round")
    for label, (eq, c, ls) in bench_paths(bench).items():
        ax.plot(eq.index, eq, color=c, lw=1.5, ls=ls,
                label=f"{label} ({eq.iloc[-1]-1:+.1%})")
    ax.axhline(1.0, color=MUT, lw=0.7)
    ax.set_ylabel("капитал, старт = 1")
    ax.set_title("Лонг-шорт наложение ls (долларо-нейтральное, с фрикциями шорта), "
                 "композит П-21, март–июль 2026", fontsize=9, loc="left")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d.%m"))
    ax.legend(loc="upper left", frameon=False, fontsize=7, ncol=2)
    _save(fig, "equity_ls.pdf")


def drawdown(daily, bench):
    fig, ax = plt.subplots(figsize=(8.4, 3.4))
    ax.grid(axis="y", alpha=0.7)
    ax.set_axisbelow(True)
    rows = [(label, _path(daily[(e, "p21")]["equity"]), c, "-", 1.8)
            for e, (label, c) in BOOKS.items() if (e, "p21") in daily]
    rows += [(label, eq, c, ls, 1.5) for label, (eq, c, ls) in bench_paths(bench).items()]
    for label, eq, c, ls, lw in rows:
        dd = eq / eq.cummax() - 1.0
        ax.plot(dd.index, dd, color=c, ls=ls, lw=lw, label=label)
        ax.annotate(f"{label} {dd.min():.0%}", (dd.index[-1], dd.iloc[-1]),
                    xytext=(6, 0), textcoords="offset points",
                    color=INK, fontsize=7.5, va="center")
    ax.set_ylabel("просадка от максимума")
    ax.set_title(f"Просадка от максимума, {TITLE_BOOK} (смесь П-21), март–июль 2026",
                 fontsize=9, loc="left")
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d.%m"))
    ax.set_xlim(None, bench.index[-1] + pd.Timedelta(days=40))
    ax.legend(loc="lower left", frameon=False, fontsize=7)
    _save(fig, "drawdown.pdf")


def monthly(daily, bench):
    cols = {}
    for e, (label, c) in BOOKS.items():
        if (e, "p21") not in daily:
            continue
        r = daily[(e, "p21")]["net"].fillna(0)
        cols[label] = (1 + r).groupby(r.index.to_period("M")).prod() - 1
    for col, (label, c, ls) in BENCH_STYLE.items():
        r = bench[col].fillna(0)
        cols[label] = (1 + r).groupby(r.index.to_period("M")).prod() - 1
    df = pd.DataFrame(cols)
    months = [p.strftime("%Y-%m") for p in df.index]
    colors = ([c for _, c in BOOKS.values()]
              + [c for _, c, _ in BENCH_STYLE.values()])
    hatches = [None] * len(BOOKS) + ["//", "\\\\", ".."]
    n = len(df.columns)
    width = 0.10
    x = np.arange(len(df))
    fig, ax = plt.subplots(figsize=(8.4, 3.4))
    ax.grid(axis="y", alpha=0.7)
    ax.set_axisbelow(True)
    for i, (name, color, hatch) in enumerate(zip(df.columns, colors, hatches)):
        ax.bar(x + (i - (n - 1) / 2) * (width + 0.005), df[name].to_numpy(),
               width=width, color=color, hatch=hatch, edgecolor="white",
               linewidth=0.8, label=name)
    ax.axhline(0, color=INK, lw=0.9)
    ax.set_xticks(x, months)
    ax.set_title(f"Доходность по месяцам, {TITLE_BOOK} (смесь П-21), март–июль 2026",
                 fontsize=9, loc="left")
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
    ax.set_ylabel("доходность за месяц")
    ax.legend(loc="lower left", frameon=False, fontsize=6.5, ncol=2)
    _save(fig, "monthly.pdf")


def legs(metrics):
    """Разложение по ногам: годовые ставки каждой ноги, сырая и сверх своей
    рыночной части. Главная фигура для чтения падающего рынка: у сырой короткой
    ноги на падении большой плюс от рынка, избыток показывает собственно альфу."""
    keys = [("b2_long_ann", "длинная, сырая"),
            ("b2_short_ann", "короткая, сырая"),
            ("b2_long_excess_ann", "длинная, сверх рынка"),
            ("b2_short_excess_ann", "короткая, сверх рынка")]
    colors = [C_GREEN, C_RED, "#7FB069", "#C97B63"]
    exps = [e for e in BOOKS if e in metrics]
    x = np.arange(len(exps))
    width = 0.19
    fig, ax = plt.subplots(figsize=(8.4, 3.6))
    ax.grid(axis="y", alpha=0.7)
    ax.set_axisbelow(True)
    for i, ((key, label), c) in enumerate(zip(keys, colors)):
        vals = [metrics[e]["mixes"]["p21"]["metrics"].get(key, np.nan) for e in exps]
        ax.bar(x + (i - 1.5) * (width + 0.01), vals, width=width, color=c,
               edgecolor="white", linewidth=0.8, label=label)
        for xi, v in zip(x, vals):
            ax.annotate(f"{v:+.0%}", (xi + (i - 1.5) * (width + 0.01), v),
                        xytext=(0, 3 if v >= 0 else -10), textcoords="offset points",
                        ha="center", fontsize=6.5, color=INK)
    ax.axhline(0, color=INK, lw=0.9)
    ax.set_xticks(x, [BOOKS[e][0] for e in exps], fontsize=7.5)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
    ax.set_ylabel("годовая ставка ноги")
    ax.set_title(f"Разложение PnL по ногам, {TITLE_BOOK} (смесь П-21), "
                 "март–июль 2026", fontsize=9, loc="left")
    ax.legend(loc="upper left", frameon=False, fontsize=7, ncol=2)
    _save(fig, "legs.pdf")


def b1_vs_b2(daily, bench):
    """Наложение книг на одном окне: B1 (готовые ряды B1-холдоута), B2 и ls."""
    exps = [e for e in (22, 23, 24)
            if (B1_BASE / f"exp_{e}/daily_p21.csv").exists() and (e, "p21") in daily]
    if not exps:
        warnings.warn("b1_vs_b2: нет данных, фигура пропущена")
        return
    fig, axes = plt.subplots(len(exps), 1, figsize=(8.4, 3.1 * len(exps)),
                             sharex=True)
    axes = np.atleast_1d(axes)
    for ax, e in zip(axes, exps):
        ax.grid(axis="y", alpha=0.7)
        ax.set_axisbelow(True)
        b1 = pd.read_csv(B1_BASE / f"exp_{e}/daily_p21.csv",
                         index_col=0, parse_dates=True)["equity"]
        rows = [("B1 лонг top-10/drop-1", _path_b1(b1), "#8A5A00", "-"),
                ("B2 бета-нейтральная", _path(daily[(e, "p21")]["equity"]),
                 BOOKS[e][1], "-"),
                ("ls долларо-нейтральное", _path(daily[(e, "ls")]["equity"]),
                 MUT, (0, (5, 2)))]
        for label, eq, c, ls in rows:
            ax.plot(eq.index, eq, color=c, lw=1.8, ls=ls,
                    label=f"{label} ({eq.iloc[-1]-1:+.1%})")
        for label, (eq, c, ls) in bench_paths(bench).items():
            if label == "IMOEX ценовой":
                continue
            ax.plot(eq.index, eq, color=c, lw=1.3, ls=ls,
                    label=f"{label} ({eq.iloc[-1]-1:+.1%})")
        ax.axhline(1.0, color=MUT, lw=0.7)
        ax.set_ylabel("капитал, старт = 1")
        ax.set_title(f"{BOOKS[e][0]}: смесь П-21 в трёх книгах", fontsize=9, loc="left")
        ax.legend(loc="lower left", frameon=False, fontsize=7, ncol=2)
    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%d.%m"))
    fig.suptitle("Одна смесь, три книги: B1 лонг, B2 бета-нейтральная, ls, "
                 "март–июль 2026", fontsize=10, y=0.995)
    fig.tight_layout(rect=(0, 0, 1, 0.985))
    _save(fig, "b1_vs_b2.pdf")


def main() -> None:
    daily, bench, metrics = load()
    equity(daily, bench)
    equity_ls(daily, bench)
    drawdown(daily, bench)
    monthly(daily, bench)
    legs(metrics)
    b1_vs_b2(daily, bench)


if __name__ == "__main__":
    main()
