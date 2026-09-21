"""Сетка walk-forward по дырам: два комбайнера, три набора допуска, шесть геометрий.

Читает experiments/exp_<N>/cutout_wf/grid_<библиотека>_<геометрия>/metrics.json, собранные
scripts/cutout_wf_rankers.py, и пишет три графика плюс сводный CSV в
experiments/exp_909_910/.

Что показывает каждый график:

  grid_by_library      уровень Sharpe против ширины набора допуска. Точки — все ячейки
                       геометрии, планка — медиана. Ширина набора двигает результат
                       сильнее, чем выбор комбайнера.
  grid_paired_diff     парные разницы ic_blend минус equal_rank внутри ячейки. Геометрия
                       и разбиение сокращаются, остаётся вклад комбайнера.
  grid_by_train_bars   Sharpe против длины обучающего окна. Разброс внутри одной серии —
                       это цена того, что train_bars выбирается снаружи, а не на тюне.

Кодировка серий та же, что у plot_stage3_validation.py: цвет — набор допуска, стиль линии
и маркер — комбайнер.

Запуск: .venv/bin/python scripts/plot_cutout_grid.py
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENTS = ROOT / "experiments"
DST = EXPERIMENTS / "exp_909_910"

EXPS = (909, 910)
LIBS = ("strong", "ensemble", "ensemble_nobh")
ARMS = ("equal_rank", "ic_blend")
TRAIN_BARS = (50, 100, 150, 200, 300)

LIB_COLOR = {"strong": "#0072B2", "ensemble": "#D55E00", "ensemble_nobh": "#009E73"}
ARM_STYLE = {"equal_rank": "-", "ic_blend": "--"}
ARM_MARKER = {"equal_rank": "o", "ic_blend": "^"}
# Те же имена, что в отчётах стадии 3: strong — самый строгий отбор, medium — пресет
# ensemble, base — ensemble без поправки Бенджамини-Хохберга (гейт fdr_bh переведён в
# диагностику, поэтому набор почти не сужается).
LIB_LABEL = {"strong": "strong", "ensemble": "medium", "ensemble_nobh": "base"}

SURFACE = "#fcfcfb"
INK = "#1a1a1a"
MUTED = "#6b6b6b"
GRID = "#e3e3e0"

# Один контур издержек: 3 бп за сторону, уже заложенные в симулятор
# (factor_portfolio/tz_sim.py COMMISSION = 0.0003, п.14 ТЗ).
CELL_RE = re.compile(r"grid_(?P<lib>.+?)_(?P<geom>holes_tb(?P<tb>\d+)|expanding)$")


def load() -> pd.DataFrame:
    """Склеенные по девяти дырам метрики каждой ячейки сетки."""
    rows = []
    for exp in EXPS:
        for cell in sorted((EXPERIMENTS / f"exp_{exp}" / "cutout_wf").glob("grid_*")):
            m = CELL_RE.match(cell.name)
            if m is None or not (cell / "metrics.json").is_file():
                continue
            payload = json.loads((cell / "metrics.json").read_text())
            n_factors = payload["plan"]["n_factors"]
            for arm, result in payload["results"].items():
                glued = result["glued"]
                rows.append({
                    "exp": exp,
                    "library": m["lib"],
                    "scheme": "expanding" if m["geom"] == "expanding" else "holes",
                    "train_bars": int(m["tb"]) if m["tb"] else np.nan,
                    # Строковый ключ геометрии: по нему пивотится парная разница.
                    # Числовой train_bars для расширяющейся схемы не определён, а NaN
                    # в индексе pivot_table порождает фантомные комбинации уровней.
                    "geometry": "expanding" if m["geom"] == "expanding" else m["tb"],
                    "arm": arm,
                    "n_factors": n_factors,
                    "sharpe": glued["sharpe"],
                    "net_pnl": glued["net_pnl"],
                    "calmar": glued["calmar"],
                    "max_drawdown": glued["max_drawdown"],
                    "n_days": glued["n_days"],
                })
    if not rows:
        raise SystemExit("нет ячеек grid_*: сначала прогони scripts/cutout_wf_rankers.py")
    return pd.DataFrame(rows)


def _style(ax) -> None:
    ax.set_facecolor(SURFACE)
    ax.grid(True, color=GRID, linewidth=0.8, alpha=0.9)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)
    ax.tick_params(colors=MUTED, labelsize=9)


def plot_by_library(df: pd.DataFrame, dst: Path) -> None:
    """Уровень Sharpe против ширины набора: точки ячеек и медиана."""
    fig, ax = plt.subplots(figsize=(10, 6), facecolor=SURFACE)
    _style(ax)
    rng = np.random.default_rng(42)
    ticks, labels = [], []
    for i, lib in enumerate(LIBS):
        for j, arm in enumerate(ARMS):
            x = i * 3 + j
            cells = df[(df["library"] == lib) & (df["arm"] == arm)]["sharpe"].values
            # Дрожание по горизонтали: без него двенадцать точек садятся в одну линию.
            jitter = rng.uniform(-0.12, 0.12, size=len(cells))
            ax.scatter(np.full(len(cells), x) + jitter, cells, s=34,
                       color=LIB_COLOR[lib], marker=ARM_MARKER[arm],
                       alpha=0.55, linewidths=0, zorder=2)
            med = float(np.median(cells))
            ax.plot([x - 0.3, x + 0.3], [med, med], color=LIB_COLOR[lib],
                    linewidth=2.6, solid_capstyle="round", zorder=3)
            ax.annotate(f"{med:+.2f}", xy=(x + 0.34, med), fontsize=9,
                        color=INK, va="center", annotation_clip=False)
            ticks.append(x)
            labels.append(arm)
    ax.axhline(0.0, color=MUTED, linewidth=1.0, zorder=1)
    ax.set_xticks(ticks)
    ax.set_xticklabels(labels, fontsize=9)
    for i, lib in enumerate(LIBS):
        n = sorted(df[df["library"] == lib]["n_factors"].unique())
        sub = f"{LIB_LABEL[lib]}\n{'/'.join(str(v) for v in n)} факторов"
        ax.annotate(sub, xy=(i * 3 + 0.5, -0.13), xycoords=("data", "axes fraction"),
                    ha="center", va="top", fontsize=10, color=INK, annotation_clip=False)
    ax.set_title("Sharpe на девяти дырах: ширина набора допуска против выбора комбайнера",
                 color=INK, fontsize=13, pad=14, loc="left")
    ax.set_ylabel("Sharpe, склейка 445 баров", color=MUTED, fontsize=10)
    ax.margins(x=0.06)
    fig.subplots_adjust(bottom=0.18)
    fig.savefig(dst, dpi=150, facecolor=SURFACE, bbox_inches="tight")
    plt.close(fig)


def plot_paired_diff(df: pd.DataFrame, dst: Path) -> None:
    """Парная разница комбайнеров внутри ячейки: геометрия и разбиение сокращаются."""
    wide = df.pivot_table(index=["exp", "library", "geometry"],
                          columns="arm", values="sharpe").reset_index()
    wide["diff"] = wide["ic_blend"] - wide["equal_rank"]
    # Порядок ячеек внутри набора: сначала прогон, затем растущее обучающее окно,
    # расширяющаяся схема последней.
    wide["order"] = wide["geometry"].map(
        lambda g: 10 ** 4 if g == "expanding" else int(g))

    fig, ax = plt.subplots(figsize=(10, 6), facecolor=SURFACE)
    _style(ax)
    ticks, labels = [], []
    for i, lib in enumerate(LIBS):
        sub = wide[wide["library"] == lib].sort_values(["exp", "order"])
        values = sub["diff"].values
        xs = np.arange(len(values)) + i * (len(values) + 1.5)
        colors = [LIB_COLOR[lib] if v > 0 else MUTED for v in values]
        ax.bar(xs, values, width=0.72, color=colors, linewidth=0, zorder=2)
        wins = int((values > 0).sum())
        ax.annotate(f"{LIB_LABEL[lib]}\nic_blend лучше {wins} из {len(values)}",
                    xy=(xs.mean(), -0.16), xycoords=("data", "axes fraction"),
                    ha="center", va="top", fontsize=10, color=INK,
                    annotation_clip=False)
        # Разделитель прогонов внутри набора: левая половина — 909, правая — 910.
        ax.axvline(xs[len(xs) // 2] - 0.5, color=GRID, linewidth=1.0, zorder=1)
        ticks.extend(xs)
        labels.extend("расш" if r.geometry == "expanding" else r.geometry
                      for r in sub.itertuples())
    ax.axhline(0.0, color=INK, linewidth=1.0, zorder=3)
    ax.set_xticks(ticks)
    ax.set_xticklabels(labels, fontsize=7.5, color=MUTED)
    ax.set_title("Парная разница комбайнеров: ic_blend минус equal_rank в той же ячейке",
                 color=INK, fontsize=13, pad=26, loc="left")
    ax.set_ylabel("разница Sharpe", color=MUTED, fontsize=10)
    ax.set_xlabel("прогон и длина обучающего окна (exp — расширяющееся)",
                  color=MUTED, fontsize=9)
    fig.tight_layout()
    fig.savefig(dst, dpi=150, facecolor=SURFACE)
    plt.close(fig)


def plot_by_train_bars(df: pd.DataFrame, dst: Path) -> None:
    """Чувствительность к длине обучающего окна, по одной панели на прогон."""
    fig, axes = plt.subplots(1, len(EXPS), figsize=(12, 5.2), facecolor=SURFACE,
                             sharey=True)
    holes = df[df["scheme"] == "holes"]
    for ax, exp in zip(axes, EXPS):
        _style(ax)
        for lib in LIBS:
            for arm in ARMS:
                sub = (holes[(holes["exp"] == exp) & (holes["library"] == lib)
                             & (holes["arm"] == arm)]
                       .sort_values("train_bars"))
                ax.plot(sub["train_bars"], sub["sharpe"], color=LIB_COLOR[lib],
                        linestyle=ARM_STYLE[arm], marker=ARM_MARKER[arm],
                        markersize=5, linewidth=1.8,
                        label=f"{LIB_LABEL[lib]} · {arm}" if exp == EXPS[0] else None)
        ax.axhline(0.0, color=MUTED, linewidth=1.0, zorder=1)
        ax.set_title(f"exp_{exp}", color=INK, fontsize=11, loc="left")
        ax.set_xticks(TRAIN_BARS)
        ax.set_xlabel("длина обучающего окна, баров", color=MUTED, fontsize=10)
    axes[0].set_ylabel("Sharpe, склейка 445 баров", color=MUTED, fontsize=10)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, frameon=False, fontsize=9, labelcolor=INK,
               ncol=3, loc="lower center", bbox_to_anchor=(0.5, -0.02))
    fig.suptitle("Знак результата меняется вместе с длиной обучающего окна",
                 color=INK, fontsize=13, x=0.01, ha="left")
    fig.tight_layout(rect=(0, 0.08, 1, 0.96))
    fig.savefig(dst, dpi=150, facecolor=SURFACE)
    plt.close(fig)


def glued_curve(cell: Path, arm: str) -> pd.Series:
    """Капитал по девяти дырам подряд, старт 1.0.

    Каждый сегмент посчитан своей книгой и стартует с 1.0, поэтому склейка идёт по
    доходностям `net`, а не по уровням `equity`. Индекс сбрасывается в порядковый номер
    бара: между дырами лежат годы, и календарная ось растянула бы разрывы на весь график.
    """
    parts = []
    for path in sorted(cell.glob(f"daily_{arm}_*.csv")):
        net = pd.read_csv(path)["net"].astype(float).fillna(0.0)
        parts.append(net)
    if not parts:
        raise SystemExit(f"нет посуточных рядов {arm} в {cell}")
    net = pd.concat(parts, ignore_index=True)
    return (1.0 + net).cumprod()


def hole_bounds(cell: Path, arm: str = ARMS[0]) -> list[int]:
    """Номера баров, на которых кончается очередная дыра."""
    edges, total = [], 0
    for path in sorted(cell.glob(f"daily_{arm}_*.csv")):
        total += len(pd.read_csv(path))
        edges.append(total)
    return edges[:-1]


def plot_pnl_drawdown(dst: Path, *, geometry: str = "holes_tb200") -> None:
    """Капитал и просадка по склейке дыр: три набора допуска против двух комбайнеров."""
    fig, axes = plt.subplots(2, len(EXPS), figsize=(13, 8), facecolor=SURFACE,
                            sharex="col", sharey="row",
                            gridspec_kw={"height_ratios": (2, 1)})
    for col, exp in enumerate(EXPS):
        ax_eq, ax_dd = axes[0][col], axes[1][col]
        _style(ax_eq)
        _style(ax_dd)
        # Границы дыр: между соседними барами склейки лежат месяцы или годы, и без
        # разметки скачок на стыке читается как внутридневное движение.
        first = EXPERIMENTS / f"exp_{exp}" / "cutout_wf" / f"grid_{LIBS[0]}_{geometry}"
        if first.is_dir():
            for edge in hole_bounds(first):
                for ax in (ax_eq, ax_dd):
                    ax.axvline(edge, color=GRID, linewidth=1.0, zorder=0)
        for lib in LIBS:
            cell = EXPERIMENTS / f"exp_{exp}" / "cutout_wf" / f"grid_{lib}_{geometry}"
            if not cell.is_dir():
                continue
            for arm in ARMS:
                eq = glued_curve(cell, arm)
                label = f"{LIB_LABEL[lib]} · {arm}" if col == 0 else None
                ax_eq.plot(eq.index, eq.values, color=LIB_COLOR[lib],
                           linestyle=ARM_STYLE[arm], linewidth=1.9, label=label)
                dd = eq / eq.cummax() - 1.0
                ax_dd.plot(dd.index, dd.values, color=LIB_COLOR[lib],
                           linestyle=ARM_STYLE[arm], linewidth=1.5)
        ax_eq.axhline(1.0, color=GRID, linewidth=1.0, zorder=0)
        ax_dd.axhline(0.0, color=GRID, linewidth=1.0, zorder=0)
        ax_eq.set_title(f"exp_{exp}", color=INK, fontsize=11, loc="left")
        ax_dd.set_xlabel("бар склейки девяти дыр", color=MUTED, fontsize=10)
    axes[0][0].set_ylabel("капитал, кратно старту", color=MUTED, fontsize=10)
    axes[1][0].set_ylabel("просадка", color=MUTED, fontsize=10)
    axes[1][0].yaxis.set_major_formatter(
        matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:.0%}"))
    handles, labels = axes[0][0].get_legend_handles_labels()
    fig.legend(handles, labels, frameon=False, fontsize=9, labelcolor=INK,
               ncol=3, loc="lower center", bbox_to_anchor=(0.5, -0.01))
    fig.suptitle(f"Капитал и просадка на девяти дырах, обучающее окно {geometry}"
                 " · комиссия 3 бп за сторону",
                 color=INK, fontsize=13, x=0.01, ha="left")
    fig.tight_layout(rect=(0, 0.06, 1, 0.96))
    fig.savefig(dst, dpi=150, facecolor=SURFACE)
    plt.close(fig)


def main() -> None:
    df = load()
    DST.mkdir(parents=True, exist_ok=True)
    df.to_csv(DST / "grid2_glued.csv", index=False)

    plot_by_library(df, DST / "grid2_by_library.png")
    plot_paired_diff(df, DST / "grid2_paired_diff.png")
    plot_by_train_bars(df, DST / "grid2_by_train_bars.png")
    plot_pnl_drawdown(DST / "grid2_pnl_drawdown.png")

    cells = len(df) // len(ARMS)
    print(f"ячеек {cells}, строк {len(df)} -> {DST}")
    summary = (df.groupby(["library", "arm"])["sharpe"]
               .agg(["median", "mean", lambda s: int((s > 0).sum()), "count"]))
    summary.columns = ["медиана", "среднее", "положительных", "ячеек"]
    print(summary.to_string())


if __name__ == "__main__":
    main()
