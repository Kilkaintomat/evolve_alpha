from __future__ import annotations

import pandas as pd
import numpy as np

from helper import EMA, RANK, TS_RANK, TS_MEAN, TS_STD, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Извлекаем базовые ценовые и объемные показатели
    close = panel["close"].unstack("secid")
    open_px = panel["open"].unstack("secid")
    high = panel["high"].unstack("secid")
    low = panel["low"].unstack("secid")
    volume = panel["volume"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")
    
    # Находим вчерашнее закрытие без заглядывания вперед
    prev_close = close.shift(1)
    
    # Вычисляем ночной гэп (overnight gap)
    # Отношение цены открытия к предыдущему закрытию отражает реакцию на внебиржевые новости
    overnight_gap = LOG(open_px / prev_close.where(prev_close > 0))
    
    # Оценка волатильности диапазона (аналог Паркинсона)
    # Отношение логарифма high/low за 60 дней для выявления устойчивой неопределенности
    hl_ratio = LOG(high / low.where(low > 0))
    vol_parkinson = TS_MEAN(hl_ratio, 60)
    
    # Оцениваем относительную ликвидность: отношение объема к оборачиваемости за 120 дней
    # Это медленный прокси-фактор, снижающий транзакционный оборот
    liq_proxy = TS_RANK(volume / (turnover.where(turnover > 0) + 1e-8), 120)
    
    # Создаем многопериодный бленд взаимодействия ночных гэпов и волатильности
    # Взвешивание гэпа на волатильность и ликвидность демпфирует ложные шумы
    blend = None
    horizons = (20, 60, 120, 180)
    
    for lag in horizons:
        # Относительное отклонение текущего гэпа от его исторического среднего
        gap_dev = overnight_gap - TS_MEAN(overnight_gap, lag)
        
        # Обуславливаем волатильностью и ликвидностью
        conditioned = gap_dev * vol_parkinson * liq_proxy
        
        # Кросс-секционное ранжирование полученного сигнала
        sig_rank = RANK(conditioned)
        
        # Аккумулируем взвешенный многопериодный сигнал
        blend = sig_rank if blend is None else blend + sig_rank
        
    # Средний ранг по всем выбранным горизонтам
    avg_rank = blend / float(len(horizons))
    
    # Медленное сглаживание через 40-дневную EMA для подавления шума и удержания оборота в пределах лимитов
    smoothed_factor = EMA(avg_rank, 40)
    
    # Итоговый кросс-секционный ранг
    return RANK(smoothed_factor)