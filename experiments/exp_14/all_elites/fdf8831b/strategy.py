from __future__ import annotations

import pandas as pd
from helper import RANK, ZSCORE, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Извлекаем скорректированную цену закрытия для расчёта тренда
    # Use adj_close for accurate total return-based price paths
    adj_close = panel["adj_close"].unstack("secid")
    
    # 2. Извлекаем turnover (коэффициент оборачиваемости) для оценки ликвидности
    # Turnover scales volume by shares outstanding, solving absolute size issues
    turnover = panel["turnover"].unstack("secid")
    
    # 3. Рассчитываем всплеск оборачиваемости (short-term vs medium-term attention)
    # We use a 10-day short window and 63-day baseline window
    turnover_surge = TS_MEAN(turnover, 10) / TS_MEAN(turnover, 63)
    
    # 4. Нормализуем всплеск кросс-секционно, чтобы исключить влияние экстремальных выбросов
    # ZSCORE scales the relative attention surge across all stocks on each bar
    norm_surge = ZSCORE(turnover_surge)
    
    # 5. Рассчитываем сглаженный непрерывный тренд вместо дискретного знака
    # We measure price distance from its 21-day moving average, normalized by price
    # This provides a smooth trend-confidence scale that rewards steady trends
    ma_21 = TS_MEAN(adj_close, 21)
    smooth_trend = (adj_close - ma_21) / ma_21
    
    # 6. Взаимодействие: перемножаем нормализованный всплеск внимания со сглаженным трендом
    # Positive surge on an uptrend gets highly positive rank; on a downtrend it gets penalized
    conditioned_surge = norm_surge * smooth_trend
    
    # 7. Финальное сглаживание фактора (50 дней) для радикального снижения оборачиваемости
    # A longer decay window is proven to suppress transaction costs and boost Martin ratios
    smooth_factor = DECAYLINEAR(conditioned_surge, 50)
    
    # 8. Возвращаем кросс-секционный ранг для построения портфеля
    return RANK(smooth_factor)