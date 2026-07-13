"""Multi-Horizon Volume-Conditioned VWAP Trend Agreement.

We assess the agreement of price trends across slow, cost-effective horizons (60 to 250 bars)
using VWAP instead of closing price to capture intraday volume distribution. To break price-only
momentum correlation, the trend deviations are conditioned by volume-surge multipliers.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Извлекаем базовые матрицы
    vwap = panel["vwap"].unstack("secid")
    volume = panel["volume"].unstack("secid")

    # Базовый объемный фильтр: средний объем за длительный период для нормирования
    long_vol_ma = TS_MEAN(volume, 120)
    # Отношение текущего объема к долгосрочному среднему (фильтр всплеска активности)
    vol_surge = volume / long_vol_ma.where(long_vol_ma > 0)

    blend = None
    horizons = (60, 90, 120, 180, 250)

    # Расчет согласованности трендов по медленным горизонтам
    for lag in horizons:
        # Отклонение VWAP от своего скользящего среднего
        vwap_ma = TS_MEAN(vwap, lag)
        trend_dev = vwap / vwap_ma.where(vwap_ma > 0) - 1.0

        # Усиливаем тренды с подтвержденным объемом
        conditioned_signal = trend_dev * vol_surge

        # Получаем кросс-секционный ранг сигнала
        sig_rank = RANK(conditioned_signal)

        # Суммируем сигналы со всех горизонтов
        blend = sig_rank if blend is None else blend + sig_rank

    # Возвращаем средний ранг по всем горизонтам
    return blend / float(len(horizons))