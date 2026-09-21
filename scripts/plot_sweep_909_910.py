#!/usr/bin/env python3
"""Графики серии прогонов walk-forward по длине обучающего окна (909 и 910).

Читает experiments/exp_909_910/summary_{glued,segments}.csv, пишет png в
experiments/exp_909_910/plots/.

Три рисунка:
  1. Доходность против длины обучения — есть ли зависимость.
  2. Разброс по девяти дырам против итогового числа — что больше, сигнал или шум.
  3. Доходность по каждой дыре — какие окна тянут результат.
"""

from __future__ import annotations

import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

BASE = pathlib.Path(__file__).resolve().parent.parent / "experiments" / "exp_909_910"
OUT = BASE / "plots"

# Палитра проверена scripts/validate_palette.js: разделение при дальтонизме
# 9.2 дельта-E, обычное зрение 27.6. Аква ниже 3:1 к фону — поэтому у каждой
# линии есть подпись и своя форма маркера, цвет не единственный признак.
SERIES = {
    "equal_rank": ("#2a78d6", "o", "равные ранги"),
    "ic_blend": ("#eb6834", "s", "взвешивание по IC"),
    "catboost_yetirank": ("#1baf7a", "^", "CatBoost YetiRank"),
}
ORDER = list(SERIES)

INK = "#0b0b0b"
INK_2 = "#52514e"
INK_MUTED = "#8a8985"
SURFACE = "#fcfcfb"
GRID = "#e4e3df"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "figure.facecolor": SURFACE,
    "axes.facecolor": SURFACE,
    "axes.edgecolor": GRID,
    "axes.labelcolor": INK_2,
    "text.color": INK,
    "xtick.color": INK_2,
    "ytick.color": INK_2,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "savefig.facecolor": SURFACE,
    "savefig.dpi": 160,
    "savefig.bbox": "tight",
})


def xlabels(df: pd.DataFrame) -> list[str]:
    """Ось длины обучения: пять фиксированных длин плюс «всё» для expanding."""
    lens = sorted({int(v) for v in df.loc[df.scheme == "holes", "train_bars"].dropna()})
    return [str(v) for v in lens] + ["всё"]


def xpos(row, labels: list[str]) -> int:
    key = "всё" if row.scheme == "expanding" else str(int(row.train_bars))
    return labels.index(key)


def style_axis(ax, *, zero: bool = True) -> None:
    ax.grid(axis="y", color=GRID, linewidth=0.8, zorder=0)
    ax.set_axisbelow(True)
    if zero:
        ax.axhline(0, color=INK_MUTED, linewidth=1.0, zorder=1)


# ---------------------------------------------------------------- рисунок 1

def fig_train_length(glued: pd.DataFrame) -> None:
    labels = xlabels(glued)
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.4), sharey=True)

    for ax, exp in zip(axes, ("909", "910")):
        sub = glued[glued.exp.astype(str) == exp]
        for arm in ORDER:
            colour, marker, name = SERIES[arm]
            rows = sub[sub.arm == arm].copy()
            rows["x"] = rows.apply(lambda r: xpos(r, labels), axis=1)
            rows = rows.sort_values("x")
            ax.plot(rows.x, rows.net_pnl, color=colour, linewidth=2.0,
                    marker=marker, markersize=8, markeredgecolor=SURFACE,
                    markeredgewidth=2, label=name, zorder=3)
        style_axis(ax)
        ax.set_xticks(range(len(labels)))
        ax.set_xticklabels(labels)
        ax.set_xlabel("длина обучающего окна, баров")
        ax.set_title(f"розыгрыш {exp}", color=INK, fontsize=11, loc="left", pad=10)

    axes[0].set_ylabel("накопленная доходность на дырах")
    axes[0].yaxis.set_major_formatter(lambda v, _: f"{v:+.0%}".replace("+0%", "0"))
    axes[1].legend(frameon=False, loc="upper left", bbox_to_anchor=(1.02, 1.0),
                   labelcolor=INK_2)

    fig.suptitle("Длина обучающего окна ничего не решает", x=0.02, ha="left",
                 fontsize=13, color=INK, y=1.04)
    fig.text(0.02, 0.98, "накопленная доходность на склейке девяти вырезанных окон, "
                         "445 баров, издержки 3 базисных пункта за сторону",
             ha="left", fontsize=9, color=INK_2)
    fig.savefig(OUT / "01_train_length.png")
    plt.close(fig)


# ---------------------------------------------------------------- рисунок 2

