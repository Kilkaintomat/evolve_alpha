"""Карта обучения: где какая схема walk-forward учится и где читает результат.

Три панели на одной календарной оси 2013-2024:

  A  классический скользящий walk-forward по всей панели — то, как обычно рисуют
     walk-forward: окна тайлятся с шагом step по всей истории, результат читается
     везде. В прогонах 909/910 такого НЕ запускалось.
  B  схема holes — то, чем посчитаны заголовочные числа: девять блоков, по одному
     на вырезанное окно, обучение из видимых баров слева, чтения вне дыр нет.
  C  схема continuous — тайлинг как в A, но окна, чей OOS не задевает дыру,
     отбрасываются, а бары дыр вычёркиваются из train и tune.

Блоки B и C читаются из plan.json реальных прогонов, а не рисуются от руки.
Тайлинг A строится тем же кодом геометрии (wf_rankers.build_windows), что и C.

    PYTHONPATH=src .venv/bin/python scripts/plot_wf_schemes_diagram.py --exp 909
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

SURFACE = "#fcfcfb"
INK = "#1a1a1a"
MUTED = "#6b6b6b"
GRID = "#e3e3e0"
TRAIN = "#0072B2"
TUNE = "#56B4E9"
OOS = "#D55E00"
SKIP = "#b0b0ad"
HOLE_BG = "#ede9e2"


def panel_dates() -> pd.DatetimeIndex:
    from foundation.panel_loader import load_panel
    return load_panel("train_val", include_warmup=True)["ret"].unstack("secid").index


def hole_windows(exp: int):
    meta = json.loads((ROOT / f"experiments/exp_{exp}/run_meta.json").read_text())
    return [(pd.Timestamp(a), pd.Timestamp(b))
            for a, b in meta["fit_exclude"]["windows"]]


def blocks_from_plan(exp: int, sub: str) -> list[dict]:
    """Блоки из плана прогона; отметка «выброшен» берётся из журнала руки.

    plan.json пишется ДО обучения и знает только про блоки, отсеянные геометрией.
    Блок, у которого схлопнулось tune-окно, отсеивается уже в цикле руки по
    MIN_TUNE_ROWS, и эта причина живёт только в journal_<arm>.json.
    """
    base = ROOT / f"experiments/exp_{exp}/cutout_wf/{sub}"
    blocks = json.loads((base / "plan.json").read_text())["blocks"]
    journal = json.loads((base / "journal_equal_rank.json").read_text())
    for block, record in zip(blocks, journal):
        if record.get("skipped"):
            block["skipped"] = record["skipped"]
    return blocks


def classic_tiling(dates: pd.DatetimeIndex, *, train=100, tune=30, oos=30,
                   step=30, skip=2) -> list[dict]:
    """Классический скользящий walk-forward по всей панели, ничего не выбрасывая."""
    out = []
    start = train + tune
    while start + oos <= len(dates):
        tr = dates[start - train - tune:start - tune - skip]
        tu = dates[start - tune:start - skip]
        oo = dates[start:start + oos - skip]
        out.append({"train_range": [str(tr[0].date()), str(tr[-1].date())],
                    "tune_range": [str(tu[0].date()), str(tu[-1].date())],
                    "oos_range": [str(oo[0].date()), str(oo[-1].date())],
                    "skipped": None})
        start += step
    return out


def draw(ax, blocks: list[dict], title: str, holes, xlim, *, show_tune=True) -> None:
    ax.set_facecolor(SURFACE)
    for lo, hi in holes:
        ax.axvspan(lo, hi, color=HOLE_BG, zorder=0)
    for i, b in enumerate(blocks):
        y = i
        dead = b.get("skipped") is not None
        if b.get("train_range"):
            a, z = (pd.Timestamp(x) for x in b["train_range"])
            ax.plot([a, z], [y, y], color=SKIP if dead else TRAIN, lw=2.4,
                    solid_capstyle="butt", zorder=2)
        if show_tune and b.get("tune_range"):
            a, z = (pd.Timestamp(x) for x in b["tune_range"])
            ax.plot([a, z], [y, y], color=SKIP if dead else TUNE, lw=2.4,
                    solid_capstyle="butt", zorder=2)
        if b.get("oos_range"):
            a, z = (pd.Timestamp(x) for x in b["oos_range"])
            ax.plot([a, z], [y, y], color=SKIP if dead else OOS, lw=3.2,
                    solid_capstyle="butt", zorder=3)
    ax.set_ylim(len(blocks) + 0.5, -1.5)
    ax.set_xlim(*xlim)
    ax.set_ylabel("блок", color=MUTED, fontsize=9)
    ax.set_title(title, color=INK, fontsize=11, loc="left", pad=6)
    ax.grid(True, axis="x", color=GRID, linewidth=0.8, alpha=0.9)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors=MUTED, labelsize=9)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", type=int, default=909)
    args = ap.parse_args()
    exp = args.exp

    dates = panel_dates()
    holes = hole_windows(exp)
    xlim = (dates[0], dates[-1])

    classic = classic_tiling(dates)
    holes_blocks = blocks_from_plan(exp, "holes_strong")
    cont_blocks = blocks_from_plan(exp, "continuous_strong")
    cont_skipped = sum(1 for b in cont_blocks if b.get("skipped"))
    # plan.json не хранит tune_range, поэтому у B и C рисуется только train и OOS
    for b in holes_blocks + cont_blocks:
        b.setdefault("tune_range", None)

    fig, axes = plt.subplots(3, 1, figsize=(12, 12.5), facecolor=SURFACE,
                             gridspec_kw={"height_ratios": [len(classic),
                                                            len(holes_blocks) * 2.2,
                                                            len(cont_blocks)],
                                          "hspace": 0.38})

    draw(axes[0], classic,
         f"A. Классический скользящий walk-forward по всей панели — {len(classic)} окон, "
         f"train 100 / tune 30 / OOS 30, шаг 30.\n"
         f"    Так НЕ считалось: результат читался бы и на барах, которые видела эволюция.",
         holes, xlim)
    draw(axes[1], holes_blocks,
         f"B. Схема holes — чем посчитаны все числа отчёта. {len(holes_blocks)} блоков, "
         f"по одному на вырезанное окно.\n"
         f"    Обучение — 98 видимых баров слева от дыры, чтение — вся дыра, "
         f"смещения шагом нет.",
         holes, xlim)
    draw(axes[2], cont_blocks,
         f"C. Схема continuous — тайлинг как в A, но {cont_skipped} из {len(cont_blocks)} "
         f"блоков выброшено (серым): у них tune схлопнулся в ноль.\n"
         f"    Окна, чей OOS не задевает дыру, не считаются вовсе.",
         holes, xlim)

    handles = [Line2D([], [], color=TRAIN, lw=3, label="train"),
               Line2D([], [], color=TUNE, lw=3, label="tune (руки equal_rank / ic_blend его не читают)"),
               Line2D([], [], color=OOS, lw=3.5, label="OOS — где читается результат"),
               Line2D([], [], color=SKIP, lw=3, label="блок выброшен"),
               Patch(facecolor=HOLE_BG, label="вырезанные окна: эволюция их не видела")]
    fig.legend(handles=handles, frameon=False, fontsize=9, labelcolor=INK,
               ncol=3, loc="upper left", bbox_to_anchor=(0.01, 0.975))

    fig.suptitle(f"exp_{exp}: где каждая схема walk-forward учится и где читает результат",
                 color=INK, fontsize=13, x=0.01, ha="left", y=1.005)
    dst = ROOT / f"experiments/exp_{exp}/plots/wf_schemes_map.png"
    dst.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(dst, dpi=150, facecolor=SURFACE, bbox_inches="tight")
    plt.close(fig)
    print(f"A классический {len(classic)} окон | B holes {len(holes_blocks)} | "
          f"C continuous {len(cont_blocks)}, выброшено {cont_skipped}")
    print(dst.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
