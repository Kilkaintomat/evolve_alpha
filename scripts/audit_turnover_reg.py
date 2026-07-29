#!/usr/bin/env python
"""Нужен ли регуляризатор оборота R = lambda * signal_turnover_ann в приспособленности.

Вопрос ставится так: что этот член делает с ОТБОРОМ. Замеряются четыре величины на выборке
исходных факторов пула, на окне обучения:

  1. масштаб: распределение годового оборота сигнала и доля R в приспособленности при
     зарегистрированном lambda для каждой из пяти формул;
  2. влияние на порядок: ранговая корреляция приспособленности с членом и без него, и
     сколько имён меняется в топ-20;
  3. эффект по назначению: оборот отобранного топ-20 с членом и без;
  4. двойной счёт: у формул, чьё ядро берётся из книги (F1, F5), издержки уже удержаны
     симулятором (3 базисных пункта с обеих сторон), поэтому член добавляется к уже
     уплаченному; у IC-семейства (F2, F3, F4) книжной величины нет вовсе, и другого
     давления на оборот в приспособленности не существует.

Запуск: PYTHONPATH=src .venv/bin/python scripts/audit_turnover_reg.py [--limit N]
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
from pathlib import Path

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np                                                    # noqa: E402
import pandas as pd                                                   # noqa: E402
from scipy import stats                                               # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "src" / "alpha_factors"))

from foundation.panel_loader import load_panel                        # noqa: E402
import alpha_factors.validate as V                                    # noqa: E402

CORES = ("f1_net_pnl", "f2_ic", "f3_icir", "f4_ricir", "f5_martin")
OUT = ROOT / "docs" / "protocol" / "p18_turnover_regularizer.json"


def _entry(path: Path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.entrypoint


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pool", default="alpha_448")
    ap.add_argument("--limit", type=int, default=120, help="сколько факторов взять (0 = все)")
    ap.add_argument("--top", type=int, default=20)
    a = ap.parse_args()

    panel = load_panel("train", include_warmup=True)
    files = sorted((ROOT / "src" / "seed_pools" / a.pool).glob("seed_*.py"))
    if a.limit:
        files = files[:: max(1, len(files) // a.limit)][:a.limit]
    print(f"панель {panel.index.get_level_values('begin').nunique()} баров, "
          f"факторов в выборке {len(files)} из {a.pool}")

    rows = []
    for i, path in enumerate(files, 1):
        try:
            m = V.validate(panel, _entry(path)(panel))
        except Exception as exc:                                       # noqa: BLE001
            print(f"  [{i}/{len(files)}] {path.stem}: {type(exc).__name__}")
            continue
        if float(m.get("is_valid", 0.0)) < 1.0:
            continue
        rows.append({"name": path.stem,
                     "turnover": float(m["signal_turnover_ann"]),
                     "book_turnover": float(m.get("turnover_ann", float("nan"))),
                     "f1_net_pnl": float(m["net_pnl"]),
                     "f2_ic": float(m["rank_ic"]) * 100.0,
                     "f3_icir": float(m["rank_icir"]) * np.sqrt(252.0),
                     "f4_ricir": float(m["rank_icir_recency"]),
                     "f5_martin": float(m["martin_recency"])})
        if i % 20 == 0:
            print(f"  [{i}/{len(files)}] валидных {len(rows)}")
    df = pd.DataFrame(rows)
    lam = V.TURNOVER_PENALTY
    print(f"\nвалидных факторов: {len(df)}, зарегистрированный коэффициент lambda = {lam}")

    q = df["turnover"].quantile([0.05, 0.5, 0.95]).round(1).to_dict()
    print(f"годовой оборот сигнала: 5% {q[0.05]}, медиана {q[0.5]}, 95% {q[0.95]}")
    print(f"оборот книги (для сравнения): медиана "
          f"{df['book_turnover'].median():.1f}")
    # Насколько оборот сигнала вообще предсказывает оборот поставляемой книги: если связь
    # слабая, штраф давит не на то, за что платит симулятор.
    ok_t = df["turnover"].notna() & df["book_turnover"].notna()
    rho_tb = float(stats.spearmanr(df.loc[ok_t, "turnover"], df.loc[ok_t, "book_turnover"]).statistic)
    # Годовая стоимость такого оборота по ставке симулятора (3 базисных пункта с обеих сторон)
    fee = 2 * 3e-4
    cost_year = fee * float(df["book_turnover"].median())
    print(f"связь оборота сигнала и книги: ранговая корреляция {rho_tb:+.3f}")
    print(f"годовая стоимость оборота книги по ставке симулятора: {cost_year:.2%} капитала")

    report: dict[str, object] = {
        "pool": a.pool, "n_factors": int(len(df)), "lambda": float(lam),
        "signal_turnover_ann": {str(k): float(v) for k, v in q.items()},
        "book_turnover_ann_median": float(df["book_turnover"].median()),
        "spearman_signal_vs_book_turnover": rho_tb,
        "book_cost_year_at_sim_fee": cost_year,
        "cores": {},
    }
    print(f"\n{'формула':12s} {'|ядро| медиана':>15s} {'R медиана':>11s} {'доля R':>8s} "
          f"{'rho(с R, без R)':>16s} {'смен в топ-20':>14s} {'оборот топ-20 без R -> с R':>28s}")
    for core in CORES:
        base = df[core].to_numpy(dtype=float)
        reg = lam * df["turnover"].to_numpy(dtype=float)
        with_r = base - reg
        ok = np.isfinite(base) & np.isfinite(reg)
        rho = float(stats.spearmanr(base[ok], with_r[ok]).statistic)
        share = float(np.median(np.abs(reg[ok]) / (np.abs(base[ok]) + np.abs(reg[ok]))))
        top_wo = set(df["name"].to_numpy()[np.argsort(-base)][: a.top])
        top_w = set(df["name"].to_numpy()[np.argsort(-with_r)][: a.top])
        churn = len(top_wo - top_w)
        t_wo = float(df.set_index("name").loc[list(top_wo), "turnover"].median())
        t_w = float(df.set_index("name").loc[list(top_w), "turnover"].median())
        print(f"{core:12s} {np.median(np.abs(base[ok])):15.3f} {np.median(reg[ok]):11.3f} "
              f"{share:7.1%} {rho:16.4f} {churn:11d}/{a.top} "
              f"{t_wo:14.1f} -> {t_w:.1f}")
        report["cores"][core] = {
            "core_abs_median": float(np.median(np.abs(base[ok]))),
            "reg_median": float(np.median(reg[ok])), "reg_share_median": share,
            "spearman_with_vs_without": rho, "top_churn": int(churn),
            "top_turnover_without": t_wo, "top_turnover_with": t_w}

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print(f"\nзаписано в {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
