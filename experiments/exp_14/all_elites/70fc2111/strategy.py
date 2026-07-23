"""Incorporate Volume-Weighted Trend metrics with Turnover Scaling and EMA Smoothing.

This factor measures the gap between close and its volume-weighted average price (VWAP),
scales it inversely by its rolling volatility (to favor stable trend lines over volatile spikes),
multiplies by rolling turnover to capture volume acceleration/accumulation, and applies a
30-day EMA to reduce transaction costs and signal turnover.
"""
from __future__ import annotations

import pandas as pd

from helper import EMA, RANK, TS_MEAN, TS_STD


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Извлекаем необходимые матрицы данных
    close = panel["close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")

    # 2. Вычисляем отклонение цены закрытия от VWAP (VWAP Gap)
    # Это характеризует непосредственное ценовое давление относительно внутридневного объема
    vwap_gap = close / vwap - 1.0

    # 3. Оцениваем волатильность этого отклонения за 60 дней для выявления стабильных трендов
    gap_vol = TS_STD(vwap_gap, 60)

    # 4. Рассчитываем сглаженный за 40 дней оборот (для учета ликвидности и фазы накопления)
    smooth_turnover = TS_MEAN(turnover, 40)

    # 5. Объединяем компоненты: нормированное на волатильность отклонение, взвешенное на оборот
    # Тем самым мы отдаем предпочтение стабильным трендам на высоком объеме торгов
    raw_signal = (vwap_gap / (gap_vol + 1e-5)) * smooth_turnover

    # 6. Получаем кросс-секционный ранг сигнала
    ranked_signal = RANK(raw_signal)

    # 7. Применяем медленный EMA-фильтр (30 дней) для подавления шума и радикального снижения оборота книги
    smoothed_signal = EMA(ranked_signal, 30)

    return smoothed_signal