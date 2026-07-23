from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, DECAYLINEAR, EMA, DELTA, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Извлекаем скорректированные цены закрытия и VWAP для фильтрации
    px = panel["adj_close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    
    # Вычисляем макро-контекст: долгосрочный режим изменения процентных ставок RUONIA
    rate = panel["ruonia"].groupby(level="begin").first()
    # Сглаженный тренд ставки за 3 месяца (63 дня) для выявления макро-режима
    rate_trend = SIGN(TS_MEAN(DELTA(EMA(rate, 21), 21), 63))
    
    # Инициализируем многопериодный бленд трендовых сигналов
    blend = None
    # Используем исключительно медленные горизонты для минимизации транзакционных издержек
    horizons = (40, 80, 160, 320)
    
    for lag in horizons:
        # Оцениваем отклонение объемно-взвешенной цены от скользящей средней
        deviation = vwap / TS_MEAN(px, lag) - 1.0
        sig = RANK(deviation)
        blend = sig if blend is None else blend + sig
    
    # Нормализуем сумму рангов по числу горизонтов
    base_trend = blend / len(horizons)
    
    # Интегрируем макро-коррекцию: при растущих ставках отдаем приоритет защитным медленным трендам
    # Направление макро-модификации: во время роста ставок (rate_trend > 0) инвертируем локальный тренд,
    # так как оценка стоимости будущих денежных потоков падает
    macro_factor = base_trend.mul(rate_trend, axis=0)
    combined_signal = RANK(base_trend - 0.5 * macro_factor)
    
    # Финальное сглаживание фактора линейным распадом для снижения годового оборота портфеля
    smoothed_factor = DECAYLINEAR(combined_signal, 21)
    
    return smoothed_factor