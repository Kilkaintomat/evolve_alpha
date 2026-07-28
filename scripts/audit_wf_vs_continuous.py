"""Что даёт walk-forward после фиксации книги на top_k=10.

Подбора внутри окна больше нет (TUNE_GRID из одной точки), поэтому проверяем два
утверждения:
  A. равен ли результат run_walkforward одной сплошной симуляции того же периода;
  B. меняет ли геометрия окон (100/30/30 против 250/60/60) хоть одну метрику.

Запуск: PYTHONPATH=src .venv/bin/python scripts/audit_wf_vs_continuous.py [N]
"""
from __future__ import annotations

import importlib.util
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path("src/alpha_factors").resolve()))
# контракт прогона идёт первым: в нём helper.py с ре-экспортом пуловых операторов
sys.path.insert(0, str(Path("src/alpha_factors_run/exp20").resolve()))

from alpha_factors.context import build_context
from alpha_factors.validate import _to_wide
from factor_portfolio.tz_sim import TZPortfolioSim, build_tz_data
from foundation.splits import SIM_START
from foundation import tz_walkforward as wfmod

ELITES = Path("experiments/exp_20/all_elites")


def load_entry(path: Path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.entrypoint


def pick(n: int) -> list[Path]:
    rows = []
    for d in sorted(ELITES.iterdir()):
        mp = d / "metrics.json"
        if not mp.exists():
            continue
        m = json.loads(mp.read_text())
        if float(m.get("is_valid", 0)) == 1.0:
            rows.append((float(m.get("fitness", -1e9)), d))
    rows.sort(reverse=True, key=lambda r: r[0])
    step = max(len(rows) // n, 1)
    return [d for _, d in rows[::step]][:n]


def continuous(panel: pd.DataFrame, factor: pd.DataFrame, *, mini_train: int, val: int):
    """Одна сплошная симуляция с тем же стартовым баром, что у run_walkforward."""
    data = build_tz_data(panel, price_basis="close")
    scores = factor.reindex(index=data.dates, columns=data.names).values
    combos = wfmod._combos(wfmod.TUNE_GRID)
    assert len(combos) == 1, f"в сетке {len(combos)} комбинаций, подбор всё ещё включён"
    t0 = max(int(data.dates.searchsorted(SIM_START)), mini_train + val)
    daily = TZPortfolioSim(data).run(t0, len(data.dates), combos[0], scores)
    daily = daily.copy()
    daily["ret"] = daily["equity"].pct_change()
    ruonia = pd.Series(data.ruonia_daily, index=data.dates)
    return daily, wfmod.tz_metrics(daily, ruonia_daily=ruonia)


def main() -> None:
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    panel = build_context()
    keys = ("calmar", "sharpe", "net_pnl", "max_drawdown", "pnl_ulcer_fitness")
    rows = []
    for d in pick(n):
        try:
            factor = _to_wide(load_entry(d / "strategy.py")(panel)).astype(float)
        except Exception as exc:  # noqa: BLE001
            print(f"{d.name}: не исполнился {exc!r:.70}", flush=True)
            continue

        t0 = time.perf_counter()
        wf = wfmod.run_walkforward(panel, factor, sim_start=SIM_START,
                                   mini_train=70, val=30, minitest=30, step=30)
        t_wf = time.perf_counter() - t0

        t0 = time.perf_counter()
        cont_daily, cont_m = continuous(panel, factor, mini_train=70, val=30)
        t_cont = time.perf_counter() - t0

        wf60 = wfmod.run_walkforward(panel, factor, sim_start=SIM_START,
                                     mini_train=220, val=30, minitest=60, step=60)

        eq_wf = wf.daily["equity"].reindex(cont_daily.index)
        eq_diff = float(np.nanmax(np.abs(eq_wf.values - cont_daily["equity"].values)))
        row = {"id": d.name, "equity_max_diff": eq_diff,
               "bars_wf": len(wf.daily), "bars_cont": len(cont_daily),
               "sec_wf": t_wf, "sec_cont": t_cont}
        for k in keys:
            row[f"wf.{k}"] = wf.metrics[k]
            row[f"cont.{k}"] = cont_m[k]
            row[f"wf60.{k}"] = wf60.metrics[k]
        rows.append(row)
        print(f"{d.name}: |equity_wf - equity_cont| max {eq_diff:.3e}, "
              f"calmar wf {wf.metrics['calmar']:+.6f} / сплошная {cont_m['calmar']:+.6f} / "
              f"геометрия 250/60/60 {wf60.metrics['calmar']:+.6f}", flush=True)

    df = pd.DataFrame(rows)
    print("\n===== A. walk-forward против сплошной симуляции =====")
    print(f"максимум |разницы| по equity: {df['equity_max_diff'].max():.3e}")
    for k in keys:
        dmax = float((df[f"wf.{k}"] - df[f"cont.{k}"]).abs().max())
        print(f"  {k:20s} максимум |разницы| {dmax:.3e}")
    print(f"время: walk-forward {df['sec_wf'].mean():.2f} c, сплошная {df['sec_cont'].mean():.2f} c")
    print("\n===== B. геометрия 100/30/30 против 250/60/60 =====")
    for k in keys:
        dmax = float((df[f"wf.{k}"] - df[f"wf60.{k}"]).abs().max())
        print(f"  {k:20s} максимум |разницы| {dmax:.3e}")
    out = Path("experiments/logs/wf_vs_continuous.csv")
    df.to_csv(out, index=False)
    print(f"\nтаблица: {out}")


if __name__ == "__main__":
    main()
