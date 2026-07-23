from __future__ import annotations

import pandas as pd
from helper import RANK, TS_MEAN, DECAYLINEAR, SIGN, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Извлекаем скорректированную цену закрытия для расчёта тренда
    adj_close = panel["adj_close"].unstack("secid")
    
    # 2. Извлекаем turnover (коэффициент оборачиваемости: объём акций / кол-во акций в обращении)
    # Это устраняет проблему нескалированного объёма из Program Insights
    turnover = panel["turnover"].unstack("secid")
    
    # 3. Рассчитываем средне- и долгосрочный оборот для определения всплеска внимания (attention surge)
    turnover_surge = TS_MEAN(turnover, 10) / TS_MEAN(turnover, 63)
    
    # 4. Рассчитываем знак среднесрочного тренда (за последние 21 день) для фильтрации панических распродаж
    # Мы берем изменение цены за 21 день и сглаживаем его экспоненциально-линейно
    trend_sign = SIGN(DECAYLINEAR(DELTA(adj_close, 21), 10))
    
    # 5. Перемножаем всплеск оборачиваемости с направлением тренда: 
    # Положительные всплески на растущем тренде ранжируются высоко, на падающем тренде — низко
    conditioned_surge = turnover_surge * trend_sign
    
    # 6. Финальное сглаживание фактора (30 дней) для подавления шума и удержания оборачиваемости портфеля (turnover) в пределах нормы
    smooth_factor = DECAYLINEAR(conditioned_surge, 30)
    
    # 7. Возвращаем кросс-секционный ранг
    return RANK(smooth_factor)