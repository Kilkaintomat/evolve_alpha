from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, TS_MEAN, TS_SUM, EMA, TS_CORR, LOG, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Извлекаем необходимые ценовые и объемные показатели
    px = panel["adj_close"].unstack("secid")          # Скорректированные цены закрытия
    high = panel["high"].unstack("secid")              # Дневной максимум
    low = panel["low"].unstack("secid")                # Дневной минимум
    ret = panel["ret"].unstack("secid")                # Дневная доходность
    turn = panel["turnover"].unstack("secid")          # Оборачиваемость акций
    
    # 2. Оцениваем внутридневной шумовой коридор через логарифмический диапазон цен
    # Это прокси волатильности Паркинсона для нормирования качества тренда
    range_noise = LOG(high / low.replace(0.0, np.nan)).fillna(0.0)
    
    # 3. Рассчитываем многопериодное качество ценового пути (отношение доходности к шуму)
    horizons = (40, 80, 160)
    path_quality_blend = None
    
    for lag in horizons:
        # Кумулятивная доходность за выбранный горизонт
        cum_ret = px / px.shift(lag) - 1.0
        
        # Накопленный внутридневной шум за этот же период (длина пути)
        cum_range = TS_SUM(range_noise, lag)
        
        # Качество пути: штрафуем за хаотичные колебания при том же уровне доходности
        path_quality = cum_ret / (cum_range + 1e-5)
        
        # Кросс-секционный ранг для данного горизонта
        pq_rank = RANK(path_quality)
        
        # Объединяем оценки по разным горизонтам для устойчивости
        path_quality_blend = pq_rank if path_quality_blend is None else path_quality_blend + pq_rank
        
    # Среднее качество пути по всем горизонтам
    avg_path_quality = path_quality_blend / float(len(horizons))
    
    # 4. Рассчитываем среднесрочную связь цен и объемов (поддержка тренда ликвидностью)
    vol_price_corr = TS_CORR(ret, turn, 40).fillna(0.0)
    
    # 5. Синтезируем сигналы через сложение Z-оценок вместо деструктивного умножения
    # Это предотвращает подавление сильных сигналов одного фактора умеренными значениями другого
    combined_score = ZSCORE(RANK(avg_path_quality)) + ZSCORE(RANK(vol_price_corr))
    
    # 6. Применяем медленное сглаживание фактора EMA с периодом 45 дней
    # Данный шаг минимизирует оборачиваемость портфеля и снижает влияние транзакционных издержек
    smooth_factor = EMA(RANK(combined_score), 45)
    
    # Возвращаем финальные кросс-секционные ранги
    return RANK(smooth_factor)