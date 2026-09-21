#!/usr/bin/env python
"""Капитал и просадка контура полного фита на 2023-2024, ВСЕ посчитанные наборы.

Ряды берутся из report.json, а не из списка в коде: набор, который посчитан, но не
попал на график, иначе теряется молча. Панели разделены по методу сборки композита,
эталоны рисуются в обеих.

Запуск:
    .venv/bin/python scripts/fullfit_fig.py
    .venv/bin/python scripts/fullfit_fig.py --wide
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib as mpl
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ARMS = ("equal_rank", "ic_blend")

LABELS = {
    "pool448": "исходный пул 448",
    "base347": "base 347",
    "strong263": "strong 263",
    "pool448_top32": "топ-32 по ICIR",
    "pool448_top32_abs_mean_ic": "топ-32 по среднему IC",
    "pool448_top32_ic_hit_rate": "топ-32 по доле знака",
    "pool448_top32_abs_ic_last2y": "топ-32 по свежему IC",
    "pool448_greedy32": "жадный набор 32",
    "clusters32": "представители 32 кластеров",
    "clusters32_d_abs": "кластеры 32, расстояние",
    "clusters32_raw": "кластеры 32, сырые корреляции",
    "clustermean32": "среднее 32 кластеров",
    "lib131": "библиотека контура B, 131",
}
BENCH = {"imoex": ("IMOEX", "#555555"), "ruonia": ("RUONIA", "#aa8800")}

# Границы режимов внутри окна: где кончается обучение комбайнера и где начинается
# отложенная выборка.
MARKS = {
    "full_2013_2026": (("2023-01-01", "конец обучения"), ("2025-01-01", "холдаут")),
}


def series_path(base: Path, name: str, arm: str, window: str | None) -> Path:
    """Ряд окна, с откатом на файлы прогонов до разбиения по окнам."""
    if window:
        p = base / "series" / f"{name}__{arm}__{window}.csv"
        if p.is_file():
            return p
    return base / "series" / f"{name}__{arm}.csv"


def read(base: Path, name: str, arm: str, window: str | None = None):
    p = series_path(base, name, arm, window)
    if not p.is_file():
        return None
    s = pd.read_csv(p, parse_dates=["begin"]).set_index("begin")["net"]
    return (1.0 + s).cumprod()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="график контура полного фита")
    ap.add_argument("--dir", default="experiments/fullfit_compare")
    ap.add_argument("--window", default="val_2023_2024",
                    help="окно метрик: val_2023_2024 или test_2025_2026")
    ap.add_argument("--wide", action="store_true")
    ap.add_argument("--only", nargs="+", default=None,
                    help="оставить на графике только эти наборы")
    ap.add_argument("--out", default=None, help="имя файла без расширения")
    args = ap.parse_args(argv)
    base = ROOT / args.dir
    window = args.window
    report = json.loads((base / "report.json").read_text())
    names = [n for n in report["sets"]
             if series_path(base, n, ARMS[0], window).is_file()]
    if args.only:
        missing = [n for n in args.only if n not in names]
        if missing:
            raise SystemExit(f"нет рядов для наборов: {missing}")
        names = list(args.only)
    def net_pnl(name: str) -> float:
        m = report["sets"][name]["arms"][ARMS[0]]
        if "net_pnl" not in m:  # отчёт с разбивкой по периодам
            m = m[window]
        return float(m["net_pnl"])

    names.sort(key=lambda n: -net_pnl(n))

    palette = mpl.colormaps["tab20"]
    color = {n: palette(i % 20) for i, n in enumerate(names)}

    win_lo, win_hi = report.get("windows", {}).get(window, ("2013-01-01", "2026-12-31"))
    span_days = (pd.Timestamp(win_hi) - pd.Timestamp(win_lo)).days
    size = (17, 17 / (1700 / 654)) if args.wide else (15, 10)
    fig, axes = plt.subplots(2, 2, figsize=size, sharex=True,
                             gridspec_kw={"height_ratios": [2, 1]})
    for col, arm in enumerate(ARMS):
        a1, a2 = axes[0][col], axes[1][col]
        for n in names:
            eq = read(base, n, arm, window)
            if eq is None:
                continue
            dd = (eq / eq.cummax() - 1.0) * 100
            lab = f"{LABELS.get(n, n)}: {(eq.iloc[-1]-1)*100:+.1f}%"
            a1.plot(eq.index, (eq.values - 1.0) * 100, color=color[n], lw=1.5, label=lab)
            a2.plot(dd.index, dd.values, color=color[n], lw=1.1)
        for key, (lab, c) in BENCH.items():
            eq = read(base, "benchmark", key, window)
            if eq is None:
                continue
            dd = (eq / eq.cummax() - 1.0) * 100
            a1.plot(eq.index, (eq.values - 1.0) * 100, color=c, ls=":", lw=2.0,
                    label=f"{lab}: {(eq.iloc[-1]-1)*100:+.1f}%")
            a2.plot(dd.index, dd.values, color=c, ls=":", lw=1.4)
        # Засечки режимов внутри окна. Без них кривая через 2022 читается как один
        # режим, хотя слева от первой засечки отрезок in-sample.
        for i, (when, note) in enumerate(MARKS.get(window, ())):
            mark = pd.Timestamp(when)
            for ax in (a1, a2):
                ax.axvline(mark, color="#888888", lw=1.0, ls=(0, (2, 3)), zorder=0)
            a1.annotate(note, xy=(mark, 1.0), xycoords=("data", "axes fraction"),
                        xytext=(4, -12 - 14 * i), textcoords="offset points",
                        fontsize=9, color="#666666", ha="left", va="top")
        a1.axhline(0.0, color="#bbbbbb", lw=0.8)
        a1.set_title(f"метод {arm}", fontsize=13)
        a1.set_ylabel("доходность, %")
        a1.legend(fontsize=10, loc="upper left", ncol=1)
        a2.set_ylabel("просадка, %")
        for ax in (a1, a2):
            ax.grid(alpha=0.25)
            ax.tick_params(labelsize=11)
            # На четырнадцати годах засечка раз в четыре месяца даёт 42 подписи,
            # они наезжают друг на друга и ось становится нечитаемой.
            if span_days > 3 * 365:
                ax.xaxis.set_major_locator(mdates.YearLocator())
                ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
            else:
                ax.xaxis.set_major_locator(mdates.MonthLocator(interval=4))
                ax.xaxis.set_major_formatter(mdates.DateFormatter("%m.%Y"))

    if not args.wide:
        book = report.get("book", {})
        lo, hi = report.get("windows", {}).get(window, ("", ""))
        fit = report.get("fit", ["2013", "2022"])
        lib = report.get("library_exp")
        head = (f"Библиотека кампании выреза exp_{lib}" if lib
                else "Полный фит, библиотека exp_22")
        fig.suptitle(
            f"{head}: обучение комбайнера {fit[0]}…{fit[1]}, метрики {lo}…{hi}. "
            f"Книга B2, {book.get('top_k', 3)} имени на ногу, "
            f"{book.get('n_drop', 2)} замены, {book.get('fee_bps', 3.0):g} бп",
            fontsize=12)
        fig.tight_layout(rect=(0, 0, 1, 0.96))
    else:
        fig.tight_layout()
    suffix = "_wide" if args.wide else ""
    stem = args.out or f"fig_equity_dd_{window}{suffix}"
    for ext in ("png", "pdf"):
        p = base / f"{stem}.{ext}"
        fig.savefig(p, dpi=170 if ext == "png" else None)
        print(f"wrote {p.relative_to(ROOT)}  ({len(names)} наборов, обе руки)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
