#!/usr/bin/env python
"""exp_905: график селекторов — качество и разнообразие на вырезанных окнах.

Читает experiments/exp_905/selectors/set_structure_holes.csv. Ничего не считает.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "experiments" / "exp_905" / "selectors"

STYLE = {
    "cluster_rep": ("#c1472b", "s", "кластеры, лучший в кластере"),
    "forward_ic": ("#1b5e9c", "o", "жадный по IC"),
    "greedy_decorr": ("#3f7d3a", "^", "жадный с порогом корреляции"),
    "greedy_concentrate": ("#8a6d3b", "v", "жадный на концентрацию"),
}


def panel(ax, d, col, p95col, title, ylab):
    r = d[d["rule"] == "random"].sort_values("K")
    ax.fill_between(r["K"], r[col], r[p95col], color="#999999", alpha=0.18,
                    label="случайный набор, до 95-го процентиля", zorder=1)
    ax.plot(r["K"], r[col], ls="--", color="#666666", lw=1.6, marker="x", ms=5,
            label="случайный набор, среднее", zorder=2)
    for rule, (color, marker, lab) in STYLE.items():
        s = d[d["rule"] == rule].sort_values("K")
        ax.plot(s["K"], s[col], marker=marker, color=color, label=lab, lw=1.8, ms=5, zorder=3)
    ax.set_xscale("log")
    ax.set_xticks(sorted(d["K"].unique()))
    ax.get_xaxis().set_major_formatter(mticker.ScalarFormatter())
    ax.set_xlabel("размер набора K")
    ax.set_ylabel(ylab)
    ax.set_title(title, fontsize=11)
    ax.grid(alpha=0.25)


def main() -> int:
    d = pd.read_csv(OUT / "set_structure_holes.csv")
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 5.2))
    panel(a1, d, "rankic_hole", "rankic_hole_p95",
          "Качество: кластеры выигрывают, жадный по IC не переносится",
          "средний RankIC на вырезанных окнах")
    panel(a2, d, "effective_rank", "effective_rank_p95",
          "Разнообразие: кластеры выше случайного на всех K",
          "effective rank на вырезанных окнах")
    a1.legend(fontsize=8, loc="lower center")
    a2.legend(fontsize=8, loc="upper left")
    fig.suptitle("exp_905: отбор на видимых барах, оценка на девяти вырезанных окнах "
                 "(библиотека 131 фактор)", fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    for ext in ("png", "pdf"):
        p = OUT / f"fig_selectors_holes.{ext}"
        fig.savefig(p, dpi=160 if ext == "png" else None, bbox_inches="tight")
        print(f"wrote {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
