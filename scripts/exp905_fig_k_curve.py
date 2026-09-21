#!/usr/bin/env python
"""exp_905: кривая книги по размеру набора. Читает k_curve.csv, ничего не считает."""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "experiments" / "exp_905" / "selectors" / "k_curve"

STYLE = {
    "cluster_rep": ("#c1472b", "s", "кластеры, лучший в кластере"),
    "forward_ic": ("#1b5e9c", "o", "жадный по IC"),
    "greedy_decorr": ("#3f7d3a", "^", "жадный с порогом корреляции"),
    "greedy_concentrate": ("#8a6d3b", "v", "жадный на концентрацию"),
}
ARMS = {"equal_rank": "equal_rank", "ic_blend": "ic_blend"}
METRICS = {"net_pnl": ("доходность на девяти окнах, %", 100.0),
           "sharpe": ("Sharpe на девяти окнах", 1.0)}


def main() -> int:
    d = pd.read_csv(OUT / "k_curve.csv")
    fig, axes = plt.subplots(2, 2, figsize=(13, 9), sharex=True)

    for col, arm in enumerate(ARMS):
        for row, (met, (ylab, scale)) in enumerate(METRICS.items()):
            ax = axes[row][col]
            a = d[d["arm"] == arm]
            full = a[a["K"] == a["K"].max()][met].iloc[0] * scale
            ax.axhline(full, color="#444444", ls=":", lw=1.6,
                       label=f"вся библиотека, 131 фактор ({full:.2f})")
            ax.axhline(0, color="#bbbbbb", lw=0.8, zorder=0)
            for rule, (color, marker, lab) in STYLE.items():
                s = a[a["rule"] == rule].sort_values("K")
                ax.plot(s["K"], s[met] * scale, marker=marker, color=color,
                        label=lab, lw=1.8, ms=5)
            ax.set_xscale("log")
            ax.set_xticks(sorted(d["K"].unique()))
            ax.get_xaxis().set_major_formatter(mticker.ScalarFormatter())
            ax.set_ylabel(ylab)
            ax.grid(alpha=0.25)
            if row == 0:
                ax.set_title(f"метод {ARMS[arm]}", fontsize=11)
            if row == 1:
                ax.set_xlabel("размер набора K")
            ax.legend(fontsize=7.5, loc="lower right" if row else "best")

    fig.suptitle("exp_905: книга B2, три имени на ногу, две замены, 3 бп. "
                 "Walk-forward по девяти вырезанным окнам, 442 дня", fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    for ext in ("png", "pdf"):
        p = OUT / f"fig_k_curve.{ext}"
        fig.savefig(p, dpi=160 if ext == "png" else None, bbox_inches="tight")
        print(f"wrote {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
