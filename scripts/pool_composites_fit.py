#!/usr/bin/env python
"""Fit-композиты для свипов без look-ahead: знаки sign(rank_icir) с FIT 2014-2022.

Требование заказчика 2026-08-07: во всех графиках свипов знаки факторов берутся
только с FIT (2014-2022), никакой информации из val/test. Строит:

- experiments/holdout26_pools/composite_p21fit_a448.parquet и _a158.parquet
  из кэша вайдов пулов (features/) и знаков
  experiments/holdout26_combiners/pool_a448/signs_fit.json (посчитаны кодом
  stage2 на FIT, см. holdout26_combiners_val.py:_signs_fit); формула
  пула: сумма центрированных рангов x знак, деление на n в конце
  (как pool_composites.py);
- experiments/holdout26_b{1,2}/sweep_fit/exp_NN/composite_p21fit.parquet
  из кэша вайдов experiments/holdout26_combiners/wides/exp_NN/ и знаков
  experiments/holdout26_combiners/exp_NN/signs_fit.json; формула экспов:
  вклад x (знак/n) в цикле (как holdout26_b1_sweep.py). Один и тот же файл
  годится обеим книгам, пишется в оба sweep_fit.

Запуск (минуты): PYTHONPATH=src .venv/bin/python scripts/pool_composites_fit.py
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
POOLS_DIR = ROOT / "experiments" / "holdout26_pools"
CMB_DIR = ROOT / "experiments" / "holdout26_combiners"


def build_pool(pool: str, signs: dict[str, float]) -> None:
    names = sorted(p.stem for p in
                   (ROOT / "src" / "seed_pools" /
                    ("alpha158" if pool == "a158" else "alpha_448")).glob("seed_*.py"))
    total = None
    n = 0
    for stem in names:
        f = POOLS_DIR / "features" / f"{stem}.parquet"
        if not f.exists() or stem not in signs:
            continue
        F = pd.read_parquet(f).astype(float)
        r = F.rank(axis=1, pct=True)
        term = (r.sub(r.mean(axis=1), axis=0)) * signs[stem]
        total = term if total is None else total.add(term, fill_value=0.0)
        n += 1
    comp = total / n
    out = POOLS_DIR / f"composite_p21fit_{pool}.parquet"
    comp.to_parquet(out)
    print(f"{out.name}: n={n}", flush=True)


def exp_composite(wdir: Path, signs: dict[str, float], *, tag: str = "") -> pd.DataFrame:
    """Fit-композит экспа из каталога вайдов: вклад x (знак/n), формула свипов.

    Вынесено из build_exp без изменения поведения, чтобы тот же якорь можно было
    перегенерировать поверх другого каталога вайдов и без записи в sweep_fit
    (приёмка З-1 exp33, амендмент А-1).
    """
    comp = None
    files = sorted(wdir.glob("*.parquet"))
    n = len(files)
    for i, f in enumerate(files, 1):
        F = pd.read_parquet(f).astype(float)
        F.index = pd.DatetimeIndex(F.index)
        r = F.rank(axis=1, pct=True)
        term = (r.sub(r.mean(axis=1), axis=0)) * (signs[f.stem] / n)
        comp = term if comp is None else comp.add(term, fill_value=0.0)
        if i % 100 == 0 or i == n:
            print(f"  {tag or wdir.name}: {i}/{n}", flush=True)
    return comp


def build_exp(exp: int, signs: dict[str, float]) -> None:
    comp = exp_composite(CMB_DIR / "wides" / f"exp_{exp}", signs, tag=f"exp_{exp}")
    n = len(sorted((CMB_DIR / "wides" / f"exp_{exp}").glob("*.parquet")))
    for book in ("b1", "b2"):
        out_dir = ROOT / "experiments" / f"holdout26_{book}" / "sweep_fit" / f"exp_{exp}"
        out_dir.mkdir(parents=True, exist_ok=True)
        comp.to_parquet(out_dir / "composite_p21fit.parquet")
    print(f"exp_{exp}: композит fit записан в оба sweep_fit, n={n}", flush=True)


def main() -> None:
    pool_signs = {k: float(v) for k, v in json.loads(
        (CMB_DIR / "pool_a448" / "signs_fit.json").read_text()).items()}
    (POOLS_DIR / "signs_fit.json").write_text(json.dumps(pool_signs, indent=0))
    neg = sum(1 for v in pool_signs.values() if v < 0)
    print(f"знаки FIT пула: {len(pool_signs)} сидов, {neg} отрицательных", flush=True)
    for pool in ("a448", "a158"):
        build_pool(pool, pool_signs)
    for exp in (22, 23, 24):
        signs = {k: float(v) for k, v in json.loads(
            (CMB_DIR / f"exp_{exp}" / "signs_fit.json").read_text()).items()}
        build_exp(exp, signs)


if __name__ == "__main__":
    main()
