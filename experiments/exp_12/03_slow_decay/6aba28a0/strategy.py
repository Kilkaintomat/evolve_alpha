from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, TS_CORR, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Извлекаем сырые данные для дивидендной сезонности
    div = panel["dividend"].unstack("secid").fillna(0.0)
    close = panel["close"].unstack("secid")
    raw_dy = div / close

    # Кросс-секционная нормализация дивидендных доходностей перед агрегацией по месяцам
    # Это убирает влияние масштабов цен и различных рыночных эпох
    dy_norm = RANK(raw_dy)

    parts = []
    # Вычисляем сезонность для каждого календарного месяца отдельно
    for m in range(1, 13):
        sub = dy_norm[dy_norm.index.month == m]
        # Используем расширенный 126-дневный сдвинутый скользящий фильтр (~6 лет истории)
        hist = sub.rolling(126, min_periods=21).sum().shift(22)
        parts.append(hist)

    # Собираем исторический профиль дивидендной сезонности
    season = pd.concat(parts).sort_index().fillna(0.0)
    season_rank = RANK(season)

    # 2. Извлекаем данные для медленного объема-цены взаимодействия (Parent 2)
    # Используем vwap вместо обычного open для снижения однодневного шума
    vwap = panel["vwap"].unstack("secid")
    vol = panel["volume"].unstack("secid")

    # Медленная 60-дневная корреляция объема и средневзвешенной цены
    # Отрицательная корреляция (цена растет на падающем объеме) указывает на накопление
    pv_corr = TS_CORR(vwap, vol, 60)
    pv_rank = RANK(-pv_corr).fillna(0.5)

    # 3. Синтезируем две некоррелированные альфы в единый устойчивый фактор
    # Доля сезонности - 40%, объема-цены - 60% для максимизации покрытия
    combined_signal = 0.4 * season_rank + 0.6 * pv_rank

    # 4. Финальное сглаживание фактора через EMA 40 для минимизации транзакционных издержек
    smoothed_factor = EMA(RANK(combined_signal), 40)

    return RANK(smoothed_factor)