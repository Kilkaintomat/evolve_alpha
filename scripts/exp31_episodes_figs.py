#!/usr/bin/env python
"""Фигуры диагностики exp31_episodes (план docs/protocol/exp31_episodes_plan.md).

Читает только артефакты, записанные scripts/exp31_episodes.py:
  experiments/holdout26_combiners/exp31_episodes/<tag>/episodes_<variant>.csv
  experiments/holdout26_combiners/exp31_episodes/episodes_summary.csv
Пишет в .../exp31_episodes/figs/. Скрипт идемпотентный: при отсутствии входа
фигура пропускается с warnings.warn.

Запуск:
    .venv/bin/python scripts/exp31_episodes_figs.py --library-tag strong
"""
from __future__ import annotations

import argparse
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parents[1]
OUT_ROOT = ROOT / "experiments" / "holdout26_combiners" / "exp31_episodes"
FIGS = OUT_ROOT / "figs"

INK = "#20242B"
MUT = "#6A7280"
GRID = "#E3E6EA"
C_BLUE = "#2F6DA3"
C_RED = "#7A1F12"
C_GREEN = "#1E5631"
C_NAVY = "#1F3A6E"

plt.rcParams.update({
    "figure.dpi": 150, "savefig.bbox": "tight", "pdf.fonttype": 42,
    "font.family": "DejaVu Sans", "font.size": 9,
    "axes.titlesize": 9.5, "axes.labelsize": 8.8,
    "axes.edgecolor": MUT, "axes.linewidth": 0.7,
    "axes.spines.top": False, "axes.spines.right": False,
    "xtick.color": MUT, "ytick.color": MUT, "xtick.labelsize": 8,
    "ytick.labelsize": 8, "text.color": INK, "axes.labelcolor": INK,
    "grid.color": GRID, "grid.linewidth": 0.6,
})

ARM_TITLE = {
    "dual_catboost_yetirank_wf": "двухголовая dual_catboost_yetirank_wf",
    "catboost_yetirank_wf": "одноголовая catboost_yetirank_wf",
}
SPANS = (1, 7)