def fig_spread(segments: pd.DataFrame, glued: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.4), sharey=True)

    for ax, exp in zip(axes, ("909", "910")):
        seg = segments[segments.exp.astype(str) == exp]
        glu = glued[glued.exp.astype(str) == exp]
        for i, arm in enumerate(ORDER):
            colour, marker, _ = SERIES[arm]
            pts = seg[seg.arm == arm].net_pnl
            jitter = (pd.Series(range(len(pts))) % 11 - 5) / 34.0
            ax.scatter(i + jitter.to_numpy(), pts.to_numpy(), s=26, color=colour,
                       alpha=0.42, edgecolor="none", zorder=2)
            # итоги шести настроек: полоса от худшей к лучшей и медиана поверх
            vals = glu[glu.arm == arm].net_pnl
            ax.plot([i, i], [vals.min(), vals.max()], color=INK, linewidth=7,
                    solid_capstyle="butt", alpha=0.18, zorder=4)
            ax.plot([i - 0.17, i + 0.17], [vals.median()] * 2, color=INK,
                    linewidth=2.4, solid_capstyle="butt", zorder=5)
        style_axis(ax)
        ax.set_xticks(range(len(ORDER)))
        ax.set_xticklabels([SERIES[a][2].replace(" ", "\n", 1) for a in ORDER])
        ax.set_title(f"розыгрыш {exp}", color=INK, fontsize=11, loc="left", pad=10)

    axes[0].set_ylabel("доходность")
    axes[0].yaxis.set_major_formatter(lambda v, _: f"{v:+.0%}".replace("+0%", "0"))
    fig.suptitle("Разброс по отдельным окнам больше самого результата", x=0.02,
                 ha="left", fontsize=13, color=INK, y=1.04)
    fig.text(0.02, 0.98, "точки — доходность на каждом из девяти окон при каждой из "
                         "шести настроек; серая полоса — разброс итогов по шести "
                         "настройкам, черта — их медиана",
             ha="left", fontsize=9, color=INK_2)
    fig.savefig(OUT / "02_spread.png")
    plt.close(fig)


# ---------------------------------------------------------------- рисунок 3

def fig_by_hole(segments: pd.DataFrame) -> None:
    fig, axes = plt.subplots(2, 1, figsize=(11.5, 7.0), sharex=False)

    for ax, exp in zip(axes, ("909", "910")):
        seg = segments[segments.exp.astype(str) == exp]
        holes = sorted(seg.segment.unique())
        for arm in ORDER:
            colour, marker, name = SERIES[arm]
            med = [seg[(seg.arm == arm) & (seg.segment == h)].net_pnl.median()
                   for h in holes]
            ax.plot(range(len(holes)), med, color=colour, linewidth=2.0,
                    marker=marker, markersize=7, markeredgecolor=SURFACE,
                    markeredgewidth=2, label=name, zorder=3)
        style_axis(ax)
        ax.set_xticks(range(len(holes)))
        ax.set_xticklabels([h[:4] for h in holes])
        ax.set_title(f"розыгрыш {exp}", color=INK, fontsize=11, loc="left", pad=8)
        ax.yaxis.set_major_formatter(lambda v, _: f"{v:+.0%}".replace("+0%", "0"))

    axes[0].legend(frameon=False, loc="upper left", bbox_to_anchor=(1.01, 1.0),
                   labelcolor=INK_2)
    axes[1].set_xlabel("год вырезанного окна")
    fig.suptitle("Равные ранги и взвешивание по IC повторяют друг друга, CatBoost — нет",
                 x=0.02, ha="left", fontsize=13, color=INK, y=1.075)
    fig.text(0.02, 1.035, "медиана по шести настройкам длины обучения для каждого окна",
             ha="left", fontsize=9, color=INK_2)
    fig.text(0.02, 1.010, "корреляция по окнам: равные с IC 0.66 на 909 и 0.93 на 910; "
                          "с CatBoost 0.34 и −0.35",
             ha="left", fontsize=9, color=INK_2)
    fig.savefig(OUT / "03_by_hole.png")
    plt.close(fig)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    glued = pd.read_csv(BASE / "summary_glued.csv")
    segments = pd.read_csv(BASE / "summary_segments.csv")
    fig_train_length(glued)
    fig_spread(segments, glued)
    fig_by_hole(segments)
    for p in sorted(OUT.glob("*.png")):
        print(p.relative_to(BASE.parent.parent), f"{p.stat().st_size // 1024} КБ")


if __name__ == "__main__":
    main()
