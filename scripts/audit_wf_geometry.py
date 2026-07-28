"""Влияет ли геометрия walk-forward на то, кого выбирает эволюция.

Считаем метрики walk-forward для факторов exp_20 при двух геометриях:
  A. 100/30/30 (значения по умолчанию),
  B. 250/60/60 (пример из README к ключу --walkforward),
и сравниваем ранги кандидатов (Spearman). Если ранги те же, ключ не меняет отбор.

Запуск: PYTHONPATH=src .venv/bin/python <файл> [N]
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

sys.path.insert(0, str(Path("src/alpha_factors").resolve()))
# контракт прогона идёт первым: в нём helper.py с ре-экспортом пуловых операторов
sys.path.insert(0, str(Path("src/alpha_factors_run/exp20").resolve()))

from alpha_factors.context import build_context
from alpha_factors.validate import _to_wide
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
        if float(m.get("is_valid", 0)) != 1.0:
            continue
        rows.append((float(m.get("fitness", -1e9)), d))
    rows.sort(reverse=True, key=lambda r: r[0])
    step = max(len(rows) // n, 1)
    return [d for _, d in rows[::step]][:n]


def main() -> None:
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 15
    panel = build_context()
    dirs = pick(n)
    geoms = {"100/30/30": (70, 30, 30, 30), "250/60/60": (220, 30, 60, 60)}
    recs = []
    for d in dirs:
        try:
            factor = _to_wide(load_entry(d / "strategy.py")(panel)).astype(float)
        except Exception as exc:  # noqa: BLE001
            print(f"{d.name}: не исполнился {exc!r:.70}", flush=True)
            continue
        row = {"id": d.name}
        for label, (mt, val, mtest, step) in geoms.items():
            wf = wfmod.run_walkforward(panel, factor, sim_start=SIM_START,
                                       mini_train=mt, val=val, minitest=mtest, step=step)
            m = wf.metrics
            row[f"{label}.calmar"] = m["calmar"]
            row[f"{label}.net_pnl"] = m["net_pnl"]
            row[f"{label}.sharpe"] = m["sharpe"]
            row[f"{label}.pnl_ulcer"] = m["pnl_ulcer_fitness"]
            row[f"{label}.blocks"] = len(wf.blocks)
            row[f"{label}.block_pos"] = m["block_pos_frac"]
            row[f"{label}.worst_mdd"] = m["worst_block_mdd"]
        recs.append(row)
        print(f"{d.name}: calmar {row['100/30/30.calmar']:+.3f} -> "
              f"{row['250/60/60.calmar']:+.3f}", flush=True)

    df = pd.DataFrame(recs)
    print("\n===== РАНГИ =====")
    for metric in ("calmar", "net_pnl", "sharpe", "pnl_ulcer"):
        a = df[f"100/30/30.{metric}"]
        b = df[f"250/60/60.{metric}"]
        rho = spearmanr(a, b).statistic
        top = max(len(df) // 3, 3)
        overlap = len(set(a.nlargest(top).index) & set(b.nlargest(top).index)) / top
        print(f"{metric:10s} Spearman {rho:+.3f} | совпадение топ-{top}: {overlap:.2f} | "
              f"среднее {a.mean():+.3f} -> {b.mean():+.3f}")
    print("\n===== БЛОКИ =====")
    for label in geoms:
        print(f"{label}: окон {df[f'{label}.blocks'].iloc[0]:.0f}, "
              f"block_pos_frac медиана {df[f'{label}.block_pos'].median():.3f}, "
              f"worst_block_mdd медиана {df[f'{label}.worst_mdd'].median():.3f}, "
              f"доля с worst_mdd<=0.35: {(df[f'{label}.worst_mdd']<=0.35).mean():.2f}")
    out = Path("experiments/logs/wf_geometry_audit.csv")
    df.to_csv(out, index=False)
    print(f"\nтаблица: {out}")


if __name__ == "__main__":
    main()
