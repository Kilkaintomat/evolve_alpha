"""Графики методов на вырезанных окнах: склеенный капитал и результат по дырам.

Читает выход cutout_wf_rankers.py (glued_<arm>.csv и metrics.json) и рисует две картинки:
кривую капитала по склейке дыр и столбики PnL с Sharpe по каждой дыре. Диагностика для
отчёта.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True, help="каталог cutout_wf/<scheme>")
    ap.add_argument("--arm", default="equal_rank")
    ap.add_argument("--label", default="")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    d = Path(args.dir)
    out = Path(args.out) if args.out else d
    out.mkdir(parents=True, exist_ok=True)
    label = args.label or d.parent.parent.name

    m = json.loads((d / "metrics.json").read_text())
    res = m["results"][args.arm]
    glued = res["glued"]
    segs = res["segments"]

    df = pd.read_csv(d / f"glued_{args.arm}.csv")
    df.columns = ["date", "equity", "ret"][: len(df.columns)]
    df["date"] = pd.to_datetime(df["date"])

    # 1. Кривая капитала по склейке: ось — порядковый бар, подписи — годы дыр.
    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.plot(range(len(df)), df["equity"], lw=1.6)
    ax.axhline(1.0, color="grey", lw=0.8, ls="--")
    bound = 0
    for w in segs:
        bound += segs[w]["n_days"]
        ax.axvline(bound, color="grey", lw=0.6, alpha=0.5)
    ax.set_title(f"{label}: {args.arm}, склейка {len(df)} баров дыр — "
                 f"PnL {glued['net_pnl']:+.1%}, Sharpe {glued['sharpe']:+.2f}, "
                 f"просадка {glued['max_drawdown']:.1%}")
    ax.set_xlabel("бар внутри склейки дыр (вертикали — границы дыр)")
    ax.set_ylabel("капитал")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out / f"wf_{args.arm}_glued.png", dpi=130)
    plt.close(fig)

    # 2. По дырам: PnL столбиками, Sharpe точками на второй оси.
    names = [w[:4] for w in segs]                       # год начала дыры
    pnl = [segs[w]["net_pnl"] for w in segs]
    shp = [segs[w]["sharpe"] for w in segs]
    fig, ax = plt.subplots(figsize=(10, 4.5))
    colors = ["tab:green" if p >= 0 else "tab:red" for p in pnl]
    ax.bar(range(len(pnl)), [p * 100 for p in pnl], color=colors, alpha=0.75)
    ax.set_xticks(range(len(pnl)))
    ax.set_xticklabels(names)
    ax.axhline(0, color="black", lw=0.8)
    ax.set_ylabel("PnL дыры, %")
    ax.set_xlabel("год дыры")
    ax2 = ax.twinx()
    ax2.plot(range(len(shp)), shp, "o--", color="tab:blue", lw=1.2, ms=5)
    ax2.set_ylabel("Sharpe (точки)")
    ax.set_title(f"{label}: {args.arm} по дырам — {sum(1 for p in pnl if p > 0)} из "
                 f"{len(pnl)} в плюсе")
    ax.grid(alpha=0.3, axis="y")
    fig.tight_layout()
    fig.savefig(out / f"wf_{args.arm}_by_hole.png", dpi=130)
    plt.close(fig)

    print(f"{label}/{args.arm}: {out}/wf_{args.arm}_glued.png, "
          f"{out}/wf_{args.arm}_by_hole.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
