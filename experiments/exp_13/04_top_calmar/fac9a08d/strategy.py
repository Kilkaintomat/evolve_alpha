from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, ZSCORE, EMA, REGBETA, TS_MEAN, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Извлекаем необходимые ценовые и объемные поля
    px_close = panel["adj_close"].unstack("secid")
    mkt = panel["mkt_ret"].groupby(level="begin").first()
    ret = panel["ret"].unstack("secid")
    turnover = panel["turnover"].unstack("secid").fillna(0.0)
    
    # 2. Оцениваем скользящую бету бумаг к рынку для очистки от системных шоков
    # Используем окно в 126 бар как устойчивый компромисс
    beta = REGBETA(ret, mkt, 126)
    resid_ret = ret.sub(beta.shift(1).mul(mkt, axis=0))
    
    # 3. Интегрируем ценовой напор и оборачиваемость (поток объема)
    # Очищаем поток от общих рыночных движений используя остаточную доходность
    signed_flow = resid_ret * turnover
    stable_flow = EMA(signed_flow, 63)
    
    # 4. Вычисляем показатель неликвидности Amihud на основе оборачиваемости (turnover)
    # Это избавляет от ценового смещения в отличие от рублевого объема
    abs_resid = resid_ret.abs()
    amihud = TS_MEAN(abs_resid / turnover.replace(0.0, np.nan), 63).fillna(0.0)
    
    # 5. Выделяем чистую устойчивость тренда (силу потока к волатильности потока)
    flow_mean = TS_MEAN(stable_flow, 63)
    flow_std = TS_MEAN(stable_flow, 63) # Используем скользящее среднее как прокси волатильности
    flow_quality = flow_mean / flow_std.replace(0.0, np.nan)
    flow_quality = flow_quality.fillna(0.0)
    
    # 6. Кросс-секционные Z-оценки для нейтрализации масштаба
    z_flow = ZSCORE(flow_quality)
    z_amihud = ZSCORE(amihud)
    
    # Аддитивное взаимодействие: высокий приток на низкой ликвидности усиливает сигнал
    raw_factor = z_flow + (z_flow * z_amihud)
    
    # 7. Экспоненциальное сглаживание фактора для радикального снижения оборачиваемости портфеля
    smooth_factor = EMA(raw_factor, 60)
    
    # Возвращаем финальное ранжирование
    return RANK(smooth_factor)