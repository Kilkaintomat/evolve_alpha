"""Преобразование поведенческих осей MAP-Elites по Розенблатту (П-22 отчёта об аудите).

Сетка ниш прямоугольная, а занятая область в исходных метриках диагональная полоса: оси
зависимы причинно (медленно затухающий IC означает медленно меняющийся ранг, измеренная
ранговая корреляция осей +0.21..+0.51). Из-за этого занято 8-11% клеток из 480, пул
родителей около 47 при 113-131 различимых по корреляции сигналах, а покрытие ниш
несопоставимо между конфигурациями сетки.

Преобразование Розенблатта делает занятую область кубом:

    u1 = F1(x1),   u2 = F2|1(x2 | x1),   u3 = F3(x3),

где F1 и F3 эмпирические функции распределения первой и третьей метрики, а F2|1 функция
распределения второй внутри интервала первой. Каждая uj равномерна на [0, 1], а u2 ещё и
очищена от зависимости от u1, поэтому линейное разбиение [0, 1] на равные интервалы
тождественно квантильному разбиению исходной метрики.

По умолчанию используются исторические узлы behavior_knots.json. Режим --grid-mode seeds
строит их по текущим сидам один раз и сохраняет grid.json; оба режима замораживают карту
на весь прогон. Номера ячеек сопоставимы только при одинаковой карте (docs/grid.md).
"""
from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path

import numpy as np

KNOTS_PATH = Path(os.environ.get(
    "ALPHA_BEHAVIOR_KNOTS",
    str(Path(__file__).resolve().parent / "behavior_knots.json")))

AXES = ("ic_decay_horizon", "factor_autocorr", "style_max_corr")


@lru_cache(maxsize=4)
def load_knots(path: str | None = None) -> dict:
    """Замороженные узлы. Отсутствие файла это не ошибка: оси остаются сырыми."""
    p = Path(path) if path else KNOTS_PATH
    if not p.is_file():
        if path or os.environ.get("ALPHA_BEHAVIOR_KNOTS"):
            raise ValueError(f"behavior grid file missing: {p}")
        return {}
    try:
        return json.loads(p.read_text())
    except (OSError, json.JSONDecodeError) as exc:
        if path or os.environ.get("ALPHA_BEHAVIOR_KNOTS"):
            raise ValueError(f"invalid behavior grid: {p}") from exc
        return {}


def _ecdf(x: float, knots: list[float]) -> float:
    """Эмпирическая функция распределения по узлам, значения строго внутри (0, 1).

    Позиция считается серединой между числом узлов строго меньше x и числом узлов не
    больше x, поэтому совпадение с узлом не выталкивает значение на границу интервала.
    """
    if not knots:
        return 0.5
    arr = np.asarray(knots, dtype=float)
    lo = float(np.searchsorted(arr, x, side="left"))
    hi = float(np.searchsorted(arr, x, side="right"))
    n = float(len(arr))
    return float(min(max((0.5 * (lo + hi) + 0.5) / (n + 1.0), 1e-6), 1.0 - 1e-6))


def to_uniform(values: dict[str, float], knots: dict | None = None) -> dict[str, float]:
    """Три поведенческие метрики -> три координаты в [0, 1] (П-22).

    Без замороженных узлов возвращает сырые значения: контур обязан работать и до того,
    как узлы посчитаны, но тогда сетка живёт в исходных единицах.
    """
    k = knots if knots is not None else load_knots()
    if not k:
        return {a: float(values.get(a, 0.0)) for a in AXES}

    x1 = float(values.get(AXES[0], 0.0))
    x2 = float(values.get(AXES[1], 0.0))
    x3 = float(values.get(AXES[2], 0.0))

    u1 = _ecdf(x1, k.get("f1", []))
    # F2|1: узлы второй метрики внутри интервала первой. Интервалы нарезаны по u1, их
    # число записано в файле; при пустом интервале берётся безусловное распределение.
    bins = k.get("f2_given_1", [])
    if bins:
        idx = min(int(u1 * len(bins)), len(bins) - 1)
        knots2 = bins[idx] or k.get("f2_marginal", [])
    else:
        knots2 = k.get("f2_marginal", [])
    u2 = _ecdf(x2, knots2)
    u3 = _ecdf(x3, k.get("f3", []))
    return {AXES[0]: u1, AXES[1]: u2, AXES[2]: u3}


def reachable_cells(resolutions=(8, 10, 6), knots: dict | None = None) -> int:
    """Сколько клеток сетки достижимо на опорной выборке.

    Покрытие ниш отчитывается от этого числа, а не от номинальных 480: клетка, в которую
    не попадает ни один фактор опорной выборки, недостижима по построению метрик, и
    считать её в знаменателе значит занижать покрытие любым способом.
    """
    k = knots if knots is not None else load_knots()
    if k.get("mode") in {"fixed", "seeds"}:
        # A future mutation can occupy a cell absent from the seed reference.
        return int(np.prod(resolutions))
    sample = k.get("reference_u") or []
    if not sample:
        return int(np.prod(resolutions))
    res = np.asarray(resolutions, dtype=float)
    u = np.clip(np.asarray(sample, dtype=float), 0.0, 1.0 - 1e-9)
    idx = np.floor(u * res).astype(int)
    return int(len({tuple(row) for row in idx}))
