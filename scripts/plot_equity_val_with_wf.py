"""equity_validation_2023_2024.png плюс кривые walk-forward на той же оси.

Толстые линии — действующие кривые стадии 3 (книга B1, комбайнер зафиксирован один раз),
ровно те, что в equity_validation_2023_2024.png. Тонкие полупрозрачные того же цвета и
штриха — тот же композит, но знаки и веса получены обучением ПО ШАГАМ по трейну
2013-2022 (scripts/wf_train_predict_val.py --book b1, режим stepwise_mean).

Кодировка не меняется: цвет — библиотека допуска, штрих — комбайнер. Способ обучения
занял третий канал — толщину и прозрачность, чтобы не заводить шесть новых цветов.

Одно различие между группами кривых, которое надо держать в голове: кривая стадии 3 —
это срез непрерывной симуляции с 2014 года, то есть на 2023-01-03 книга уже в позиции;
кривая walk-forward стартует с пустым портфелем. На уровне метрик разница мала
(exp_909 strong equal_rank: Sharpe 1.686 у стадии 3 против 1.703 при холодном старте),
но первые недели 2023 у тонких линий поэтому идут чуть иначе.

    PYTHONPATH=src .venv/bin/python scripts/plot_equity_val_with_wf.py
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENTS = ROOT / "experiments"
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from plot_stage3_validation import (ARM_STYLE, BENCH_COLOR, BENCH_STYLE, GRID, INK,
                                    LIB_COLOR, LIB_LABEL, MUTED, SURFACE, benchmarks,
                                    load)

EXPS = (909, 910)
ARMS = ("equal_rank", "ic_blend")


def wf_equity(exp: int, lib: str, arm: str, mode: str) -> pd.Series | None:
    path = (EXPERIMENTS / f"exp_{exp}" / "wf_val_b1" / f"selected_{lib}"
            / f"daily_{arm}_{mode}.csv")
    if not path.is_file():
        return None
    eq = pd.read_csv(path, index_col=0, parse_dates=True)["equity"].astype(float)
    return eq / float(eq.iloc[0])


def place_labels(ax, ends: list[tuple[float, pd.Timestamp]]) -> None:
    """Прямые подписи концов, разведённые по вертикали: иначе садятся друг на друга."""
    span = max(v for v, _ in ends) - min(v for v, _ in ends)
    gap = max(span * 0.045, 0.012)
    placed: list[float] = []
    for value, when in sorted(ends):
        y = value if not placed else max(value, placed[-1] + gap)
        placed.append(y)
        ax.annotate(f"{value:.2f}x", xy=(when, y), xytext=(8, 0),
                    textcoords="offset points", va="center", fontsize=8,
                    color=MUTED, annotation_clip=False)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="stepwise_mean",
                    choices=("single", "stepwise_mean", "stepwise_last"))
    args = ap.parse_args()

    bench = benchmarks()
    for exp in EXPS:
        data = load(exp)
        fig, ax = plt.subplots(figsize=(11.5, 6.5), facecolor=SURFACE)
        ax.set_facecolor(SURFACE)

        for name in bench.columns:
            s = bench[name] / bench[name].iloc[0]
            ax.plot(s.index, s.values, color=BENCH_COLOR, linestyle=BENCH_STYLE[name],
                    linewidth=1.6, label=name, zorder=1)

        ends: list[tuple[float, pd.Timestamp]] = []
        for (lib, arm), row in data.items():
            eq = row["equity"]
            ax.plot(eq.index, eq.values, color=LIB_COLOR[lib], linestyle=ARM_STYLE[arm],
                    linewidth=2.2, label=f"{LIB_LABEL[lib]} · {arm}", zorder=3)
            ends.append((float(eq.iloc[-1]), eq.index[-1]))

        n_wf = 0
        for (lib, arm) in data:
            eq = wf_equity(exp, lib, arm, args.mode)
            if eq is None:
                continue
            n_wf += 1
            ax.plot(eq.index, eq.values, color=LIB_COLOR[lib], linestyle=ARM_STYLE[arm],
                    linewidth=1.1, alpha=0.6, zorder=2)
            ends.append((float(eq.iloc[-1]), eq.index[-1]))

        place_labels(ax, ends)
        ax.axhline(1.0, color=GRID, linewidth=1.0, zorder=0)
        ax.set_title(f"exp_{exp}: книга B1 на валидации 2023–2024, обучение 2013–2022\n"
                     f"толстые — комбайнер зафиксирован один раз; тонкие — тот же "
                     f"композит, комбайнер обучен по шагам ({n_wf} кривых)",
                     color=INK, fontsize=12, pad=14, loc="left")
        ax.set_ylabel("капитал, кратно старту", color=MUTED, fontsize=10)
        ax.grid(True, color=GRID, linewidth=0.8, alpha=0.9)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        for side in ("left", "bottom"):
            ax.spines[side].set_color(GRID)
        ax.tick_params(colors=MUTED, labelsize=9)
        ax.margins(x=0.06)

        handles, labels = ax.get_legend_handles_labels()
        handles += [Line2D([], [], color=MUTED, lw=2.2, label="полный фит на трейне"),
                    Line2D([], [], color=MUTED, lw=1.1, alpha=0.6,
                           label="walk-forward по трейну")]
        ax.legend(handles=handles, frameon=False, fontsize=9, labelcolor=INK, ncol=2,
                  loc="upper left")

        fig.tight_layout()
        dst = EXPERIMENTS / f"exp_{exp}" / "plots" / "equity_validation_2023_2024_wf.png"
        dst.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(dst, dpi=150, facecolor=SURFACE)
        plt.close(fig)
        print(f"exp_{exp}: {len(data)} кривых стадии 3 + {n_wf} walk-forward -> "
              f"{dst.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
