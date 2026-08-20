#!/usr/bin/env python
"""Подтверждение val -> test для серии Э-3.

Требует: frozen_choices.json (записан ДО вскрытия), test_metrics.json у каждого
прогона (stage3 --open-holdout) и карты комбайнеров __test.json.

Считает:
  - Spearman ранжирования клеток val против test, по pnl и по MDD, обе книги;
  - Spearman ранжирования рук-комбайнеров val против test (средний ранг по exps);
  - сдвиг метрик замороженных победителей на тесте;
  - DM-тест победителя по книге против остальных клеток на тестовых дневных рядах.

    PYTHONPATH=src .venv/bin/python scripts/series_test_confirmation.py --exps 21 ... 27
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from ts_alpha_bench_stats import dm_stat  # noqa: E402
from series_design import BOOK_EXPS  # noqa: E402

BASE = ROOT / "experiments" / "comparison_e3"
EXPERIMENTS = ROOT / "experiments"


def test_cells(exps: list[int]) -> pd.DataFrame:
    from series_raw_metrics import sharpe_from_csv
    rows = []
    for e in exps:
        t = json.loads((EXPERIMENTS / f"exp_{e}" / "champion" / "test_metrics.json")
                       .read_text())
        b1 = t.get("holdout_close") or {}
        b2 = t.get("holdout_b2") or {}
        rows.append({"exp": e,
                     "b1_pnl": b1.get("net_pnl"), "b1_mdd": b1.get("max_drawdown"),
                     # Sharpe B1 сырой (правило 07-30)
                     "b1_sharpe": sharpe_from_csv(
                         EXPERIMENTS / f"exp_{e}" / "champion" / "daily_holdout[close].csv"),
                     "b2_pnl": b2.get("net_pnl"), "b2_mdd": b2.get("max_drawdown"),
                     "b2_sharpe": b2.get("sharpe")})
    return pd.DataFrame(rows).set_index("exp")


def test_arms(exps: list[int]) -> pd.DataFrame:
    rows = []
    for e in exps:
        for p in sorted((BASE / "combiners" / f"exp_{e}").glob("*__test.json")):
            r = json.loads(p.read_text())
            rows.append({"exp": e, "arm": r["arm"],
                         "b1_pnl": r["b1"]["net_pnl"], "b1_mdd": r["b1"]["max_drawdown"],
                         "b2_pnl": r["b2"]["net_pnl"], "b2_mdd": r["b2"]["max_drawdown"]})
    return pd.DataFrame(rows)


def _sp(a: pd.Series, b: pd.Series) -> float:
    j = pd.concat([a, b], axis=1).dropna()
    return float(spearmanr(j.iloc[:, 0], j.iloc[:, 1]).statistic) if len(j) > 2 else float("nan")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exps", nargs="+", type=int, required=True)
    args = ap.parse_args()

    frozen = json.loads((BASE / "frozen_choices.json").read_text())
    val_cells = pd.DataFrame.from_dict(frozen["cells"], orient="index")
    val_cells.index = val_cells.index.astype(int)
    te_cells = test_cells(args.exps)

    out: dict = {"cell_rank_spearman": {}, "arm_rank_spearman": {},
                 "frozen_winners_on_test": {}, "dm_winner_vs_rest": {}}
    for book in ("b1", "b2"):
        # ранжирование клеток внутри своей книги (B1 - 21..25, B2 - все семь)
        keep = [e for e in args.exps if e in BOOK_EXPS[book]]
        for crit, asc in (("pnl", False), ("mdd", True)):
            v = val_cells.loc[val_cells.index.isin(keep), f"{book}_{crit}"].rank(ascending=asc)
            t = te_cells.loc[te_cells.index.isin(keep), f"{book}_{crit}"].rank(ascending=asc)
            out["cell_rank_spearman"][f"{book}_{crit}"] = _sp(v, t)

    arms_te = test_arms(args.exps)
    if not arms_te.empty:
        for book in ("b1", "b2"):
            sub = arms_te[arms_te["exp"].isin(BOOK_EXPS[book])]
            for crit, asc in (("pnl", False), ("mdd", True)):
                te_rank = sub.pivot(index="exp", columns="arm",
                                    values=f"{book}_{crit}") \
                    .rank(axis=1, ascending=asc).mean()
                va_rank = pd.Series(frozen["arm_rankings"][book][f"by_{crit}"])
                out["arm_rank_spearman"][f"{book}_{crit}"] = _sp(va_rank, te_rank)

    for key, exp in frozen["best_cell"].items():
        book = key.split("_")[0]
        out["frozen_winners_on_test"][key] = {
            "exp": exp,
            "val": {c: val_cells.loc[exp, f"{book}_{c}"] for c in ("pnl", "mdd", "sharpe")},
            "test": {c: (None if pd.isna(te_cells.loc[exp, f"{book}_{c}"])
                         else float(te_cells.loc[exp, f"{book}_{c}"]))
                     for c in ("pnl", "mdd", "sharpe")}}

    # DM победителя по каждой книге против остальных клеток; тестовые дневные ряды
    # пишет стадия 3 при вскрытии: champion/daily_holdout[close].csv и daily_holdout[B2].csv
    for book, name in (("b1", "daily_holdout[close].csv"), ("b2", "daily_holdout[B2].csv")):
        win = frozen["best_cell"][f"{book}_by_pnl"]
        col = "ret" if book == "b1" else "net"
        series = {}
        for e in [x for x in args.exps if x in BOOK_EXPS[book]]:
            p = EXPERIMENTS / f"exp_{e}" / "champion" / name
            if p.is_file():
                df = pd.read_csv(p, index_col=0, parse_dates=True)
                series[e] = pd.to_numeric(df[col], errors="coerce")
        if win in series:
            out["dm_winner_vs_rest"][book] = {
                f"exp_{e}": dm_stat((series[win] - s).dropna().values, hac_lag=5)
                for e, s in series.items() if e != win}

    (BASE / "test_confirmation.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False, default=float))
    print(json.dumps(out["cell_rank_spearman"], ensure_ascii=False))
    print(json.dumps(out.get("arm_rank_spearman"), ensure_ascii=False))
    print(f"написано {BASE}/test_confirmation.json")


if __name__ == "__main__":
    main()
