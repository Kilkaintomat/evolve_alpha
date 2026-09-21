"""Кривые 2023-2024 для обучения по шагам против обучения единым окном.

Читает выход scripts/wf_train_predict_val.py (daily_<рука>_<режим>.csv) и рисует ту же
пару панелей, что scripts/plot_stage3_validation.py: накопленный PnL и просадка от пика,
эталоны IMOEX и RUONIA серым. Ось календарная и непрерывная, поэтому картинка прямо
сопоставима с plots/pnl_drawdown_2023_2024.png.

Две картинки на эксперимент:

  pnl_drawdown_wfval_modes.png    одна библиотека, шесть кривых: две руки на три режима
                                  обучения. Отвечает на вопрос «что даёт обучение по
                                  шагам», потому что кроме режима ничего не меняется.
  pnl_drawdown_wfval_libs.png     один режим, шесть кривых: три библиотеки на две руки.
                                  Раскладка как в таблице отчёта.

    PYTHONPATH=src .venv/bin/python scripts/plot_wf_val.py
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENTS = ROOT / "experiments"
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from plot_stage3_validation import (ARM_STYLE, BENCH_COLOR, BENCH_STYLE, GRID, INK,
                                    LIB_COLOR, LIB_LABEL, MUTED, SURFACE, benchmarks)

EXPS = (909, 910)
LIBS = ("strong", "ensemble", "ensemble_nobh")
ARMS = ("equal_rank", "ic_blend")
MODES = ("single", "stepwise_mean", "stepwise_last")
MODE_LABEL = {"single": "единое окно", "stepwise_mean": "по шагам, среднее",
              "stepwise_last": "по шагам, последнее окно"}
MODE_COLOR = {"single": "#D55E00", "stepwise_mean": "#0072B2",
              "stepwise_last": "#009E73"}


def series(exp: int, lib: str, arm: str, mode: str) -> pd.Series | None:
    path = EXPERIMENTS / f"exp_{exp}" / "wf_val" / f"selected_{lib}" / f"daily_{arm}_{mode}.csv"
    if not path.is_file():
        return None
    net = pd.read_csv(path, index_col=0, parse_dates=True)["net"].astype(float).fillna(0.0)
    return (1.0 + net).cumprod()


def draw(exp: int, curves: list[tuple[str, pd.Series, dict]], bench: pd.DataFrame,
         title: str, dst: Path) -> None:
    fig, (ax_p, ax_d) = plt.subplots(2, 1, figsize=(11, 8), facecolor=SURFACE, sharex=True,
                                     gridspec_kw={"height_ratios": [2, 1], "hspace": 0.12})
    for ax in (ax_p, ax_d):
        ax.set_facecolor(SURFACE)
        ax.grid(True, color=GRID, linewidth=0.8, alpha=0.9)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        for side in ("left", "bottom"):
            ax.spines[side].set_color(GRID)
        ax.tick_params(colors=MUTED, labelsize=9)

    for name in bench.columns:
        s = bench[name] / bench[name].iloc[0]
        ax_p.plot(s.index, (s.values - 1.0) * 100.0, color=BENCH_COLOR,
                  linestyle=BENCH_STYLE[name], linewidth=1.6, label=name, zorder=1)
        ax_d.plot(s.index, (s / s.cummax() - 1.0).values * 100.0, color=BENCH_COLOR,
                  linestyle=BENCH_STYLE[name], linewidth=1.6, zorder=1)

    ends = []
    for label, eq, style in curves:
        pnl = (eq - 1.0) * 100.0
        ax_p.plot(pnl.index, pnl.values, label=label, **style)
        ax_d.plot(eq.index, (eq / eq.cummax() - 1.0).values * 100.0, **style)
        ends.append((float(pnl.iloc[-1]), pnl.index[-1]))

    span = max(v for v, _ in ends) - min(v for v, _ in ends)
    gap = max(span * 0.06, 2.0)
    placed: list[float] = []
    for value, when in sorted(ends):
        y = value if not placed else max(value, placed[-1] + gap)
        placed.append(y)
        ax_p.annotate(f"{value:+.0f}%", xy=(when, y), xytext=(8, 0),
                      textcoords="offset points", va="center", fontsize=9,
                      color=MUTED, annotation_clip=False)

    ax_p.axhline(0.0, color="#b3b3b0", linewidth=1.2, zorder=0)
    ax_p.set_title(title, color=INK, fontsize=12, pad=14, loc="left")
    ax_p.set_ylabel("накопленный PnL, %", color=MUTED, fontsize=10)
    ax_p.legend(frameon=False, fontsize=9, labelcolor=INK, ncol=2, loc="upper left")
    ax_p.margins(x=0.06)
    ax_d.set_ylabel("просадка от пика, %", color=MUTED, fontsize=10)
    ax_d.axhline(0.0, color="#b3b3b0", linewidth=1.2, zorder=0)
    fig.tight_layout()
    fig.savefig(dst, dpi=150, facecolor=SURFACE)
    plt.close(fig)


ARM_COLOR = {"equal_rank": "#0072B2", "ic_blend": "#D55E00"}
PAIR_STYLE = {"single": "-", "stepwise_mean": "--"}


def draw_combined(library: str, bench: pd.DataFrame, dst: Path) -> None:
    """Один щит на оба прогона: walk-forward против полного фита, PnL и просадка.

    Колонка — эксперимент, строка — панель. Цвет это рука, штрих это способ обучения;
    всё остальное (библиотека, книга, окно чтения, комиссия) у всех кривых одно.
    """
    fig, axes = plt.subplots(2, 2, figsize=(14, 8), facecolor=SURFACE, sharex=True,
                             gridspec_kw={"height_ratios": [2, 1], "hspace": 0.12,
                                          "wspace": 0.12})
    for ax in axes.ravel():
        ax.set_facecolor(SURFACE)
        ax.grid(True, color=GRID, linewidth=0.8, alpha=0.9)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        for side in ("left", "bottom"):
            ax.spines[side].set_color(GRID)
        ax.tick_params(colors=MUTED, labelsize=9)

    for col, exp in enumerate(EXPS):
        ax_p, ax_d = axes[0, col], axes[1, col]
        for name in bench.columns:
            s = bench[name] / bench[name].iloc[0]
            ax_p.plot(s.index, (s.values - 1.0) * 100.0, color=BENCH_COLOR,
                      linestyle=BENCH_STYLE[name], linewidth=1.5,
                      label=name if col == 0 else None, zorder=1)
            ax_d.plot(s.index, (s / s.cummax() - 1.0).values * 100.0, color=BENCH_COLOR,
                      linestyle=BENCH_STYLE[name], linewidth=1.5, zorder=1)

        ends = []
        for arm in ARMS:
            for mode in ("single", "stepwise_mean"):
                eq = series(exp, library, arm, mode)
                if eq is None:
                    continue
                label = (f"{arm} · " + ("полный фит" if mode == "single"
                                        else "walk-forward")) if col == 0 else None
                style = dict(color=ARM_COLOR[arm], linestyle=PAIR_STYLE[mode],
                             linewidth=2.0)
                pnl = (eq - 1.0) * 100.0
                ax_p.plot(pnl.index, pnl.values, label=label, **style)
                ax_d.plot(eq.index, (eq / eq.cummax() - 1.0).values * 100.0, **style)
                ends.append((float(pnl.iloc[-1]), pnl.index[-1]))

        span = max(v for v, _ in ends) - min(v for v, _ in ends)
        gap = max(span * 0.07, 2.0)
        placed: list[float] = []
        for value, when in sorted(ends):
            y = value if not placed else max(value, placed[-1] + gap)
            placed.append(y)
            ax_p.annotate(f"{value:+.0f}%", xy=(when, y), xytext=(6, 0),
                          textcoords="offset points", va="center", fontsize=8,
                          color=MUTED, annotation_clip=False)

        ax_p.axhline(0.0, color="#b3b3b0", linewidth=1.2, zorder=0)
        ax_d.axhline(0.0, color="#b3b3b0", linewidth=1.2, zorder=0)
        ax_p.set_title(f"exp_{exp}", color=INK, fontsize=11, loc="left", pad=8)
        ax_p.margins(x=0.08)
        if col == 0:
            ax_p.set_ylabel("накопленный PnL, %", color=MUTED, fontsize=10)
            ax_d.set_ylabel("просадка от пика, %", color=MUTED, fontsize=10)
        for label in ax_d.get_xticklabels():
            label.set_rotation(30)
            label.set_horizontalalignment("right")

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, frameon=False, fontsize=9, labelcolor=INK, ncol=6,
               loc="upper center", bbox_to_anchor=(0.5, 0.955))
    fig.suptitle(
        f"Walk-forward против полного фита: обучение 2013-2022, предсказание 2023-2024, "
        f"библиотека {LIB_LABEL[library]}\n"
        f"штрих — способ обучения, цвет — рука; библиотека, книга B2 10/1 и комиссия "
        f"3 бп у всех кривых одни",
        color=INK, fontsize=12, x=0.008, ha="left", y=1.06)
    fig.tight_layout()
    fig.savefig(dst, dpi=150, facecolor=SURFACE, bbox_inches="tight")
    plt.close(fig)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--library", default="strong", choices=LIBS,
                    help="библиотека для картинки по режимам обучения")
    ap.add_argument("--mode", default="stepwise_mean", choices=MODES,
                    help="режим обучения для картинки по библиотекам")
    args = ap.parse_args()

    bench = benchmarks()
    for exp in EXPS:
        plots = EXPERIMENTS / f"exp_{exp}" / "plots"
        plots.mkdir(parents=True, exist_ok=True)

        curves = []
        for mode in MODES:
            for arm in ARMS:
                eq = series(exp, args.library, arm, mode)
                if eq is None:
                    continue
                curves.append((f"{MODE_LABEL[mode]} · {arm}", eq,
                               dict(color=MODE_COLOR[mode], linestyle=ARM_STYLE[arm],
                                    linewidth=2.0)))
        draw(exp, curves, bench,
             f"exp_{exp}: обучение на 2013-2022, предсказание 2023-2024, "
             f"библиотека {LIB_LABEL[args.library]}\n"
             f"цвет — как обучали комбайнер, штрих — рука; книга B2 10/1, 3 бп",
             plots / "pnl_drawdown_wfval_modes.png")

        curves = []
        for lib in LIBS:
            for arm in ARMS:
                eq = series(exp, lib, arm, args.mode)
                if eq is None:
                    continue
                curves.append((f"{LIB_LABEL[lib]} · {arm}", eq,
                               dict(color=LIB_COLOR[lib], linestyle=ARM_STYLE[arm],
                                    linewidth=2.0)))
        draw(exp, curves, bench,
             f"exp_{exp}: обучение на 2013-2022 {MODE_LABEL[args.mode]}, "
             f"предсказание 2023-2024\n"
             f"цвет — библиотека допуска, штрих — рука; книга B2 10/1, 3 бп",
             plots / "pnl_drawdown_wfval_libs.png")
        print(f"exp_{exp}: {plots.relative_to(ROOT)}/pnl_drawdown_wfval_"
              f"{{modes,libs}}.png")

    # Сводная картинка лежит в каталоге каждого прогона: обзорный сайт собирает png
    # по каталогу эксперимента, и кросс-прогонной полки у него нет.
    for exp in EXPS:
        dst = EXPERIMENTS / f"exp_{exp}" / "plots" / "wf_vs_fullfit_2023_2024.png"
        draw_combined(args.library, bench, dst)
    print(f"сводная: experiments/exp_{{909,910}}/plots/wf_vs_fullfit_2023_2024.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
