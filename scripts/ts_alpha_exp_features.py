#!/usr/bin/env python
"""Признаки ts_alpha из факторов, допущенных эволюцией в прогоне серии.

Заменяет стадии features и rank драйвера run_ts_alpha.py: пишет тот же
features/ + ranking/ в каталог прогона, дальше стадии tune..report идут без
изменений.

    ALPHA_PARTITION=test PYTHONPATH=src .venv/bin/python \
        scripts/ts_alpha_exp_features.py --exp 21 --out experiments/ts_alpha_exp21 --procs 8

Окружение прогона (константы ALPHA_* и контракт с helper) поднимается из
experiments/exp_<N>/run_meta.json ДО импорта foundation: часть констант там
читается на импорте модуля, а не на вызове.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def bootstrap_env(exp: int) -> dict:
    """Константы прогона в окружение. Образец: series_combiners.py:_bootstrap_env."""
    meta = json.loads(
        (ROOT / "experiments" / f"exp_{exp}" / "run_meta.json").read_text())
    for key, val in (meta.get("constants") or {}).items():
        if key.startswith("ALPHA_"):
            os.environ.setdefault(key, str(val))
    if meta.get("fitness_book"):
        os.environ.setdefault("ALPHA_FITNESS_BOOK", str(meta["fitness_book"]))
    # полный период, как у бейзлайна ts_alpha_v1 (холдаут вскрыт 2026-07-29)
    os.environ["ALPHA_PARTITION"] = "test"
    for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
                "NUMEXPR_NUM_THREADS"):
        os.environ.setdefault(var, "1")
    return meta


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--exp", type=int, required=True)
    ap.add_argument("--out", default="", help="каталог прогона (по умолчанию "
                                             "experiments/ts_alpha_exp<N>)")
    ap.add_argument("--source", choices=["selected", "library"], default="selected",
                    help="selected: всё допущенное стадией 2; library: библиотека стадии 3")
    ap.add_argument("--procs", type=int, default=8)
    ap.add_argument("--coverage-min", type=float, default=0.5)
    args = ap.parse_args()

    meta = bootstrap_env(args.exp)
    sys.path.insert(0, str(ROOT / "src"))
    contract = meta.get("contract_dir")
    if contract and Path(contract).is_dir():
        os.environ.setdefault("ALPHA_HELPER_DIR", contract)
        # впереди src: код фактора резолвит `from helper import *` и
        # `seed_pools.ops` против снимка своего прогона (как в run_stage3.py:34-40)
        sys.path.insert(0, contract)

    from foundation.panel_loader import load_panel                    # noqa: E402
    from ts_alpha.evolved import build_evolved_cache                  # noqa: E402

    out = Path(args.out) if args.out else ROOT / "experiments" / f"ts_alpha_exp{args.exp}"
    t0 = time.time()
    print(f"[{time.strftime('%H:%M:%S')}] exp_{args.exp}: фитнес {meta.get('fitness')}, "
          f"книга {meta.get('fitness_book')}, контракт {contract}", flush=True)

    panel = load_panel("train_val_test", include_warmup=False)
    info = build_evolved_cache(panel, args.exp, out, source=args.source,
                               procs=args.procs, coverage_min=args.coverage_min)

    print(f"[{time.strftime('%H:%M:%S')}] признаки: {info['n_ok']}/{info['n_factors']} "
          f"посчитано, {info['n_features']} в наборе "
          f"(отброшено по покрытию {len(info['dropped'])})", flush=True)
    print(f"[{time.strftime('%H:%M:%S')}] |ts_ic| набора: среднее "
          f"{info['ts_ic_abs_mean']}, медиана {info['ts_ic_abs_median']}, "
          f"максимум {info['ts_ic_abs_max']}", flush=True)
    print(f"[{time.strftime('%H:%M:%S')}] готово за {(time.time() - t0) / 60:.1f} мин",
          flush=True)


if __name__ == "__main__":
    main()
