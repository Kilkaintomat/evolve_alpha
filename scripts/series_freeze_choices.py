#!/usr/bin/env python
"""Фиксация победителей серии Э-3 на val ДО вскрытия отложенной выборки.

Читает карты клеток (series_partition_cards) и карты комбайнеров
(series_combiners, partition=val) и записывает frozen_choices.json:
  - лучшая клетка (фитнес x книга фитнес-функции) по net_pnl и по max_drawdown,
    отдельно для книги B1 и книги B2;
  - лучшая рука-комбайнер по net_pnl и по max_drawdown, отдельно по книгам,
    по среднему рангу руки across эксперименты (устойчивость, не один прогон);
  - полные ранжирования, чтобы на тесте проверять подтверждение порядка.

Файл пишется один раз; повторный запуск с существующим файлом завершается ошибкой
(заморозка до теста — часть протокола).

    PYTHONPATH=src .venv/bin/python scripts/series_freeze_choices.py --exps 21 ... 27
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "experiments" / "comparison_e3"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from series_raw_metrics import sharpe_from_csv  # noqa: E402
from series_design import BOOK_EXPS  # noqa: E402


def cell_table(exps: list[int]) -> pd.DataFrame:
    rows = []
    for e in exps:
        d = json.loads((BASE / "partition_cards" / f"exp_{e}.json").read_text())
        v = d["val"]
        rows.append({"exp": e, "fitness": d["fitness"], "fitness_book": d["fitness_book"],
                     "b1_pnl": v["b1_close"]["net_pnl"], "b1_mdd": v["b1_close"]["max_drawdown"],
                     # Sharpe B1 сырой (правило 07-30), из дневного ряда карты
                     "b1_sharpe": sharpe_from_csv(
                         BASE / "partition_cards" / f"exp_{e}_daily_val[close].csv"),
                     "b2_pnl": v["b2"]["net_pnl"], "b2_mdd": v["b2"]["max_drawdown"],
                     "b2_sharpe": v["b2"]["sharpe"]})
    return pd.DataFrame(rows).set_index("exp")


def arm_table(exps: list[int]) -> pd.DataFrame:
    rows = []
    for e in exps:
        cdir = BASE / "combiners" / f"exp_{e}"
        for p in sorted(cdir.glob("*__val.json")):
            r = json.loads(p.read_text())
            rows.append({"exp": e, "arm": r["arm"],
                         "b1_pnl": r["b1"]["net_pnl"], "b1_mdd": r["b1"]["max_drawdown"],
                         "b1_sharpe": sharpe_from_csv(
                             cdir / f"daily_{r['arm']}__val[close].csv"),
                         "b2_pnl": r["b2"]["net_pnl"], "b2_mdd": r["b2"]["max_drawdown"],
                         "b2_sharpe": r["b2"]["sharpe"]})
    return pd.DataFrame(rows)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exps", nargs="+", type=int, required=True)
    ap.add_argument("--force", action="store_true",
                    help="переписать существующий файл (нарушает протокол, только осознанно)")
    args = ap.parse_args()

    out = BASE / "frozen_choices.json"
    if out.is_file() and not args.force:
        raise SystemExit(f"{out} уже существует: выбор заморожен, вскрывайте тест")

    cells = cell_table(args.exps)
    arms = arm_table(args.exps)
    if arms.empty:
        raise SystemExit("нет карт комбайнеров __val.json: сначала series_combiners")

    # средний ранг руки по экспериментам СВОЕЙ книги (правка 07-30: B1 - exp_21..25,
    # B2 - все семь клеток); pnl больше - лучше, mdd меньше - лучше
    arm_rank = {}
    for book in ("b1", "b2"):
        sub = arms[arms["exp"].isin(BOOK_EXPS[book])]
        g = sub.pivot(index="exp", columns="arm", values=f"{book}_pnl")
        pnl_rank = g.rank(axis=1, ascending=False).mean().sort_values()
        g = sub.pivot(index="exp", columns="arm", values=f"{book}_mdd")
        mdd_rank = g.rank(axis=1, ascending=True).mean().sort_values()
        arm_rank[book] = {"by_pnl": pnl_rank.round(2).to_dict(),
                          "by_mdd": mdd_rank.round(2).to_dict(),
                          "best_by_pnl": pnl_rank.index[0],
                          "best_by_mdd": mdd_rank.index[0]}

    b1_cells = cells[cells.index.isin(BOOK_EXPS["b1"])]
    b2_cells = cells[cells.index.isin(BOOK_EXPS["b2"])]
    choices = {
        "frozen_on_partition": "val",
        "book_design": {"b1": BOOK_EXPS["b1"], "b2": BOOK_EXPS["b2"],
                        "note": "B2-клетки 21..25 - пересчёт книги по архивам B1; "
                                "26/27 - эволюция под B2"},
        "cells": json.loads(cells.round(6).to_json(orient="index")),
        "best_cell": {
            "b1_by_pnl": int(b1_cells["b1_pnl"].idxmax()),
            "b1_by_mdd": int(b1_cells["b1_mdd"].idxmin()),
            "b2_by_pnl": int(b2_cells["b2_pnl"].idxmax()),
            "b2_by_mdd": int(b2_cells["b2_mdd"].idxmin()),
        },
        "arm_rankings": arm_rank,
        "n_arms": int(arms["arm"].nunique()),
        "exps": args.exps,
    }
    out.write_text(json.dumps(choices, indent=2, ensure_ascii=False, default=str))
    print(json.dumps(choices["best_cell"], ensure_ascii=False))
    for book in ("b1", "b2"):
        print(f"{book}: лучшая рука по pnl = {arm_rank[book]['best_by_pnl']}, "
              f"по mdd = {arm_rank[book]['best_by_mdd']}")
    print(f"написано {out}")


if __name__ == "__main__":
    main()
