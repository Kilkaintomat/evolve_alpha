from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MAX, TS_STD, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Извлекаем скорректированные цены закрытия и VWAP
    px = panel["adj_close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    
    # Оцениваем бету к рынку по скользящему окну в 63 дня
    beta = REGBETA(ret, mkt_ret, 63)
    
    # Строим очищенный от рыночного шума (residual) ценовой ряд
    # Вычитаем вклад рыночной беты из доходности бумаги
    res_ret = ret - beta * mkt_ret
    res_px = (1.0 + res_ret.fillna(0.0)).cumprod()
    
    # Вычисляем близость к 52-недельному максимуму на очищенных ценах
    # Использование 252-дневного окна отражает классический якорь (George-Hwang 2004)
    rolling_max = TS_MAX(res_px, 252)
    distance = rolling_max - res_px
    
    # Нормируем расстояние на волатильность остаточной доходности (63 дня)
    vol = TS_STD(res_ret, 63)
    vol_adj_prox = (rolling_max - distance) / (vol + 0.001)
    
    # Сглаживаем сигнал с помощью EMA(63), чтобы уменьшить оборачиваемость (turnover)
    # Позволяет сохранить силу сигнала и уменьшить дневной шум в реаллокациях
    smooth_prox = EMA(vol_adj_prox, 63)
    
    # Возвращаем кросс-секционный ранг сглаженного фактора
    return RANK(smooth_prox)