#!/usr/bin/env python
"""Капитал и просадка на склеенных вырезанных окнах, контур B.

Девять окон идут подряд одним путём: доходность следующего окна продолжает капитал
предыдущего. Календарного времени между окнами нет, поэтому ось это номер бара, а
вертикальные линии отмечают границы окон.

Ряды считает cutout_wf_rankers.py (схема holes), здесь только отрисовка.

Запуск:
    .venv/bin/python scripts/fig_glued_holes.py
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "experiments" / "exp_905" / "cutout_wf_ensemble"
OUT = ROOT / "experiments" / "exp_905" / "selectors" / "slides"
RATIO = 1700 / 654
ARMS = {"equal_rank": ("#c1472b", "equal_rank"), "ic_blend": ("#1b5e9c", "ic_blend")}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=str(SRC))
    ap.add_argument("--out", default="fig_glued_holes_wide")
    args = ap.parse_args()
    src = Path(args.dir)
    plan = json.loads((src / "metrics.json").read_text())["plan"]
    wins = [(pd.Timestamp(a), pd.Timestamp(b)) for a, b in plan["windows"]]

    fig, (a1, a2) = plt.subplots(2, 1, figsize=(17, 17 / RATIO), sharex=True,
                                 gridspec_kw={"height_ratios": [2, 1]})
    edges, labels = [], []
    for arm, (color, lab) in ARMS.items():
        p = src / f"glued_{arm}.csv"
        if not p.is_file():
            print(f"нет ряда {p.name}")
            continue
        d = pd.read_csv(p, parse_dates=["begin"])
        eq = d["equity"].to_numpy()
        x = range(len(eq))
        dd = (d["equity"] / d["equity"].cummax() - 1.0) * 100
        a1.plot(x, eq, color=color, lw=1.6, label=f"{lab}: {(eq[-1]-1)*100:+.1f}%")
        a2.plot(x, dd, color=color, lw=1.2)
        if not edges:
            begin = d["begin"]
            for lo, hi in wins:
                i = int((begin >= lo).idxmax())
                edges.append(i)
                labels.append(f"{lo:%m.%Y}")

    for i in edges[1:]:
        for ax in (a1, a2):
            ax.axvline(i, color="#8C939C", lw=0.8, ls=":")
    a1.axhline(1.0, color="#bbbbbb", lw=0.8)
    a1.set_ylabel("капитал")
    a1.legend(fontsize=12, loc="upper left")
    a1.set_title("девять вырезанных окон подряд, 442 бара, библиотека 131 фактор",
                 fontsize=13)
    a2.set_ylabel("просадка, %")
    a2.set_xlabel("окна идут подряд, календарного разрыва между ними нет")
    a2.set_xticks(edges)
    a2.set_xticklabels(labels, fontsize=11)
    for ax in (a1, a2):
        ax.grid(alpha=0.25)
        ax.tick_params(labelsize=11)
        ax.yaxis.label.set_size(12)
        ax.xaxis.label.set_size(12)
    fig.tight_layout()
    OUT.mkdir(parents=True, exist_ok=True)
    for ext in ("png", "pdf"):
        p = OUT / f"{args.out}.{ext}"
        fig.savefig(p, dpi=170 if ext == "png" else None)
        print(f"wrote {p.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
