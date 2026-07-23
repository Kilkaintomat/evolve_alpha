"""Guided Hybrid Trend-Volume Accumulation Factor.

Combines price distance to its slow 60-day moving average with volume-weighted
intraday price pressure to measure institutional accumulation. Smooths the final
ranking with a 30-day EMA to minimize turnover and transaction cost drag.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, ZSCORE, EMA, TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Скорректированные цены и базовый ценовой разрыв (slow 60-day window)
    px = panel["adj_close"].unstack("secid")
    px_avg = TS_MEAN(px, 60)
    # Относительное отклонение от скользящей средней
    price_gap = px / px_avg - 1.0

    # 2. Внутридневное давление покупателей (из Parent 2)
    o = panel["open"].unstack("secid")
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    # Защищаем деление от нуля малой константой
    press = (c - o) / ((h - lo) + 1e-3)

    # 3. Объём торгов для фильтрации ложных прорывов
    vol = panel["volume"].unstack("secid")
    # Нормализуем объём в сечении каждого дня, чтобы выявить всплески активности
    vol_z = ZSCORE(vol)

    # 4. Объединяем ценовой тренд с объёмно-взвешенным давлением
    # Сильный импульс вверх на повышенных объёмах даёт максимальное значение
    raw_signal = price_gap * press * vol_z

    # 5. Экспоненциальное сглаживание для снижения оборачиваемости (turnover)
    # 30-дневное окно значительно снижает шум и уменьшает штраф в метрике
    smoothed_signal = EMA(raw_signal, 30)

    # Возвращаем сессионный ранг
    return RANK(smoothed_signal)