def _save(fig, name: str) -> None:
    FIGS.mkdir(parents=True, exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(FIGS / f"{name}.{ext}")
    plt.close(fig)
    print("wrote", name)


def _episodes(tag: str, arm: str, impl: str, span: int) -> pd.DataFrame | None:
    path = OUT_ROOT / tag / f"episodes_{arm}__{impl}_s{span:03d}.csv"
    if not path.is_file():
        warnings.warn(f"нет {path}")
        return None
    eps = pd.read_csv(path, parse_dates=["entry_date", "exit_date"])
    return eps[eps["bars_in_window"] > 0].copy()


# ---------------------------------------------------------------------------
# Фигура 1 (H1): распределение времени удержания, прибыльные против убыточных
# ---------------------------------------------------------------------------

def fig_hold_distribution(tag: str, arms: list[str], impls: list[str]) -> None:
    data: dict[tuple[str, str, int], pd.DataFrame] = {}
    for arm in arms:
        for impl in impls:
            for span in SPANS:
                eps = _episodes(tag, arm, impl, span)
                if eps is None:
                    return
                data[(arm, impl, span)] = eps

    fig, axes = plt.subplots(len(arms), len(impls),
                             figsize=(8.6, 3.1 * len(arms)), sharey=True)
    axes = np.atleast_2d(axes)
    for r, arm in enumerate(arms):
        for c, impl in enumerate(impls):
            ax = axes[r, c]
            series, colors, labels, positions = [], [], [], []
            for k, span in enumerate(SPANS):
                eps = data[(arm, impl, span)]
                for j, (flag, col) in enumerate(((True, C_BLUE), (False, C_RED))):
                    sub = eps[eps["is_win"] == flag]["bars_held"].to_numpy()
                    series.append(sub if len(sub) else np.array([np.nan]))
                    colors.append(col)
                    labels.append(f"{'приб.' if flag else 'убыт.'}\nn={len(sub)}")
                    positions.append(k * 2.6 + j * 0.9)
            bp = ax.boxplot(series, positions=positions, widths=0.72,
                            whis=(5, 95), showfliers=False, patch_artist=True,
                            medianprops={"color": INK, "lw": 1.4})
            for patch, col in zip(bp["boxes"], colors):
                patch.set_facecolor(col)
                patch.set_alpha(0.30)
                patch.set_edgecolor(col)
                patch.set_linewidth(1.0)
            for part in ("whiskers", "caps"):
                for ln in bp[part]:
                    ln.set_color(MUT)
                    ln.set_linewidth(0.8)
            for pos, ser in zip(positions, series):
                med = float(np.nanmedian(ser))
                ax.annotate(f"{med:g}", (pos, med), xytext=(0, 5),
                            textcoords="offset points", ha="center",
                            fontsize=7.2, color=INK)
            ax.set_yscale("log")
            ax.set_yticks([1, 2, 3, 5, 10, 20, 40])
            ax.set_yticklabels(["1", "2", "3", "5", "10", "20", "40"])
            ax.set_ylim(0.8, 60)
            ax.set_xticks(positions)
            ax.set_xticklabels(labels, fontsize=7)
            for k, span in enumerate(SPANS):
                ax.annotate("без сглаживания (span=1)" if span == 1
                            else "сглажено (span=7)",
                            (k * 2.6 + 0.45, 1.0), xycoords=("data", "axes fraction"),
                            xytext=(0, 6), textcoords="offset points",
                            ha="center", fontsize=7.6, color=MUT)
            ax.axvline(1.75, color=GRID, lw=1.0, zorder=0)
            ax.grid(axis="y", alpha=0.7)
            ax.set_axisbelow(True)
            if c == 0:
                ax.set_ylabel("баров в позиции")
            ax.set_title(f"{ARM_TITLE.get(arm, arm)} · {impl}", fontsize=8.6,
                         loc="left", pad=18)
    fig.suptitle("Время удержания эпизода: прибыльные против убыточных, "
                 "книга B2 k=3/drop=2, 2025-01…2026-07",
                 fontsize=9.5, y=1.005)
    fig.tight_layout()
    _save(fig, f"fig_hold_distribution_{tag}")


# ---------------------------------------------------------------------------
# Фигура 2: эпизоды на оси времени (частота смены состава глазами)
# ---------------------------------------------------------------------------

def fig_episodes_timeline(tag: str, arm: str, impl: str) -> None:
    frames = {}
    for span in SPANS:
        eps = _episodes(tag, arm, impl, span)
        if eps is None:
            return
        frames[span] = eps
    t0 = min(f["entry_date"].min() for f in frames.values())
    t0 = max(t0, pd.Timestamp("2025-01-01"))
    t1 = max(f["exit_date"].max() for f in frames.values())
    order = sorted(set().union(*(set(f["ticker"]) for f in frames.values())))

    fig, axes = plt.subplots(2, 1, figsize=(8.8, 10.4), sharex=True)
    for ax, span in zip(axes, SPANS):
        eps = frames[span]
        for tr in eps.itertuples():
            y = order.index(tr.ticker)
            a = max(tr.entry_date, t0)
            b = tr.exit_date if pd.notna(tr.exit_date) else t1
            col = C_BLUE if tr.side == "long" else C_RED
            ax.plot([a, b], [y, y], color=col, lw=2.6, solid_capstyle="butt",
                    alpha=0.85)
        ax.set_yticks(range(len(order)))
        ax.set_yticklabels(order, fontsize=5.4)
        ax.set_ylim(-0.9, len(order) - 0.1)
        ax.invert_yaxis()
        ax.set_xlim(t0, t1)
        ax.axvline(pd.Timestamp("2026-01-01"), color=MUT, lw=0.9, ls="--")
        ax.xaxis.set_major_locator(mdates.MonthLocator(interval=2))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
        ax.grid(axis="x", alpha=0.6)
        ax.set_axisbelow(True)
        med = float(eps["bars_held"].median())
        ax.set_title(f"span={span}" + (" (контроль, без сглаживания)" if span == 1
                                       else " (S*, сглажено)")
                     + f": {len(eps)} эпизодов, медиана удержания {med:g} бар, "
                       f"{eps['ticker'].nunique()} тикеров",
                     fontsize=8.6, loc="left", pad=6)
    axes[0].legend(handles=[Line2D([], [], color=C_BLUE, lw=3, label="длинная позиция"),
                            Line2D([], [], color=C_RED, lw=3, label="короткая позиция"),
                            Line2D([], [], color=MUT, lw=1, ls="--",
                                   label="граница 2025/2026")],
                   frameon=False, fontsize=8, ncol=3, loc="lower left",
                   bbox_to_anchor=(0.0, 1.05))
    axes[1].set_xlabel("год-месяц")
    fig.suptitle(f"Когда бумага была в книге: {ARM_TITLE.get(arm, arm)} · {impl}",
                 fontsize=9.5, y=0.997)
    fig.tight_layout(rect=(0, 0, 1, 0.985))
    _save(fig, f"fig_episodes_timeline_{tag}_{arm}__{impl}")


# ---------------------------------------------------------------------------
# Фигура 3 (H2): концентрация — уникальные тикеры и доля топ-3 в |PnL|
# ---------------------------------------------------------------------------

def fig_concentration(tag: str, arms: list[str], impls: list[str]) -> None:
    path = OUT_ROOT / "episodes_summary.csv"
    if not path.is_file():
        warnings.warn(f"нет {path}")
        return
    summ = pd.read_csv(path)
    summ = summ[(summ["library"] == tag) & (summ["year"] != "all")]
    keys = [(arm, impl) for arm in arms for impl in impls]
    labels = [f"{'dual' if arm.startswith('dual') else 'single'}\n{impl}"
              for arm, impl in keys]
    fig, axes = plt.subplots(1, 2, figsize=(8.8, 3.4))
    for ax, (col, title, fmt) in zip(
            axes,
            (("n_unique_tickers", "уникальных тикеров за год", "{:.0f}"),
             ("top3_abs_pnl_share", "доля топ-3 тикеров в суммарном |PnL|",
              "{:.0%}"))):
        width = 0.2
        xs = np.arange(len(keys))
        for k, (year, span) in enumerate([(y, s) for y in ("2025", "2026")
                                          for s in SPANS]):
            vals = []
            for arm, impl in keys:
                row = summ[(summ["arm"] == arm) & (summ["impl"] == impl)
                           & (summ["span"] == span) & (summ["year"] == year)]
                vals.append(float(row[col].iloc[0]) if len(row) else np.nan)
            col_ = (C_NAVY if year == "2025" else C_GREEN)
            ax.bar(xs + (k - 1.5) * width, vals, width * 0.92, color=col_,
                   alpha=1.0 if span == 1 else 0.42, zorder=3,
                   label=f"{year}, span={span}")
            for x, v in zip(xs + (k - 1.5) * width, vals):
                ax.annotate(fmt.format(v), (x, v), xytext=(0, 2),
                            textcoords="offset points", ha="center",
                            fontsize=6.2, color=INK)
        ax.set_xticks(xs)
        ax.set_xticklabels(labels, fontsize=7.4)
        ax.set_title(title, fontsize=8.8, loc="left")
        ax.grid(axis="y", alpha=0.7)
        ax.set_axisbelow(True)
    axes[1].set_ylim(0, 0.55)
    axes[0].legend(frameon=False, fontsize=7, ncol=2, loc="lower left",
                   bbox_to_anchor=(0.0, 1.06),
                   handles=[Patch(facecolor=C_NAVY, label="2025, span=1"),
                            Patch(facecolor=C_NAVY, alpha=0.42,
                                  label="2025, span=7"),
                            Patch(facecolor=C_GREEN, label="2026, span=1"),
                            Patch(facecolor=C_GREEN, alpha=0.42,
                                  label="2026, span=7")])
    fig.suptitle("H2: концентрация книги по именам до и после сглаживания",
                 fontsize=9.5, y=1.02)
    fig.tight_layout()
    _save(fig, f"fig_concentration_{tag}")


def main() -> int:
    ap = argparse.ArgumentParser(description="фигуры диагностики exp31_episodes")
    ap.add_argument("--library-tag", default="strong", choices=("base", "strong"))
    ap.add_argument("--arms", default="dual_catboost_yetirank_wf,catboost_yetirank_wf")
    ap.add_argument("--impls", default="ema_raw,ema_rank")
    ap.add_argument("--timeline-arm", default="dual_catboost_yetirank_wf")
    ap.add_argument("--timeline-impl", default="ema_raw")
    args = ap.parse_args()
    arms = [a for a in args.arms.split(",") if a]
    impls = [i for i in args.impls.split(",") if i]

    fig_hold_distribution(args.library_tag, arms, impls)
    fig_episodes_timeline(args.library_tag, args.timeline_arm, args.timeline_impl)
    fig_concentration(args.library_tag, arms, impls)
    print("фигуры:", FIGS)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
