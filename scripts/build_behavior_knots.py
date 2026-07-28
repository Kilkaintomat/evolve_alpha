#!/usr/bin/env python
"""П-22: посчитать и заморозить узлы преобразования Розенблатта для осей ниш.

Прогоняет опорную выборку (пул альфа-факторов) через те же вычисления поведенческих
метрик, что и приспособленность, и записывает в src/foundation/behavior_knots.json:

  f1            узлы эмпирической функции распределения ic_decay_horizon;
  f2_given_1    узлы factor_autocorr внутри каждого интервала первой оси (F2|1);
  f2_marginal   безусловные узлы второй оси (запасной вариант для пустого интервала);
  f3            узлы style_max_corr;
  reference_u   тройки координат опорной выборки после преобразования: по ним считается
                число достижимых клеток, от которого отчитывается покрытие ниш.

Узлы считаются ОДИН раз и в прогонах не пересчитываются: иначе клетки перестают быть
сопоставимыми между вариантами, а опорная выборка обязана не зависеть от приспособленности.

Запуск (долгий, в tmux):
    PYTHONPATH=src .venv/bin/python scripts/build_behavior_knots.py --pool alpha_448
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import importlib.util
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "src" / "alpha_factors"))

from foundation.panel_loader import load_panel                     # noqa: E402
from foundation.eval_protocol import EVAL_PROTOCOL                 # noqa: E402
from foundation.market_series import ic_target                     # noqa: E402
from foundation.splits import TRAIN_END                            # noqa: E402
from foundation.universe import apply_universe, liquid_mask        # noqa: E402
from foundation.behavior_axes import AXES, to_uniform, reachable_cells  # noqa: E402
from factor_research.ic_metrics import ic_report                   # noqa: E402

import validate as V                                               # noqa: E402

OUT = Path(os.environ.get("ALPHA_BEHAVIOR_KNOTS",
                          str(ROOT / "src" / "foundation" / "behavior_knots.json")))


def _entrypoint(path: Path):
    spec = importlib.util.spec_from_file_location(f"seed_{path.stem}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.entrypoint


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pool", default="alpha_448")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--bins", type=int, default=8,
                    help="число интервалов первой оси для условного распределения F2|1 "
                         "(по умолчанию совпадает с разрешением оси в сетке ниш)")
    ap.add_argument("--resolutions", default="8,10,6",
                    help="сетка ниш, по которой считается число достижимых клеток")
    a = ap.parse_args()

    panel = load_panel("train_val", include_warmup=True)
    panel = panel[panel.index.get_level_values("begin") <= TRAIN_END]
    ret = panel["ret"].unstack("secid")
    target = ic_target(ret, panel, beta_window_bars=EVAL_PROTOCOL.beta_window_bars)
    mask = liquid_mask(panel)

    files = sorted((ROOT / "src" / "seed_pools" / a.pool).glob("seed_*.py"))
    if a.limit:
        files = files[:a.limit]
    print(f"пул {a.pool}: {len(files)} факторов")

    rows: list[dict] = []
    t0 = time.time()
    for i, path in enumerate(files, 1):
        try:
            F = _entrypoint(path)(panel)
            F = F.unstack("secid") if isinstance(F, pd.Series) else F
            F = apply_universe(F.astype(float).reindex(columns=ret.columns), panel)
            cov = (F.notna() & mask).sum(axis=1) / mask.sum(axis=1).replace(0, np.nan)
            if float(cov.dropna().mean() or 0.0) < V.COVERAGE_MIN:
                continue
            rep = ic_report(F, target)
            rows.append({
                AXES[0]: float(rep["ic_decay_horizon"]),
                AXES[1]: float(rep["factor_autocorr"]),
                AXES[2]: float(V._style_max_corr(F, panel, ret)),
            })
        except Exception:  # noqa: BLE001 - сид может быть неприменим к панели
            continue
        if i % 50 == 0:
            print(f"  {i}/{len(files)}, {time.time() - t0:.0f} c, годных {len(rows)}")

    df = pd.DataFrame(rows).dropna()
    print(f"\nопорная выборка: {len(df)} факторов")
    for ax in AXES:
        q = df[ax].quantile([0, 0.25, 0.5, 0.75, 1.0]).round(3).tolist()
        print(f"  {ax:20s} min/q1/med/q3/max = {q}")
    corr = df[[AXES[0], AXES[1]]].corr(method="spearman").iloc[0, 1]
    print(f"  ранговая корреляция первых двух осей: {corr:+.3f} "
          "(ради неё и делается преобразование)")

    x1 = df[AXES[0]].to_numpy()
    x2 = df[AXES[1]].to_numpy()
    x3 = df[AXES[2]].to_numpy()
    f1 = np.sort(x1)
    f3 = np.sort(x3)
    # Интервалы первой оси нарезаются по её же квантилям, чтобы в каждом было примерно
    # поровну наблюдений: F2|1 считается внутри интервала, и пустой интервал бесполезен.
    edges = np.quantile(f1, np.linspace(0, 1, a.bins + 1))
    f2_bins: list[list[float]] = []
    for b in range(a.bins):
        lo, hi = edges[b], edges[b + 1]
        sel = (x1 >= lo) & (x1 <= hi) if b == a.bins - 1 else (x1 >= lo) & (x1 < hi)
        f2_bins.append(sorted(float(v) for v in x2[sel]))
    knots = {
        "built_at_pool": a.pool,
        "n_reference": int(len(df)),
        "bins": a.bins,
        "axes": list(AXES),
        "f1": [float(v) for v in f1],
        "f2_given_1": f2_bins,
        "f2_marginal": sorted(float(v) for v in x2),
        "f3": [float(v) for v in f3],
        "axis_corr_spearman_1_2": float(corr),
    }
    u = [to_uniform(r, knots) for r in rows]
    knots["reference_u"] = [[float(row[AXES[0]]), float(row[AXES[1]]), float(row[AXES[2]])]
                            for row in u]

    res = tuple(int(v) for v in a.resolutions.split(","))
    reach = reachable_cells(res, knots)
    knots["reachable_cells"] = {a.resolutions: reach}
    for alt in ("6,6,5", "8,10,6"):
        knots["reachable_cells"][alt] = reachable_cells(
            tuple(int(v) for v in alt.split(",")), knots)

    # Сколько клеток занимала бы опорная выборка БЕЗ преобразования: линейное разбиение
    # исходных диапазонов, как было до правки.
    raw_bounds = ((1.0, 41.0), (-1.0, 1.0), (0.0, 1.0))
    idx_raw = set()
    for r in rows:
        cell = []
        for (lo, hi), n, ax in zip(raw_bounds, res, AXES):
            v = min(max(float(r[ax]), lo), hi - 1e-9)
            cell.append(int((v - lo) / (hi - lo) * n))
        idx_raw.add(tuple(cell))
    knots["occupied_cells_raw_grid"] = len(idx_raw)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(knots, indent=1))
    total = int(np.prod(res))
    print(f"\nзанято клеток сетки {a.resolutions} = {total}:")
    print(f"  сырые оси, линейное разбиение: {len(idx_raw)} ({len(idx_raw) / total:.0%})")
    print(f"  после Розенблатта:             {reach} ({reach / total:.0%})")
    print(f"  Розенблатт на сетке 6x6x5=180: {knots['reachable_cells']['6,6,5']} "
          f"({knots['reachable_cells']['6,6,5'] / 180:.0%})")
    print(f"записано в {OUT}")


if __name__ == "__main__":
    main()
