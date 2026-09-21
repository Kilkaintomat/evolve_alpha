#!/usr/bin/env python3
"""Таблица метрик по фолдам для выхода cutout_wf_rankers.py.

Одна строка на пару «метод × фолд»: девять вырезанных окон, склейка окон и, если тест
кампании считался, окно 2023-2024. Все величины берутся из дневных доходностей книги
(daily_*.csv, glued_*.csv, campaign_test_*.csv) по одним и тем же определениям, чтобы
строки таблицы были сравнимы между собой; бета читается из metrics.json, где её считал
симулятор.

CAGR на вырезанных окнах и на их склейке условный: календарного времени между окнами нет,
ставка приведена к году по числу торговых баров. На окне 2023-2024 он настоящий.

    PYTHONPATH=src .venv/bin/python scripts/cutout_fold_table.py \\
        --dir experiments/exp_905/cutout_wf_ensemble --out deliverables/cv_cutout_905
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

ANNUAL_BARS = 252.0


def metrics(ret: pd.Series) -> dict:
    """Метрики одного пути доходностей; определения те же, что в plot_campaign_test.py."""
    r = ret.dropna().astype(float)
    equity = (1.0 + r).cumprod()
    dd = equity / equity.cummax() - 1.0
    sd = float(r.std(ddof=1))
    down = r[r < 0]
    dsd = float(np.sqrt((down ** 2).mean())) if len(down) else float("nan")
    total = float(equity.iloc[-1] - 1.0)
    years = len(r) / ANNUAL_BARS
    cagr = float((1.0 + total) ** (1.0 / years) - 1.0) if years > 0 and total > -1 \
        else float("nan")
    mdd = float(dd.min())
    return {
        "дней": len(r),
        "net_pnl": total,
        "cagr": cagr,
        "sharpe": float(r.mean() / sd * np.sqrt(ANNUAL_BARS)) if sd > 1e-12 else float("nan"),
        "sortino": float(r.mean() / dsd * np.sqrt(ANNUAL_BARS)) if dsd > 1e-12 else float("nan"),
        "calmar": float(cagr / abs(mdd)) if mdd < -1e-12 else float("nan"),
        "mdd": mdd,
    }


def rows_for_arm(d: Path, arm: str, res: dict) -> list[dict]:
    out: list[dict] = []
    segments = res.get("segments") or {}
    for name in sorted(segments):
        f = d / f"daily_{arm}_{name}.csv"
        if not f.is_file():
            continue
        net = pd.read_csv(f, parse_dates=["begin"]).set_index("begin")["net"]
        out.append({"метод": arm, "фолд": name.replace("_", "…"),
                    **metrics(net), "бета": segments[name].get("realized_beta")})

    f = d / f"glued_{arm}.csv"
    if f.is_file():
        net = pd.read_csv(f, parse_dates=["begin"]).set_index("begin")["net"]
        # Бета склейки симулятором не считается: книга каждого окна своя. Средняя по
        # окнам, взвешенная числом баров, — сводка, а не оценка регрессии.
        betas = [(s.get("realized_beta"), s.get("n_days")) for s in segments.values()]
        betas = [(b, n) for b, n in betas if b is not None and n]
        wb = (sum(b * n for b, n in betas) / sum(n for _, n in betas)) if betas else None
        out.append({"метод": arm, "фолд": "склейка окон", **metrics(net), "бета": wb})

    f = d / f"campaign_test_{arm}.csv"
    ct = res.get("campaign_test")
    if f.is_file():
        net = pd.read_csv(f, parse_dates=["begin"]).set_index("begin")["net"]
        out.append({"метод": arm, "фолд": "тест 2023-2024", **metrics(net),
                    "бета": (ct or {}).get("realized_beta")})
    return out


def to_markdown(rows: list[dict]) -> str:
    head = ("| метод | фолд | дней | net PnL | CAGR | Sharpe | Sortino | Calmar | "
            "просадка | бета |")
    lines = [head, "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in rows:
        beta = "—" if r["бета"] is None else f"{r['бета']:+.3f}"
        lines.append(
            f"| {r['метод']} | {r['фолд']} | {r['дней']} | {r['net_pnl']:+.2%} | "
            f"{r['cagr']:+.2%} | {r['sharpe']:+.2f} | {r['sortino']:+.2f} | "
            f"{r['calmar']:+.2f} | {r['mdd']:.2%} | {beta} |")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True, help="каталог выхода cutout_wf_rankers.py")
    ap.add_argument("--out", default=None, help="куда писать fold_metrics.{md,csv}")
    ap.add_argument("--arms", default=None, help="через запятую; по умолчанию все из metrics.json")
    args = ap.parse_args()

    d = Path(args.dir)
    results = json.loads((d / "metrics.json").read_text())["results"]
    arms = args.arms.split(",") if args.arms else list(results)

    rows: list[dict] = []
    for arm in arms:
        rows += rows_for_arm(d, arm, results.get(arm) or {})

    table = to_markdown(rows)
    print(table)
    if args.out:
        out = Path(args.out)
        out.mkdir(parents=True, exist_ok=True)
        (out / "fold_metrics.md").write_text(table + "\n")
        pd.DataFrame(rows).to_csv(out / "fold_metrics.csv", index=False)
        print(f"\nзаписано: {out}/fold_metrics.md и .csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
