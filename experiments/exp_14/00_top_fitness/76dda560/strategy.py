"""Synthesis of adjusted trend breakout, range-based volatility dampening, and overnight decomposition.

Measures the gap of adjusted close price relative to its 90-day moving average,
damped by an adjusted Parkinson-like high-low range volatility estimator to reward stable
and low-risk price expansions. It additionally incorporates overnight sentiment gaps
normalized by intraday ranges and applies EMA smoothing to suppress turnover.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import EMA, RANK, TS_MEAN, TS_STD, SHIFT, LOG


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Извлекаем основные ценовые ряды
    close = panel["close"].unstack("secid")
    adj_close = panel["adj_close"].unstack("secid")
    open_p = panel["open"].unstack("secid")
    high = panel["high"].unstack("secid")
    low = panel["low"].unstack("secid")
    
    # 2. Вычисляем коэффициент корректировки для устранения влияния сплитов на High/Low
    adj_factor = adj_close / close.replace(0, np.nan)
    adj_high = high * adj_factor
    adj_low = low * adj_factor
    
    # 3. Базовый долгосрочный тренд (90 дней) для стабильности удержания позиций
    trend_anchor = TS_MEAN(adj_close, 90)
    trend_gap = (adj_close / trend_anchor.replace(0, np.nan)) - 1.0
    
    # 4. Скорректированная оценка волатильности Parkinson (30 дней)
    hl_ratio = adj_high / adj_low.replace(0, np.nan)
    log_range = LOG(hl_ratio.where(hl_ratio > 0))
    vol_proxy = TS_MEAN(log_range, 30)
    
    # 5. Демпфирование отклонения тренда уровнем волатильности
    damped_trend = trend_gap / vol_proxy.where(vol_proxy > 0.001)
    
    # 6. Оценка ночного гэпа относительно внутридневного движения (overnight vs intraday)
    prev_adj_close = SHIFT(adj_close, 1)
    overnight_return = LOG(open_p * adj_factor) - LOG(prev_adj_close.replace(0, np.nan))
    intraday_return = LOG(adj_close) - LOG(open_p * adj_factor.replace(0, np.nan))
    
    # Объединяем трендовую составляющую с поправкой на дисбаланс ночного открытия
    # Ночной гэп часто имеет характер краткосрочного разворота при избыточной волатильности
    gap_sentiment = overnight_return - intraday_return
    
    # 7. Финальный синтезированный сигнал
    combined_signal = damped_trend - 0.5 * gap_sentiment
    
    # 8. Экспоненциальное сглаживание (30 дней) для подавления годового оборота
    smoothed_signal = EMA(combined_signal, 30)
    
    # Выходной ранг кросс-секции
    return RANK(smoothed_signal)