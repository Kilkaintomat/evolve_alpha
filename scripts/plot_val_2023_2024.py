#!/usr/bin/env python3
"""Капитал и просадка на 2023–2024: по одному рисунку на набор факторов и прогон.

Шесть рисунков: три набора (strong, medium, base) × два прогона (909, 910).

Источник — дневные ряды скрипта wf_train_predict_val:
  experiments/exp_<N>/wf_val_b1/<набор>/daily_<модель>_<режим>.csv   книга B1
  experiments/exp_<N>/wf_val/<набор>/daily_<модель>_<режим>.csv      книга B2

Какая книга где — установлено по коду и по паспортам, а не по названию каталога:
  * ветка b1 вызывает run_walkforward с сеткой FULL_GRID и записывает
    realized_beta = nan (scripts/wf_train_predict_val.py:254-263);
    в experiments/exp_*/wf_val_b1/*/metrics.json стоит "kind": "b1".
  * ветка b2 вызывает simulate_beta_neutral и записывает настоящую бету
    (там же, :265-268). В experiments/exp_*/wf_val/*/metrics.json поля "kind"
    нет — каталог посчитан версией скрипта до появления этого поля, — но
    realized_beta там числом, значит это книга B2.

Оговорка, которую надо произносить вслух: книга B2 здесь посчитана с 10 именами
на ногу и одной заменой за бар (дефолты ключей --top-k / --n-drop, строки 82-83),
а боевая конвенция кампании — три имени на ногу и две замены.

Режимы:
  single         один фит на 2013–2022, модель заморожена на всё окно 2023–2024
  stepwise_last  дообучение скользящим окном по ходу 2023–2024

У равных рангов подгоняемых параметров нет, поэтому оба режима совпадают
до последнего знака и рисуется одна линия.

Запуск:
    python3 scripts/plot_val_2023_2024.py            # книга B1
    python3 scripts/plot_val_2023_2024.py --book b2  # книга B2
"""

from __future__ import annotations

import argparse
import json
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "experiments" / "exp_909_910" / "plots"

BOOKS = {
    "b1": {
        "dir": "wf_val_b1",
        "title": "книга B1 по ТЗ",
        "note": "книга B1 по ТЗ, длинные позиции, сетка FULL_GRID; "
                "комиссия 3 базисных пункта за сторону",
    },
    "b2": {
        "dir": "wf_val",
        "title": "книга B2, бета-нейтральная",
        "note": "книга B2 бета-нейтральная, 10 имён на ногу, одна замена за бар "
                "(не боевая конвенция 3/2); комиссия 3 базисных пункта за сторону",
    },
}

LIBS = {
    "selected_strong": "strong",
    "selected_ensemble": "medium",
    "selected_ensemble_nobh": "base",
}

# Цвет — модель, штрих — режим обучения. Пара проверена валидатором палитры:
# разделение при дальтонизме 9.2, при обычном зрении 27.6.
LINES = [
    ("equal_rank", "single", "#2a78d6", "-", "равные ранги"),
    ("ic_blend", "single", "#eb6834", "-", "взвешивание по IC, один фит"),
    ("ic_blend", "stepwise_last", "#eb6834", "--", "взвешивание по IC, с дообучением"),
]

INK, INK_2, INK_MUTED = "#0b0b0b", "#52514e", "#8a8985"
SURFACE, GRID = "#fcfcfb", "#e4e3df"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10,
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE,
    "axes.edgecolor": GRID, "axes.labelcolor": INK_2, "text.color": INK,
    "xtick.color": INK_2, "ytick.color": INK_2,
    "axes.spines.top": False, "axes.spines.right": False,
    "savefig.facecolor": SURFACE, "savefig.dpi": 160, "savefig.bbox": "tight",
})


def series(exp: str, book_dir: str, lib: str, model: str, mode: str) -> pd.DataFrame | None:
    path = ROOT / "experiments" / f"exp_{exp}" / book_dir / lib / f"daily_{model}_{mode}.csv"
    if not path.is_file():
        return None
    df = pd.read_csv(path)
    # столбец даты назван по-разному: в книге B1 это date, в книге B2 — begin
    df["begin"] = pd.to_datetime(df["begin" if "begin" in df.columns else "date"])
    df["drawdown"] = df.equity / df.equity.cummax() - 1.0
    return df


