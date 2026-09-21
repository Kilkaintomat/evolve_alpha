"""График окна кампании 2023-2024: капитал и просадка по каждому методу и фолду.

Читает campaign_test_<arm>.csv из выхода cutout_wf_rankers.py --campaign-test.
Ось — календарные даты: окно сплошное, в отличие от склейки вырезанных окон.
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


def metrics(ret: pd.Series) -> dict:
    r = ret.dropna().astype(float)
    equity = (1.0 + r).cumprod()
    dd = equity / equity.cummax() - 1.0
    sd = float(r.std(ddof=1))
    down = r[r < 0]
    dsd = float(np.sqrt((down ** 2).mean())) if len(down) else float("nan")
    total = float(equity.iloc[-1] - 1.0)
    years = len(r) / ANNUAL_BARS
    cagr = float((1.0 + total) ** (1.0 / years) - 1.0) if years > 0 and total > -1 else float("nan")
    mdd = float(dd.min())
    return {"bars": len(r), "net_pnl": total, "cagr": cagr,
            "sharpe": float(r.mean() / sd * np.sqrt(ANNUAL_BARS)) if sd > 1e-12 else float("nan"),
            "sortino": float(r.mean() / dsd * np.sqrt(ANNUAL_BARS)) if dsd > 1e-12 else float("nan"),
            "calmar": float(cagr / abs(mdd)) if mdd < -1e-12 else float("nan"),
            "mdd": mdd, "equity": equity, "dd": dd}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", action="append", required=True)
    ap.add_argument("--arms", default="equal_rank,ic_blend")
    ap.add_argument("--root", default="experiments")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 7), sharex=True,
                                   gridspec_kw={"height_ratios": [2, 1]})

    for exp in args.exp:
        d = Path(args.root) / f"exp_{exp}" / "cutout_wf_ctest"
        n_lib = len(json.loads((Path(args.root) / f"exp_{exp}" /
                                "stage2_report_ensemble.json").read_text())["admitted"]) \
            if (Path(args.root) / f"exp_{exp}" / "stage2_report_ensemble.json").exists() else 0
        for arm in args.arms.split(","):
            f = d / f"campaign_test_{arm}.csv"
            if not f.is_file():
                continue
            df = pd.read_csv(f, parse_dates=["begin"]).set_index("begin")
            m = metrics(df["net"])
            label = f"exp_{exp} {arm}" + (f" ({n_lib})" if n_lib else "")
            rows.append({"прогон": label, **{k: v for k, v in m.items()
                                             if k not in ("equity", "dd")}})
            ax1.plot(m["equity"].index, m["equity"], lw=1.5,
                     label=f"{label}: {m['net_pnl']:+.1%}, Sharpe {m['sharpe']:.2f}")
            ax2.plot(m["dd"].index, m["dd"] * 100, lw=1.0)
            ax2.fill_between(m["dd"].index, m["dd"] * 100, 0, alpha=0.2)

    ax1.axhline(1.0, color="grey", lw=0.8, ls="--")
    ax1.set_ylabel("капитал")
    ax1.set_title("Окно 2023–2024: капитал и просадка, книга B2 top_k=3 / n_drop=2")
    ax1.legend(fontsize=9)
    ax1.grid(alpha=0.3)
    ax2.set_ylabel("просадка, %")
    ax2.grid(alpha=0.3)
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(out / "campaign_test_2023_2024.png", dpi=130)
    plt.close(fig)

    print("| прогон | дней | net PnL | CAGR | Sharpe | Sortino | Calmar | MDD |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|")
    for r in rows:
        print(f"| {r['прогон']} | {r['bars']} | {r['net_pnl']:+.2%} | {r['cagr']:+.2%} | "
              f"{r['sharpe']:+.2f} | {r['sortino']:+.2f} | {r['calmar']:+.2f} | {r['mdd']:.2%} |")
    pd.DataFrame(rows).to_csv(out / "campaign_test_metrics.csv", index=False)
    print(f"\nграфик: {out}/campaign_test_2023_2024.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
