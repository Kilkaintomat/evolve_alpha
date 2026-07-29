#!/usr/bin/env python
"""Пробы на заглядывание вперёд в живом контуре приспособленности.

Проверяется не отсутствие подозрительных строк в коде, а поведение контура на факторах с
известным ответом. Пять проб:

  1. оракул: фактор, равный будущей цели (сдвиг ровно на skip+horizon баров), обязан дать
     ранговый IC около единицы. Меньше единицы означает, что цель выровнена не так, как
     записано в протоколе оценивания;
  2. сдвиг на бар меньше: тот же оракул, сдвинутый на один бар ближе, обязан дать заметно
     меньший IC. Если он тоже единица, значит лаг где-то теряется;
  3. запаздывающий фактор: значение прошлой доходности не должно давать высокого IC;
  4. шум: случайный фактор обязан дать IC около нуля;
  5. префиксная переигровка на реальных сидах: значения фактора на общих барах не должны
     меняться от того, видел ли расчёт будущие бары.

Дополнительно печатается точка-в-времени членства во вселенной: маска, посчитанная на
префиксе панели, обязана совпадать с маской по полной панели на общих барах.

Запуск: PYTHONPATH=src .venv/bin/python scripts/audit_lookahead.py
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "src" / "alpha_factors"))

from foundation.eval_protocol import EVAL_PROTOCOL                    # noqa: E402
from foundation.market_series import ic_target                        # noqa: E402
from foundation.panel_loader import load_panel                        # noqa: E402
from foundation.universe import liquid_mask                           # noqa: E402
from factor_research.ic_metrics import ic_series                      # noqa: E402

SEEDS = ("seed_a158_ma20.py", "seed_a101_006.py", "seed_a191_030.py", "seed_a191_149.py",
         "seed_a101_100.py", "seed_a158_corr20.py")
_fails: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(f"  [{'ok ' if ok else 'ПРОВАЛ'}] {name}{(': ' + detail) if detail else ''}")
    if not ok:
        _fails.append(name)


def _mean_ic(factor: pd.DataFrame, target: pd.DataFrame, mask: pd.DataFrame) -> float:
    """Средний ранговый IC ровно по конвенции приспособленности (validate.py).

    Цель сдвигается на skip+horizon баров ВНУТРИ замера: фактор бара t сопоставляется с
    доходностью, начинающейся после момента решения.
    """
    lag = EVAL_PROTOCOL.ic_skip_bars + EVAL_PROTOCOL.horizon_bars
    s = ic_series(factor.where(mask), target.shift(-lag), method="spearman").dropna()
    return float(s.mean()) if len(s) else float("nan")


def main() -> None:
    panel = load_panel("train", include_warmup=True)
    ret = panel["ret"].unstack("secid")
    mask = liquid_mask(panel)
    target = ic_target(ret, panel, beta_window_bars=EVAL_PROTOCOL.beta_window_bars)
    lag = EVAL_PROTOCOL.ic_skip_bars + EVAL_PROTOCOL.horizon_bars
    print(f"панель {ret.shape}, лаг цели {lag} бара "
          f"(skip={EVAL_PROTOCOL.ic_skip_bars}, horizon={EVAL_PROTOCOL.horizon_bars})")

    print("\n1-4. Факторы с известным ответом")
    oracle = target.shift(-lag)
    ic_oracle = _mean_ic(oracle, target, mask)
    check("оракул на цели даёт IC около единицы", ic_oracle > 0.98, f"IC = {ic_oracle:+.4f}")

    # Тот же оракул, сдвинутый на бар ближе к решению: он смотрит на бар, который контур
    # обязан пропускать (исполнение T+1), поэтому его IC обязан быть заметно ниже.
    near = target.shift(-(lag - 1))
    ic_near = _mean_ic(near, target, mask)
    check("оракул на бар ближе даёт заметно меньше", ic_near < 0.9 * ic_oracle,
          f"IC = {ic_near:+.4f}")

    lagged = ret.shift(1)
    ic_lag = _mean_ic(lagged, target, mask)
    check("прошлая доходность не даёт высокого IC", abs(ic_lag) < 0.15,
          f"IC = {ic_lag:+.4f}")

    rng = np.random.default_rng(7)
    noise = pd.DataFrame(rng.normal(size=ret.shape), index=ret.index, columns=ret.columns)
    ic_noise = _mean_ic(noise, target, mask)
    check("шум даёт IC около нуля", abs(ic_noise) < 0.01, f"IC = {ic_noise:+.4f}")

    print("\n5. Префиксная переигровка сидов")
    dates = ret.index
    cut = dates[int(len(dates) * 0.8)]
    prefix_panel = panel[panel.index.get_level_values("begin") <= cut]
    for name in SEEDS:
        path = ROOT / "src" / "seed_pools" / "alpha_448" / name
        spec = importlib.util.spec_from_file_location(path.stem, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        full = mod.entrypoint(panel).astype(float)
        pre = mod.entrypoint(prefix_panel).astype(float)
        idx = pre.index[-60:]
        cols = [c for c in pre.columns if c in full.columns]
        a, b = full.loc[idx, cols], pre.loc[idx, cols]
        both = a.notna() & b.notna()
        d = float((a - b).abs().where(both).max().max() or 0.0)
        nan_mism = int((a.notna() ^ b.notna()).sum().sum())
        check(f"{name}: значения на общих барах не зависят от будущих",
              d < 1e-6 and nan_mism == 0, f"max|Δ| = {d:.2e}, расхождений по NaN {nan_mism}")

    print("\n6. Членство во вселенной на префиксе")
    m_pre = liquid_mask(prefix_panel)
    m_full = mask.loc[m_pre.index, m_pre.columns]
    diff = int((m_pre != m_full).sum().sum())
    check("маска вселенной на префиксе совпадает с полной", diff == 0,
          f"{diff} расхождений на {m_pre.size} ячейках")

    print("\n" + "=" * 60)
    if _fails:
        print(f"ПРОВАЛОВ: {len(_fails)}")
        for f in _fails:
            print(f"  - {f}")
        raise SystemExit(1)
    print("заглядывания вперёд не обнаружено")


if __name__ == "__main__":
    main()