def headline(exp: str, book_dir: str, lib: str, model: str, mode: str) -> dict:
    path = ROOT / "experiments" / f"exp_{exp}" / book_dir / lib / "metrics.json"
    if not path.is_file():
        return {}
    res = json.loads(path.read_text()).get("results") or {}
    return ((res.get(model) or {}).get(mode) or {})


def n_factors(exp: str, book_dir: str, lib: str) -> int | None:
    path = ROOT / "experiments" / f"exp_{exp}" / book_dir / lib / "metrics.json"
    return json.loads(path.read_text()).get("n_factors") if path.is_file() else None


def draw(exp: str, lib: str, book: str) -> pathlib.Path | None:
    spec = BOOKS[book]
    book_dir, lib_name = spec["dir"], LIBS[lib]

    fig, (ax_eq, ax_dd) = plt.subplots(
        2, 1, figsize=(9.6, 6.4), sharex=True,
        gridspec_kw={"height_ratios": [2.2, 1.0], "hspace": 0.12})

    drawn = []
    for model, mode, colour, dash, name in LINES:
        df = series(exp, book_dir, lib, model, mode)
        if df is None or df.empty:
            continue
        m = headline(exp, book_dir, lib, model, mode)
        pnl = m.get("net_pnl")
        mdd = m.get("max_drawdown")
        # итоговые числа уходят прямо в легенду: подпись и результат в одном месте
        label = name if pnl is None else (
            f"{name}   {pnl:+.0%}, просадка {abs(mdd):.0%}" if mdd is not None
            else f"{name}   {pnl:+.0%}")
        ax_eq.plot(df.begin, (df.equity - 1) * 100, color=colour, linewidth=2.0,
                   linestyle=dash, label=label, zorder=3)
        ax_dd.fill_between(df.begin, df.drawdown * 100, 0, color=colour,
                           alpha=0.15, linewidth=0, zorder=2)
        ax_dd.plot(df.begin, df.drawdown * 100, color=colour, linewidth=1.6,
                   linestyle=dash, zorder=3)
        drawn.append(name)

    if not drawn:
        plt.close(fig)
        return None

    for ax in (ax_eq, ax_dd):
        ax.grid(axis="y", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        ax.axhline(0, color=INK_MUTED, linewidth=1.0)
    ax_eq.set_ylabel("накопленная доходность")
    ax_eq.yaxis.set_major_formatter(lambda v, _: f"{v:+.0f}%".replace("+0%", "0"))
    ax_eq.legend(frameon=False, loc="upper left", labelcolor=INK_2, fontsize=9.5)
    ax_dd.set_ylabel("просадка")
    ax_dd.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax_dd.xaxis.set_major_locator(mdates.MonthLocator(bymonth=(1, 4, 7, 10)))
    ax_dd.xaxis.set_major_formatter(mdates.DateFormatter("%m.%y"))
    ax_dd.set_xlabel("месяц.год")

    n = n_factors(exp, book_dir, lib)
    fig.suptitle(f"Прогон {exp}, набор {lib_name}" + (f", {n} факторов" if n else ""),
                 x=0.02, ha="left", fontsize=13, color=INK, y=1.015)
    fig.text(0.02, 0.975, f"окно 2023–2024, {spec['note']}",
             ha="left", fontsize=9, color=INK_2)
    fig.text(0.02, 0.948, "обучение на 2013–2022; окно 2023–2024 не видели "
                          "ни эволюция, ни отбор факторов",
             ha="left", fontsize=9, color=INK_2)

    path = OUT / f"val2324_{book}_{exp}_{lib_name}.png"
    fig.savefig(path)
    plt.close(fig)
    return path


def main() -> None:
    ap = argparse.ArgumentParser(description="Капитал и просадка на 2023–2024")
    ap.add_argument("--book", choices=tuple(BOOKS), default="b1")
    args = ap.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    for exp in ("909", "910"):
        for lib in LIBS:
            p = draw(exp, lib, args.book)
            print(p.relative_to(ROOT) if p else f"{exp} {lib}: рядов не найдено")


if __name__ == "__main__":
    main()
