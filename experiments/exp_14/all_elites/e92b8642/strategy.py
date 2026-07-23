from __future__ import annotations

import numpy as np
import pandas as pd

from helper import EMA, RANK, TS_MEAN, DELTA, SIGN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Загружаем оборот (turnover = объём / количество акций в обращении)
    # Это решает проблему масштабирования сырого объёма (volume_scale_optimization)
    turnover = panel["turnover"].unstack("secid")
    
    # 2. Вычисляем импульс внимания: отношение краткосрочной активности к долгосрочной
    # Используем окна 10 и 60 дней для стабильного среднесрочного сигнала
    short_turnover = TS_MEAN(turnover, 10)
    long_turnover = TS_MEAN(turnover, 60)
    turnover_surge = short_turnover / long_turnover.where(long_turnover > 0)
    
    # 3. Определяем направление тренда через изменения скорректированной цены
    # (trend_interaction): импульс объёма даёт премию только при сонаправленном движении
    px = panel["adj_close"].unstack("secid")
    trend_direction = SIGN(DELTA(px, 10))
    
    # 4. Взаимодействие объёмного шока и тренда
    # Умножение на направление тренда разделяет агрессивные покупки от панических распродаж
    conditioned_surge = turnover_surge * trend_direction
    
    # 5. Экспоненциальное сглаживание для минимизации транзакционных издержек
    # (turnover_optimization): медленный фильтр удерживает оборот портфеля на низком уровне
    smoothed_factor = EMA(conditioned_surge, 30)
    
    # Возвращаем сессионный ранг по всему срезу акций
    return RANK(smoothed_factor)