"""Сводка по методам на вырезанных окнах: капитал, просадка, полный набор метрик.

Читает glued_<arm>.csv и metrics.json из выхода cutout_wf_rankers.py. Рисует две панели
(капитал и подводная кривая просадки) и печатает таблицу net PnL / CAGR / Sharpe / Sortino /
Calmar / MDD. CAGR и Sortino в metrics.json не пишутся, здесь они считаются из дневного ряда.

Оговорка про CAGR: бары дыр склеены, календарного года между ними нет. Годовая ставка
считается по числу торговых баров (ANNUAL_BARS), то есть это «сколько получилось бы, если
такой режим длился год», а не реализованная годовая доходность.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ANNUAL_BARS = 252.0


def series_metrics(ret: pd.Series) -> dict:
    r = ret.dropna().astype(float)
    n = len(r)
    equity = (1.0 + r).cumprod()
    total = float(equity.iloc[-1] - 1.0) if n else float("nan")
    years = n / ANNUAL_BARS
    cagr = float((1.0 + total) ** (1.0 / years) - 1.0) if years > 0 and total > -1 else float("nan")
    sd = float(r.std(ddof=1))
    sharpe = float(r.mean() / sd * np.sqrt(ANNUAL_BARS)) if sd > 1e-12 else float("nan")
    downside = r[r < 0]
    dsd = float(np.sqrt((downside ** 2).mean())) if len(downside) else float("nan")
    sortino = float(r.mean() / dsd * np.sqrt(ANNUAL_BARS)) if dsd and dsd > 1e-12 else float("nan")
    dd = equity / equity.cummax() - 1.0
    mdd = float(dd.min())
    calmar = float(cagr / abs(mdd)) if mdd < -1e-12 else float("nan")
    return {"bars": n, "net_pnl": total, "cagr": cagr, "sharpe": sharpe,
            "sortino": sortino, "calmar": calmar, "mdd": mdd,
            "equity": equity, "dd": dd}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", action="append", required=True, help="каталог выхода rankers")
    ap.add_argument("--label", action="append", default=[])
    ap.add_argument("--arm", default="equal_rank")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 7), sharex=True,
                                   gridspec_kw={"height_ratios": [2, 1]})

    for i, dpath in enumerate(args.dir):
        d = Path(dpath)
        label = args.label[i] if i < len(args.label) else d.parent.name
        df = pd.read_csv(d / f"glued_{args.arm}.csv")
        df.columns = ["date", "equity", "ret"][: len(df.columns)]
        m = series_metrics(df["ret"])
        rows.append({"прогон": label, **{k: v for k, v in m.items()
                                         if k not in ("equity", "dd")}})
        x = range(len(df))
        ax1.plot(x, m["equity"], lw=1.6, label=f"{label}: {m['net_pnl']:+.1%}")
        ax2.fill_between(x, m["dd"] * 100, 0, alpha=0.35)
        ax2.plot(x, m["dd"] * 100, lw=1.0)

        seg = json.loads((d / "metrics.json").read_text())["results"][args.arm]["segments"]
        bound = 0
        for w in seg:
            bound += seg[w]["n_days"]
            ax1.axvline(bound, color="grey", lw=0.5, alpha=0.4)

    ax1.axhline(1.0, color="grey", lw=0.8, ls="--")
    ax1.set_ylabel("капитал")
    ax1.set_title(f"{args.arm} на барах дыр: капитал и просадка "
                  f"(вертикали — границы дыр)")
    ax1.legend()
    ax1.grid(alpha=0.3)
    ax2.set_ylabel("просадка, %")
    ax2.set_xlabel("бар внутри склейки дыр")
    ax2.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out / f"wf_{args.arm}_equity_dd.png", dpi=130)
    plt.close(fig)

    t = pd.DataFrame(rows)
    print(f"\n{args.arm}, книга B2 top_k=3 / n_drop=2, комиссия 3 бп\n")
    print("| прогон | баров | net PnL | CAGR | Sharpe | Sortino | Calmar | MDD |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|")
    for _, r in t.iterrows():
        print(f"| {r['прогон']} | {int(r['bars'])} | {r['net_pnl']:+.2%} | {r['cagr']:+.2%} | "
              f"{r['sharpe']:+.2f} | {r['sortino']:+.2f} | {r['calmar']:+.2f} | {r['mdd']:.2%} |")
    t.to_csv(out / f"wf_{args.arm}_metrics.csv", index=False)
    print(f"\nграфик: {out}/wf_{args.arm}_equity_dd.png")
    print(f"метрики: {out}/wf_{args.arm}_metrics.csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
