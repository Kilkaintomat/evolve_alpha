from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, ZSCORE, TS_MEAN, TS_SUM, EMA, TS_CORR, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Извлекаем необходимые ценовые и объемные поля
    px = panel["adj_close"].unstack("secid")          # Скорректированная цена закрытия
    high = panel["high"].unstack("secid")              # Дневной максимум
    low = panel["low"].unstack("secid")                # Дневной минимум
    ret = panel["ret"].unstack("secid")                # Дневная доходность
    turn = panel["turnover"].unstack("secid")          # Оборачиваемость (volume / shares outstanding)
    
    # 2. Вымеряем внутридневной шум (размах high/low через логарифм)
    # Позволяет оценить ширину шумового канала независимо от номинала цены
    range_noise = LOG(high / low.replace(0.0, np.nan)).fillna(0.0)
    
    # 3. Рассчитываем качество тренда на нескольких временных горизонтах (40, 80, 160 дней)
    horizons = (40, 80, 160)
    path_quality_blend = None
    
    for lag in horizons:
        # Доходность за весь период
        cum_ret = px / px.shift(lag) - 1.0
        
        # Накопленный внутридневной шум (длина пути цены)
        cum_range = TS_SUM(range_noise, lag)
        
        # Качество пути: награждаем стабильный рост без лишней волатильности
        path_quality = cum_ret / (cum_range + 1e-5)
        
        # Нормализуем кросс-секционно через ZSCORE
        pq_zscore = ZSCORE(path_quality)
        
        # Накапливаем взвешенные сигналы по горизонтам
        path_quality_blend = pq_zscore if path_quality_blend is None else path_quality_blend + pq_zscore
        
    # Средний показатель качества тренда по всем горизонтам
    avg_path_quality = path_quality_blend / float(len(horizons))
    
    # 4. Вычисляем корреляцию объема и цены как подтверждение институционального спроса
    vol_price_corr = TS_CORR(ret, turn, 40)
    
    # 5. Аддитивная комбинация Z-оценок вместо умножения рангов
    # Позволяет сохранить знак негативного хвоста (для качественного шорта)
    conditioned_signal = ZSCORE(avg_path_quality) + ZSCORE(vol_price_corr)
    
    # 6. Медленное сглаживание EMA (45 дней) для снижения оборачиваемости и минимизации просадок
    factor = EMA(RANK(conditioned_signal), 45)
    
    # Возвращаем финальный ранг для построения портфеля
    return RANK(factor)