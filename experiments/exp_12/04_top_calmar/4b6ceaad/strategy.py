"""Multi-Horizon Beta-Residualized VWAP Trend Agreement with Non-Linear Volume Conditioning.

This factor isolates idiosyncratic trend signals by calculating VWAP deviations from
their rolling means, beta-residualizing the returns, and weighting them by a smooth, 
bound-controlled volume surge rank. This controls tail outliers and lowers turnover.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, REGBETA, TS_MEAN, TS_RANK


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Извлекаем ценные ценовые и объемные ряды
    vwap = panel["vwap"].unstack("secid")
    volume = panel["volume"].unstack("secid")
    mkt = panel["mkt_ret"].groupby(level="begin").first()
    
    # Находим средний долгосрочный объем для нормирования текущего притока
    long_vol_ma = TS_MEAN(volume, 120)
    raw_vol_surge = volume / long_vol_ma.where(long_vol_ma > 0)
    
    # Ограничиваем выбросы объема: переводим сырой всплеск в локальный ранг за квартал (63 бара)
    # Это устраняет проблему экстремальных аномальных сделок
    vol_surge_rank = TS_RANK(raw_vol_surge, 63)

    # Рассчитываем бету VWAP относительно рынка для нейтрализации общих движений
    # Используем долгосрочное окно 250 дней для стабильности коэффициентов
    vwap_ret = vwap.pct_change(1)
    beta = REGBETA(vwap_ret, mkt, 250)
    
    # Очищаем доходности от рыночного бета-компонента
    resid_ret = vwap_ret.sub(beta.shift(1).mul(mkt, axis=0))
    
    # Восстанавливаем кумулятивный чистый ценовой ряд для расчета скользящих средних
    resid_price = resid_ret.cumsum() 

    blend = None
    horizons = (60, 120, 180, 250)

    # Считаем согласованность трендов на среднесрочных и медленных горизонтах
    for lag in horizons:
        # Отклонение остаточной цены от своего скользящего среднего
        price_ma = TS_MEAN(resid_price, lag)
        trend_dev = resid_price - price_ma
        
        # Обуславливаем тренд нелинейным рангом объема
        conditioned_signal = trend_dev * vol_surge_rank
        
        # Получаем кросс-секционный ранг данного горизонта
        sig_rank = RANK(conditioned_signal)
        
        # Аккумулируем оценки по всем горизонтам
        blend = sig_rank if blend is None else blend + sig_rank

    # Возвращаем усредненный финальный ранг (сглаженный кросс-секционный скор)
    return blend / float(len(horizons))