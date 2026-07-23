from __future__ import annotations

import pandas as pd
from helper import RANK, ZSCORE, TS_MEAN, TS_STD, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Извлекаем скорректированную цену закрытия для построения тренда
    # Use adj_close for accurate total return-based price paths
    adj_close = panel["adj_close"].unstack("secid")
    
    # 2. Извлекаем коэффициент оборачиваемости (turnover)
    # Turnover scales volume by shares outstanding, mitigating absolute size distortions
    turnover = panel["turnover"].unstack("secid")
    
    # 3. Рассчитываем всплеск оборачиваемости (short-term vs medium-term)
    # We use a 10-day short window and 63-day baseline window to isolate unusual interest
    turnover_surge = TS_MEAN(turnover, 10) / TS_MEAN(turnover, 63)
    
    # 4. Рассчитываем тренд цены относительно её 90-дневной средней
    # A longer window captures persistent macro cycles over short-term noise
    ma_base = TS_MEAN(adj_close, 90)
    raw_gap = (adj_close - ma_base) / ma_base
    
    # 5. Масштабируем тренд по волатильности цены
    # Normalizing by TS_STD over 90 days penalizes speculative, high-volatility breakouts
    vol = TS_STD(adj_close, 90) / ma_base
    vol_scaled_trend = raw_gap / (vol + 0.001)
    
    # 6. Кросс-секционно стандартизируем оба компонента перед умножением
    # Standardizing bounds outlier influence and creates a symmetric, predictable distribution
    norm_trend = ZSCORE(vol_scaled_trend)
    norm_surge = ZSCORE(turnover_surge)
    
    # 7. Формируем интерактивный фактор
    # Positive surge on a steady uptrend gets highly positive rank; on a downtrend it is penalized
    conditioned_surge = norm_trend * norm_surge
    
    # 8. Финальное линейное сглаживание фактора (35 дней)
    # A 35-day decay window balances freshness of signal with low transaction costs
    smooth_factor = DECAYLINEAR(conditioned_surge, 35)
    
    # 9. Возвращаем кросс-секционный ранг
    return RANK(smooth_factor)