#!/usr/bin/env python
"""Наборы признаков контура B в раскладке wf: колонка на прогон, 909 и 910 рядом.

Ряды берутся из прогонов scripts/fullfit_compare.py --lib-exp <N>, каталоги
experiments/contourB_exp_<N>. Комбайнер учится на трейне 2013-2022 одним фитом и
замораживается; окно метрик читается целиком.

Цвет — набор признаков, стиль линии — комбайнер. Эталоны IMOEX и RUONIA серым и вне
категориальной палитры: это опорные уровни, а не двенадцатая и тринадцатая серии.

Книга B2 не начисляет доход на кэш, поэтому кривая — чистая альфа, а RUONIA — полный
доход денежного рынка; напрямую они несопоставимы.

    .venv/bin/python scripts/plot_contourB_windows.py
    .venv/bin/python scripts/plot_contourB_windows.py --window val_2023_2024
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENTS = ROOT / "experiments"

EXPS = (909, 910)
ARMS = ("equal_rank", "ic_blend")
ARM_STYLE = {"equal_rank": "-", "ic_blend": (0, (4, 1.6))}
LINE_WIDTH = 0.85
BENCH_WIDTH = 0.8

SURFACE = "#fcfcfb"
INK = "#1a1a1a"
MUTED = "#6b6b6b"
GRID = "#e3e3e0"
BENCH_COLOR = "#8a8a8a"
BENCH_STYLE = {"IMOEX": (0, (1, 0)), "RUONIA": (0, (3, 2, 1, 2))}

# Роль набора, а не его имя: у 909 библиотеки называются base118/medium53/strong27,
# у 910 — base190/medium150/strong47. Цвет должен совпадать в обеих колонках.
ROLE_COLOR = {
    "strong": "#0072B2",
    "medium": "#D55E00",
    "base": "#009E73",
    "clustermean32": "#CC79A7",
    "clusters32": "#56B4E9",
    "pool448_greedy32": "#7F3F98",
    "pool448_top32_abs_ic_last2y": "#E69F00",
    "pool448_top32": "#B03A2E",
    # Серый занят эталонами, поэтому у наборов его нет ни в одном оттенке.
    "pool448_top32_abs_mean_ic": "#882255",
    "pool448_top32_ic_hit_rate": "#117733",
    "pool448": "#8C6D31",
}
ROLE_LABEL = {
    "clustermean32": "среднее 32 кластеров",
    "clusters32": "представители 32 кластеров",
    "pool448_greedy32": "жадный набор 32",
    "pool448_top32_abs_ic_last2y": "топ-32 по свежему IC",
    "pool448_top32": "топ-32 по ICIR",
    "pool448_top32_abs_mean_ic": "топ-32 по среднему IC",
    "pool448_top32_ic_hit_rate": "топ-32 по доле знака",
    "pool448": "исходный пул 448",
}

WINDOW_TITLE = {
    "full_2013_2026": ("2013-2026", "вся история; до 2022-12-31 окно совпадает с обучением"),
    "val_2023_2024": ("2023-2024", "тестовое окно кампании"),
    "test_2025_2026": ("2025-2026", "отложенная выборка"),
}
MARKS = {
    "full_2013_2026": (("2023-01-01", "конец обучения"), ("2025-01-01", "холдаут")),
}


def role_of(name: str) -> str:
    for prefix in ("strong", "medium", "base"):
        if name.startswith(prefix) and name[len(prefix):].isdigit():
            return prefix
    return name


def label_of(name: str) -> str:
    """Подпись по роли, без числа факторов: у 909 и 910 библиотеки разного размера,
    и «base 118» с «base 190» дали бы две строки легенды на одну и ту же серию.
    Размеры уносятся в заголовок колонки."""
    role = role_of(name)
    if role in ("strong", "medium", "base"):
        return role
    return ROLE_LABEL.get(name, name)


def read(exp: int, name: str, arm: str, window: str) -> pd.Series | None:
    p = EXPERIMENTS / f"contourB_exp_{exp}" / "series" / f"{name}__{arm}__{window}.csv"
    if not p.is_file():
        return None
    s = pd.read_csv(p, parse_dates=["begin"]).set_index("begin")["net"]
    return (1.0 + s).cumprod()


def _style(ax, span_days: int) -> None:
    ax.set_facecolor(SURFACE)
    ax.grid(True, color=GRID, linewidth=0.7, alpha=0.9)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)
    ax.tick_params(colors=MUTED, labelsize=9)
    if span_days > 3 * 365:
        ax.xaxis.set_major_locator(mdates.YearLocator())
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    else:
        ax.xaxis.set_major_locator(mdates.MonthLocator(interval=4))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%m.%Y"))


def _label_ends(ax, ends: list) -> None:
    """Подписи итогового PnL у правого края; близкие значения разводятся по вертикали."""
    if not ends:
        return
    span = max(v for v, _, _ in ends) - min(v for v, _, _ in ends)
    gap = max(span * 0.045, 2.0)
    placed: list[float] = []
    for value, when, color in sorted(ends):
        y = value if not placed else max(value, placed[-1] + gap)
        placed.append(y)
        ax.annotate(f"{value:+.0f}%", xy=(when, y), xytext=(5, 0),
                    textcoords="offset points", va="center", fontsize=7.5,
                    color=color, annotation_clip=False, zorder=4)


def build(window: str, arms: tuple[str, ...], dst: Path) -> None:
    reports = {e: json.loads((EXPERIMENTS / f"contourB_exp_{e}" / "report.json").read_text())
               for e in EXPS}
    lo, hi = reports[EXPS[0]]["windows"][window]
    span_days = (pd.Timestamp(hi) - pd.Timestamp(lo)).days
    # Подписи концов читаются, только когда серий немного: при двух руках их вдвое больше.
    with_ends = len(arms) == 1

    fig, axes = plt.subplots(2, len(EXPS), figsize=(14.5, 8.6), facecolor=SURFACE,
                             sharex="col", sharey="row",
                             gridspec_kw={"height_ratios": (2, 1)})
    handles: dict[str, object] = {}
    for col, exp in enumerate(EXPS):
        ax_eq, ax_dd = axes[0][col], axes[1][col]
        _style(ax_eq, span_days)
        _style(ax_dd, span_days)
        ends: list = []
        names = sorted(reports[exp]["sets"],
                       key=lambda n: -reports[exp]["sets"][n]["arms"][arms[0]][window]["net_pnl"])
        for bench, style in BENCH_STYLE.items():
            s = read(exp, "benchmark", bench.lower(), window)
            if s is None:
                continue
            pct = (s / s.iloc[0] - 1.0) * 100.0
            line, = ax_eq.plot(pct.index, pct.values, color=BENCH_COLOR, linestyle=style,
                               linewidth=BENCH_WIDTH, zorder=1, label=bench)
            handles.setdefault(bench, line)
            ends.append((float(pct.iloc[-1]), pct.index[-1], BENCH_COLOR))
            dd = (s / s.cummax() - 1.0) * 100.0
            ax_dd.plot(dd.index, dd.values, color=BENCH_COLOR, linestyle=style,
                       linewidth=BENCH_WIDTH, zorder=1)
        for name in names:
            color = ROLE_COLOR.get(role_of(name), "#999999")
            for arm in arms:
                s = read(exp, name, arm, window)
                if s is None:
                    continue
                pct = (s / s.iloc[0] - 1.0) * 100.0
                key = f"{label_of(name)} · {arm}" if len(arms) > 1 else label_of(name)
                line, = ax_eq.plot(pct.index, pct.values, color=color,
                                   linestyle=ARM_STYLE[arm], linewidth=LINE_WIDTH,
                                   zorder=2, label=key)
                handles.setdefault(key, line)
                dd = (s / s.cummax() - 1.0) * 100.0
                ax_dd.plot(dd.index, dd.values, color=color, linestyle=ARM_STYLE[arm],
                           linewidth=LINE_WIDTH - 0.1, zorder=2)
                if with_ends:
                    ends.append((float(pct.iloc[-1]), pct.index[-1], color))
        if with_ends:
            _label_ends(ax_eq, ends)
        for i, (when, note) in enumerate(MARKS.get(window, ())):
            mark = pd.Timestamp(when)
            for ax in (ax_eq, ax_dd):
                ax.axvline(mark, color=MUTED, linewidth=1.0, linestyle=(0, (2, 3)), zorder=1)
            ax_eq.annotate(note, xy=(mark, 1.0), xycoords=("data", "axes fraction"),
                           xytext=(4, -10 - 13 * i), textcoords="offset points",
                           fontsize=8.5, color=MUTED, ha="left", va="top")
        ax_eq.axhline(0.0, color=GRID, linewidth=1.0, zorder=0)
        ax_dd.axhline(0.0, color=GRID, linewidth=1.0, zorder=0)
        sizes = {role_of(n): reports[exp]["sets"][n]["n_factors"]
                 for n in reports[exp]["sets"] if role_of(n) in ("strong", "medium", "base")}
        ax_eq.set_title(f"exp_{exp} · strong {sizes.get('strong')} / "
                        f"medium {sizes.get('medium')} / base {sizes.get('base')}",
                        color=INK, fontsize=11, loc="left")
        ax_eq.margins(x=0.12 if with_ends else 0.02)
    axes[0][0].set_ylabel("PnL от старта, %", color=MUTED, fontsize=10)
    axes[1][0].set_ylabel("просадка, %", color=MUTED, fontsize=10)
    for ax in (axes[0][0], axes[1][0]):
        ax.yaxis.set_major_formatter(
            matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:+.0f}%"))

    label, kind = WINDOW_TITLE[window]
    arm_note = "обе руки" if len(arms) > 1 else f"метод {arms[0]}"
    ncol = 4 if len(handles) <= 14 else 5
    rows = -(-len(handles) // ncol)
    foot = 0.05 + 0.027 * rows
    fig.legend(list(handles.values()), list(handles), frameon=False, fontsize=8.5,
               labelcolor=INK, ncol=ncol, loc="lower center", bbox_to_anchor=(0.5, 0.004))
    fig.suptitle(f"{label}, {kind}: наборы признаков на библиотеках кампании выреза, "
                 f"{arm_note}\n"
                 "обучение комбайнера 2013–2022 одним фитом, модель заморожена · "
                 "книга B2: 3 лонг + 3 шорт, до 2 замен на сторону, 3 бп за сторону\n"
                 "книга не начисляет доход на кэш: кривая — чистая альфа, "
                 "RUONIA — полный доход денежного рынка",
                 color=INK, fontsize=11, x=0.01, ha="left", va="top")
    fig.tight_layout(rect=(0, foot, 1, 0.90))
    fig.savefig(dst, dpi=150, facecolor=SURFACE)
    plt.close(fig)
    print(f"wrote {dst.relative_to(ROOT)} ({len(handles)} рядов на колонку)")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="контур B в раскладке wf: 909 и 910 рядом")
    ap.add_argument("--window", default="full_2013_2026", choices=list(WINDOW_TITLE))
    ap.add_argument("--out-dir", default="experiments/exp_909_910")
    args = ap.parse_args(argv)

    dst = ROOT / args.out_dir
    dst.mkdir(parents=True, exist_ok=True)
    tag = args.window
    build(args.window, ARMS, dst / f"contourB_{tag}_both.png")
    for arm in ARMS:
        build(args.window, (arm,), dst / f"contourB_{tag}_{arm}.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
