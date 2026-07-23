"""Multi-horizon Trend & Liquidity Interaction Factor (Adaptive Mutation of Parent 2). 

Combines volume-weighted price pressure (close/vwap) with Amihud illiquidity. 
Normalizes both components cross-sectionally before multiplying to prevent outliers from distorting rankings.
Fits within the low-turnover framework by using long EMAs.
"""
from __future__ import annotations

import pandas as pd 
import numpy as np

from helper import RANK, SIGN, DELTA, TS_MEAN, EMA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Извлекаем необходимые ценовые и объемные поля
    px_close = panel["adj_close"].unstack("secid")             # Скорректированная цена закрытия
    vwap = panel["vwap"].unstack("secid").fillna(px_close)     # Средневзвешенная цена (заменяем нули закрытием)
    turnover = panel["turnover"].unstack("secid").fillna(0.0)   # Оборачиваемость 
    val = panel["value"].unstack("secid")                       # Рублевый оборот
    
    # 2. Вычисляем внутридневной напор цены (цена закрытия относительно vwap) 
    # Это характеризует давление покупателей к концу сессии
    px_pressure = (px_close - vwap) / vwap.replace(0.0, np.nan)
    px_pressure = px_pressure.fillna(0.0)
    
    # 3. Накапливаем поток объема с учетом знака ценового давления
    # Используем EMA с периодом 63 дня вместо неограниченного cumsum для стабильности
    signed_flow = SIGN(px_pressure) * turnover
    stable_flow = EMA(signed_flow, 63)
    
    # Вычисляем медленный тренд накопленного объема за 63 дня
    flow_slope = DELTA(stable_flow, 63)
    
    # 4. Вычисляем показатель неликвидности Amihud (абсолютная доходность на оборот)
    prev_close = SHIFT(px_close, 1)
    abs_ret = (px_close - prev_close).abs() / prev_close.fillna(1.0)
    # Сглаживаем за 63 дня для стабильности оценки неликвидности
    amihud = TS_MEAN(abs_ret / val.replace(0.0, np.nan), 63).fillna(0.0)
    
    # 5. Кросс-секционная нейтрализация масштаба перед умножением компонентов
    # Ранжируем обе метрики отдельно, чтобы исключить влияние выбросов
    rank_slope = RANK(flow_slope)
    rank_amihud = RANK(amihud)
    
    # Бумаги с сильным накоплением на фоне низкой ликвидности (высокий Amihud) имеют скрытый спрос
    raw_factor = rank_slope * rank_amihud
    
    # Сглаживаем итоговый фактор экспоненциальной скользящей средней для минимизации оборота портфеля
    smooth_factor = EMA(raw_factor, 40)
    
    # Возвращаем финальный кросс-секционный ранг
    return RANK(smooth_factor)