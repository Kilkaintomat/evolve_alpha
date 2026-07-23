"""Adaptive Hybrid: Normalized Volume Flow & Volatility Interaction.

This factor combines normalized On-Balance Volume (OBV) flows with daily turnover-ratio
and high-low range volatility. By scaling cumulative sign-volume with a relative
liquidity baseline and dividing by range volatility, we capture high-quality,
low-dispersion institutional accumulation with low turnover.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import RANK, SIGN, DELTA, TS_MEAN, TS_MAX, TS_MIN, EMA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Извлекаем необходимые ценовые и объемные поля
    px = panel["adj_close"].unstack("secid")             # скорректированные цены закрытия
    hi = panel["high"].unstack("secid")                  # максимумы для оценки волатильности
    lo = panel["low"].unstack("secid")                   # минимумы для оценки волатильности
    raw_vol = panel["volume"].unstack("secid")           # сырой проторгованный объем
    turnover = panel["turnover"].unstack("secid")        # коэффициент оборачиваемости

    # 2. Нормируем объём локальным средним значением во избежание структурного перекоса крупных компаний
    vol_norm = raw_vol / TS_MEAN(raw_vol, 63).replace(0.0, np.nan)
    
    # 3. Рассчитываем модифицированный OBV на основе нормированного объема и относительного оборота
    px_change = DELTA(px, 1)
    signed_flow = SIGN(px_change) * vol_norm.fillna(0.0) * turnover.fillna(0.0)
    obv_mod = signed_flow.cumsum()                       # кумулятивный приток, защищенный от заглядывания вперед

    # 4. Рассчитываем долгосрочный наклон притока (63-дневный шаг для снижения оборачиваемости)
    flow_trend = DELTA(obv_mod, 63)

    # 5. Оцениваем диапазонную волатильность (high-low размах) для нормирования на неустойчивость
    hl_range = (hi - lo) / lo.replace(0.0, np.nan)
    smooth_volatility = TS_MEAN(hl_range, 63).replace(0.0, np.nan)

    # 6. Взаимодействие притока и волатильности: ищем накопление на низком/контролируемом риске
    accumulation_factor = flow_trend / smooth_volatility

    # 7. Финальное сглаживание экспоненциальной средней для радикального уменьшения комиссии
    stable_factor = EMA(accumulation_factor, 21)

    # 8. Кросс-секционное ранжирование
    return RANK(stable_factor)