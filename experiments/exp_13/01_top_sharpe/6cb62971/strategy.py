from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, ZSCORE, TS_MEAN, TS_SUM, DECAYLINEAR, TS_CORR, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Извлекаем необходимые ценовые и объемные поля
    px = panel["adj_close"].unstack("secid")          # Скорректированная цена закрытия
    op = panel["open"].unstack("secid")               # Цена открытия
    cl = panel["close"].unstack("secid")              # Сырая цена закрытия
    high = panel["high"].unstack("secid")              # Дневной максимум
    low = panel["low"].unstack("secid")                # Дневной минимум
    ret = panel["ret"].unstack("secid")                # Дневная доходность
    turn = panel["turnover"].unstack("secid")          # Оборачиваемость
    
    # 2. Вымеряем внутридневной шум (размах high/low через логарифм)
    # Позволяет оценить ширину шумового канала независимо от номинала цены
    range_noise = LOG(high / low.replace(0.0, np.nan)).fillna(0.0)
    
    # 3. Рассчитываем качество тренда на горизонтах (21, 40, 63)
    # Более гибкие окна повышают чувствительность к новым режимам
    horizons = (21, 40, 63)
    path_quality_blend = None
    
    for lag in horizons:
        # Доходность за период
        cum_ret = px / px.shift(lag) - 1.0
        
        # Накопленный внутридневной шум (длина пути цены)
        cum_range = TS_SUM(range_noise, lag)
        
        # Качество пути: награждаем стабильный рост без лишней волатильности
        path_quality = cum_ret / (cum_range + 1e-5)
        
        # Нормализуем кросс-секционно
        pq_zscore = ZSCORE(path_quality)
        
        path_quality_blend = pq_zscore if path_quality_blend is None else path_quality_blend + pq_zscore
        
    avg_path_quality = path_quality_blend / float(len(horizons))
    
    # 4. Вычисляем overnight и intraday компоненты для фильтрации институциональных потоков
    # Ночной гэп (open / close[t-1])
    overnight_ret = op / cl.shift(1).replace(0.0, np.nan) - 1.0
    # Внутридневной ход (close / open)
    intraday_ret = cl / op.replace(0.0, np.nan) - 1.0
    
    # Сглаженный за 21 день перекос в сторону институционального (ночного) спроса
    gap_ratio = TS_MEAN(overnight_ret, 21) / (TS_MEAN(LOG(1.0 + intraday_ret.abs()), 21) + 1e-5)
    
    # 5. Вычисляем корреляцию объема и цены как подтверждение институционального спроса
    vol_price_corr = TS_CORR(ret, turn, 40)
    
    # 6. Аддитивно-мультипликативная комбинация: качество тренда усиливается ночным гэпом и подтверждается объемами
    conditioned_signal = ZSCORE(avg_path_quality) * ZSCORE(gap_ratio).clip(-3.0, 3.0) + ZSCORE(vol_price_corr)
    
    # 7. Медленное линейное сглаживание DECAYLINEAR (30 дней) для снижения оборачиваемости и удержания позиций
    factor = DECAYLINEAR(RANK(conditioned_signal), 30)
    
    # Возвращаем финальный ранг для построения портфеля
    return RANK(factor)