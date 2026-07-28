"""Проверка смысла per-window тюнинга в run_walkforward.

Для N факторов из experiments/exp_20/all_elites считаем walk-forward:
  A. как в проде: сетка top_k = (10, 20, 30), выбор по PnL val-блока с гистерезисом;
  B. фиксированный top_k = 10 / 20 / 30 без выбора.
Сравниваем метрики, считаем распределение и число переключений top_k, меряем время.

Запуск: PYTHONPATH=src .venv/bin/python <этот файл> [N]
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
from foundation.splits import SIM_START
from foundation.tz_walkforward import run_walkforward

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
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    panel = build_context()
    dirs = pick(n)
    print(f"панель {panel.shape}, факторов в выборке {len(dirs)}", flush=True)

    grids = {
        "prod(10,20,30)": {"top_k": (10, 20, 30), "threshold": (0.01,)},
        "fixed10": {"top_k": (10,), "threshold": (0.01,)},
        "fixed20": {"top_k": (20,), "threshold": (0.01,)},
        "fixed30": {"top_k": (30,), "threshold": (0.01,)},
    }
    recs = []
    for d in dirs:
        try:
            entry = load_entry(d / "strategy.py")
            factor = _to_wide(entry(panel)).astype(float)
        except Exception as exc:  # noqa: BLE001
            print(f"{d.name}: не исполнился {exc!r:.80}", flush=True)
            continue
        row = {"id": d.name}
        for label, grid in grids.items():
            t0 = time.perf_counter()
            wf = run_walkforward(panel, factor, sim_start=SIM_START, grid=grid)
            dt = time.perf_counter() - t0
            m = wf.metrics
            row[f"{label}.calmar"] = m["calmar"]
            row[f"{label}.sharpe"] = m["sharpe"]
            row[f"{label}.net_pnl"] = m["net_pnl"]
            row[f"{label}.mdd"] = m["max_drawdown"]
            row[f"{label}.sec"] = dt
            if label.startswith("prod"):
                ks = wf.schedule["top_k"].tolist()
                row["windows"] = len(ks)
                row["switches"] = int(sum(a != b for a, b in zip(ks, ks[1:])))
                for k in (10, 20, 30):
                    row[f"share_k{k}"] = float(np.mean([x == k for x in ks]))
                row["block_pos_frac"] = m["block_pos_frac"]
                row["worst_block_mdd"] = m["worst_block_mdd"]
        recs.append(row)
        print(f"{d.name}: prod calmar {row['prod(10,20,30).calmar']:+.3f} "
              f"| fixed30 {row['fixed30.calmar']:+.3f} "
              f"| переключений {row['switches']}/{row['windows']} "
              f"| {row['prod(10,20,30).sec']:.1f} c против {row['fixed30.sec']:.1f} c",
              flush=True)

    df = pd.DataFrame(recs)
    out = Path("experiments/logs/wf_tuner_audit.csv")
    df.to_csv(out, index=False)

    print("\n===== ИТОГ =====", flush=True)
    for metric in ("calmar", "sharpe", "net_pnl"):
        prod = df[f"prod(10,20,30).{metric}"]
        best_fixed = df[[f"fixed{k}.{metric}" for k in (10, 20, 30)]].max(axis=1)
        med_fixed = df[[f"fixed{k}.{metric}" for k in (10, 20, 30)]].median(axis=1)
        print(f"{metric}: тюнер {prod.mean():+.4f} | медиана фикс {med_fixed.mean():+.4f} "
              f"| лучший фикс {best_fixed.mean():+.4f} | "
              f"тюнер выше медианы у {int((prod > med_fixed).sum())}/{len(df)}")
    print(f"окон на прогон: {df['windows'].iloc[0]:.0f}, "
          f"переключений в среднем {df['switches'].mean():.1f}")
    for k in (10, 20, 30):
        print(f"  доля окон с top_k={k}: {df[f'share_k{k}'].mean():.2f}")
    print(f"время: тюнер {df['prod(10,20,30).sec'].mean():.1f} c, "
          f"фикс {df['fixed30.sec'].mean():.1f} c на фактор")
    print(f"block_pos_frac: мин {df['block_pos_frac'].min():.3f}, "
          f"медиана {df['block_pos_frac'].median():.3f}, макс {df['block_pos_frac'].max():.3f}")
    print(f"worst_block_mdd: мин {df['worst_block_mdd'].min():.3f}, "
          f"медиана {df['worst_block_mdd'].median():.3f}, макс {df['worst_block_mdd'].max():.3f}")
    print(f"таблица: {out}")


if __name__ == "__main__":
    main()
