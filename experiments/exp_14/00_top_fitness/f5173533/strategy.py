"""Synthesis of trend breakout and range-based volatility dampening.

Measures the gap of adjusted close price relative to its 90-day moving average,
damped by a Parkinson-like high-low range volatility estimator to reward stable
and low-risk price expansions. The final signal is smoothed using an EMA to suppress
turnover and transaction costs.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import EMA, RANK, TS_MEAN, TS_STD


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Скорректированные цены и базовое скользящее среднее тренда
    px = panel["adj_close"].unstack("secid")
    trend_anchor = TS_MEAN(px, 90)                       # Длинная база тренда (90 дней) для стабильности
    gap = (px / trend_anchor) - 1.0                     # Первичное отклонение цены от тренда
    
    # 2. Оценка волатильности через отношение High/Low
    hi = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    hl_ratio = hi / lo.where(lo > 0)
    log_range = np.log(hl_ratio.where(hl_ratio > 0))
    vol_proxy = TS_MEAN(log_range, 30)                  # Оценка волатильности за последний месяц
    
    # 3. Нормализация сигнала отклонения на уровень волатильности
    # Избегаем деления на сверхмалые значения
    damped_gap = gap / vol_proxy.where(vol_proxy > 0.001)
    
    # 4. Сглаживание итоговой матрицы для минимизации транзакционных издержек
    smoothed_signal = EMA(damped_gap, 30)
    
    # Возвращаем сессионный ранг: сильные маловолатильные тренды имеют наивысший приоритет
    return RANK(smoothed_signal)