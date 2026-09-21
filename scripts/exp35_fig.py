#!/usr/bin/env python
"""exp35 — картинка: метрика против размера набора K, все армы на одной оси.

Сетка K одна для всех: 347, 260, 173, 100, 50, 30, 15, 5, 1 (позиции равномерные,
не в масштабе — иначе левый край сжимается в точку).

Серая полоса — случайные наборы `equal_rank` (499 на каждое K, из atoms.csv):
медиана и коридор от 5-го до 95-го перцентиля. Это база сравнения: линия арма
внутри полосы означает, что арм не отличим от случайного набора той же мощности.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "experiments" / "exp35_holdout_k"
K_GRID = [347, 260, 173, 100, 50, 30, 15, 5, 1]
METRICS = {"mean_rankic": ("средний дневной RankIC", True),
           "sharpe": ("Sharpe книги B2", False),
           "net_pnl": ("net PnL книги B2", False)}
# три арма без многомерного обучения и семь обучаемых — разный вес линии
PLAIN = {"equal_rank", "ic_blend"}


def _band(metric):
    """Коридор случайных наборов equal_rank; есть только для mean_rankic."""
    path = OUT / "atoms.csv"
    if metric != "mean_rankic" or not path.is_file():
        return None
    d = pd.read_csv(path)
    rows = {}
    for K in K_GRID:
        if K == 347:
            v = d[d.rule == "full"].mean_rankic.values
        elif K == 1:
            v = d[d.rule == "single"].mean_rankic.values
        else:
            v = d[(d.rule == "random") & (d.K == K)].mean_rankic.values
        if len(v) < 2:
            continue
        v = np.sort(v)
        rows[K] = (np.median(v), v[int(.05 * len(v))], v[int(.95 * len(v))])
    return rows


def draw(metric: str, dst: Path) -> None:
    label, primary = METRICS[metric]
    d = pd.read_csv(OUT / "arms_icir.csv")
    piv = d.pivot_table(index="arm", columns="K", values=metric, dropna=False)
    xs = np.arange(len(K_GRID))

    fig, ax = plt.subplots(figsize=(12.4, 6.2), dpi=150)
    band = _band(metric)
    if band:
        bk = [k for k in K_GRID if k in band]
        bx = [K_GRID.index(k) for k in bk]
        ax.fill_between(bx, [band[k][1] for k in bk], [band[k][2] for k in bk],
                        color="0.75", alpha=.35, lw=0, zorder=1,
                        label="случайные наборы, коридор 5–95 %")
        ax.plot(bx, [band[k][0] for k in bk], color="0.45", lw=1.4, ls=(0, (4, 2)),
                zorder=2, label="случайный набор, медиана")

    cmap = plt.get_cmap("tab10")
    for i, arm in enumerate(sorted(piv.index)):
        y = [piv.loc[arm, k] if k in piv.columns else np.nan for k in K_GRID]
        y = np.array(y, dtype=float)
        ok = np.isfinite(y)
        style = dict(lw=2.6, zorder=5) if arm in PLAIN else dict(lw=1.5, zorder=4)
        ax.plot(xs[ok], y[ok], marker="o", ms=4.5, color=cmap(i % 10), label=arm, **style)

    ax.set_xticks(xs)
    ax.set_xticklabels([str(k) for k in K_GRID])
    ax.set_xlabel("размер набора K  (позиции равномерные, не в масштабе)", labelpad=9)
    ax.set_ylabel(label, labelpad=9)
    ax.set_title(f"{label} против размера набора\n"
                 f"отбор по ICIR на 2014–2022, замер на 2025-01-03…2026-07-29, 398 баров",
                 fontsize=12.5, loc="left", pad=14)
    if not primary:
        ax.text(.5, -.135, "контрольная величина: на 398 барах SE Шарпа ≈ 1.4–1.7, "
                          "различать книги по ней нельзя (П-17)",
                transform=ax.transAxes, ha="center", fontsize=8.5, color="0.35")
    ax.axhline(0, color="0.2", lw=.8, zorder=3)
    ax.grid(axis="y", color="0.88", lw=.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    h, l = ax.get_legend_handles_labels()
    ax.legend(h, l, fontsize=9.5, frameon=False, loc="upper left",
              bbox_to_anchor=(1.015, 1.0), handlelength=1.8)
    fig.tight_layout()
    fig.savefig(dst, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"{dst.relative_to(ROOT)}")


if __name__ == "__main__":
    want = sys.argv[1:] or list(METRICS)
    for m in want:
        draw(m, OUT / f"fig_{m}.png")
