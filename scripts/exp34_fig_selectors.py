#!/usr/bin/env python
"""exp34: два графика по стадии A — качество и разнообразие четырёх селекторов.

Читает `experiments/exp34_diversity_selection/stage_a/set_structure.csv` и лог
пересборки. Ничего не считает заново, только рисует.

Запуск:
    .venv/bin/python scripts/exp34_fig_selectors.py
"""
from __future__ import annotations

import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "experiments" / "exp34_diversity_selection"
STRUCT = OUT / "stage_a" / "set_structure.csv"
LOG = ROOT / "experiments" / "logs" / "exp34_rebuild_2026-09-16.log"

STYLE = {
    "forward_ic": ("#1b5e9c", "o", "жадный по IC"),
    "cluster_rep": ("#c1472b", "s", "кластеры, лучший в кластере"),
    "greedy_decorr": ("#3f7d3a", "^", "жадный с порогом корреляции"),
    "greedy_concentrate": ("#8a6d3b", "v", "жадный на концентрацию"),
}


def greedy_curve() -> pd.DataFrame:
    """Траектория RankIC(FIT) жадного прохода из лога пересборки."""
    if not LOG.exists():
        return pd.DataFrame(columns=["K", "rankic"])
    rows = re.findall(r"forward_ic:\s+(\d+)/\d+, RankIC\(FIT\) ([0-9.]+)", LOG.read_text())
    return pd.DataFrame({"K": [int(a) for a, _ in rows],
                         "rankic": [float(b) for _, b in rows]})


def main() -> int:
    d = pd.read_csv(STRUCT)
    rnd_ic = d.groupby("K")["random_fit_rankic_mean"].first().sort_index()
    rnd_er = d.groupby("K")["random_eff_rank_mean"].first().sort_index()

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.2))

    # --- слева: качество ---------------------------------------------------
    curve = greedy_curve()
    if not curve.empty:
        ax1.plot(curve["K"], curve["rankic"], color=STYLE["forward_ic"][0],
                 lw=1.0, alpha=0.35, zorder=1)
    for rule, (color, marker, label) in STYLE.items():
        s = d[d["rule"] == rule].sort_values("K")
        ax1.plot(s["K"], s["fit_mean_rankic"], marker=marker, color=color,
                 label=label, lw=1.8, ms=5, zorder=3)
    ax1.plot(rnd_ic.index, rnd_ic.values, ls="--", color="#666666", lw=1.6,
             marker="x", ms=5, label="случайный набор", zorder=2)
    ax1.set_xscale("log")
    ax1.set_xticks([5, 15, 30, 50, 100, 173, 260])
    ax1.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
    ax1.set_xlabel("размер набора K")
    ax1.set_ylabel("средний RankIC на FIT")
    ax1.set_title("Качество: жадный по IC выигрывает на всех K", fontsize=11)
    ax1.grid(alpha=0.25)
    ax1.legend(fontsize=8, loc="lower left")

    # --- справа: разнообразие ---------------------------------------------
    for rule, (color, marker, label) in STYLE.items():
        s = d[d["rule"] == rule].sort_values("K")
        ax2.plot(s["K"], s["effective_rank"], marker=marker, color=color,
                 label=label, lw=1.8, ms=5, zorder=3)
    ax2.plot(rnd_er.index, rnd_er.values, ls="--", color="#666666", lw=1.6,
             marker="x", ms=5, label="случайный набор", zorder=2)
    ax2.set_xscale("log")
    ax2.set_xticks([5, 15, 30, 50, 100, 173, 260])
    ax2.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
    ax2.set_xlabel("размер набора K")
    ax2.set_ylabel("effective rank (число независимых направлений)")
    ax2.set_title("Разнообразие: кластеры дают его, жадный по корреляции — нет",
                  fontsize=11)
    ax2.grid(alpha=0.25)
    ax2.legend(fontsize=8, loc="upper left")

    fig.suptitle("exp34: отбор на разнообразие против отбора по качеству, "
                 "библиотека exp_22 (347 факторов), FIT 2013–2021",
                 fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, 0.94))

    for ext in ("png", "pdf"):
        path = OUT / f"fig_selectors_quality_diversity.{ext}"
        fig.savefig(path, dpi=160 if ext == "png" else None, bbox_inches="tight")
        print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
