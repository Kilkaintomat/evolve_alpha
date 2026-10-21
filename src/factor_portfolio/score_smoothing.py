"""Сглаживание готовых матриц скорингов и правило выбора span (exp31_score_smoothing).

Чистые функции без ввода-вывода: ни путей, ни импорта симуляторов. Правило выбора
span получает годовой оборот книги только через переданный колбэк и по построению
не видит ни одной метрики результата — это проверяется AST-тестом
(tests/test_exp31_score_smoothing.py, тест 3).

Предрегистрация: docs/protocol/exp31_score_smoothing.md, разделы 5 и 6.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import pandas as pd

# лестница поиска раздела 6.1 протокола: Фибоначчи до 233 плюс потолок 250
SPAN_LADDER = (1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144, 233, 250)
SPAN_MAX = 250
# фиксированные span чувствительности (раздел 6.4): не участвуют в правиле успеха
FIXED_SPANS = (5, 10, 21)
IMPLEMENTATIONS = ("ema_raw", "ema_rank")

# невозрастание оборота по лестнице проверяется с допуском на шум float
_MONOTONE_TOL = 1e-9


def alpha_of_span(span: int) -> float:
    """Доля движения к цели за бар: trading rate a/λ у Gârleanu–Pedersen."""
    return 2.0 / (span + 1.0)


def smooth_scores(raw: pd.DataFrame, *, span: int, impl: str) -> pd.DataFrame:
    """EMA скоринга по оси времени (раздел 5 протокола).

    impl='ema_raw'  — EMA сырого скора по каждой бумаге;
    impl='ema_rank' — EMA внутрибарного перцентильного ранга (ранг поперёк бумаг,
                      затем сглаживание по времени).

    Все четыре параметра .ewm обязательны: adjust=False — рекурсия частичного
    движения к цели, ignore_na=False — пропуск обесценивает старое значение по
    фактически прошедшему времени. Маска .where(raw.notna()) обязательна: без неё
    .ewm тянет последнее значение через пропуски и span=1 НЕ воспроизводит сырой
    скор (проверено на pandas 2.2.2).
    """
    if span < 1:
        raise ValueError(f"span должен быть >= 1, получено {span}")
    if impl == "ema_raw":
        base = raw
    elif impl == "ema_rank":
        base = raw.rank(axis=1, pct=True, na_option="keep")
    else:
        raise ValueError(f"неизвестная реализация '{impl}' (есть: {IMPLEMENTATIONS})")
    sm = base.ewm(span=span, adjust=False, ignore_na=False, min_periods=1).mean()
    return sm.where(raw.notna())


@dataclass(frozen=True)
class SpanSelection:
    """Итог правила 6.1: выбранный span и журнал всех проб оборота."""

    span: int
    alpha: float
    target: float
    reached: bool                            # False: даже span_max не достиг цели
    probed: tuple[tuple[int, float], ...]    # (span, turnover) в порядке вычисления
    n_evaluations: int
    monotone_on_ladder: bool


def select_span(turnover_of_span: Callable[[int], float], target: float, *,
                ladder: tuple[int, ...] = SPAN_LADDER,
                span_max: int = SPAN_MAX) -> SpanSelection:
    """Правило 6.1 протокола: S* = min{S : 1 <= S <= span_max, turnover(S) <= target}.

    Порядок: оборот считается на всей лестнице, на ней проверяется невозрастание,
    затем целочисленная бисекция в скобке (S_fail, S_ok] с лестницы. При нарушении
    монотонности — не падение, а объявленный запасной путь: полный целочисленный
    перебор 1..span_max с тем же правилом и флагом monotone_on_ladder=False
    (падать или нет — решает вызывающий скрипт).
    """
    steps = list(ladder)
    if not steps or steps != sorted(set(steps)) or steps[0] < 1:
        raise ValueError(f"лестница должна быть возрастающей и начинаться с >= 1: {ladder}")
    if steps[-1] > span_max:
        raise ValueError(f"лестница выходит за span_max={span_max}: {ladder}")
    if steps[-1] != span_max:
        steps.append(span_max)

    cache: dict[int, float] = {}
    journal: list[tuple[int, float]] = []

    def probe(span: int) -> float:
        if span not in cache:
            value = float(turnover_of_span(span))
            cache[span] = value
            journal.append((span, value))
        return cache[span]

    values = [probe(s) for s in steps]
    monotone = all(values[i + 1] <= values[i] + _MONOTONE_TOL
                   for i in range(len(values) - 1))

    def _result(span: int, reached: bool) -> SpanSelection:
        return SpanSelection(span=int(span), alpha=alpha_of_span(int(span)),
                             target=float(target), reached=bool(reached),
                             probed=tuple(journal), n_evaluations=len(journal),
                             monotone_on_ladder=bool(monotone))

    if not monotone:
        for span in range(1, span_max + 1):
            if probe(span) <= target:
                return _result(span, True)
        return _result(span_max, False)

    first_ok = next((i for i, v in enumerate(values) if v <= target), None)
    if first_ok is None:
        return _result(span_max, False)
    lo = steps[first_ok - 1] if first_ok > 0 else 0   # 0 — виртуальный отказ ниже 1
    hi = steps[first_ok]
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if probe(mid) <= target:
            hi = mid
        else:
            lo = mid
    return _result(hi, True)
