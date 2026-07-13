from __future__ import annotations

import pandas as pd

from helper import EMA, RANK, REGBETA, TS_RANK, TS_MEAN, SHIFT, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Извлекаем необходимые ценовые и объемные матрицы
    vwap = panel["vwap"].unstack("secid")
    mkt_ret = panel["mkt_ret"].groupby(level="begin").first()
    volume = panel["volume"].unstack("secid")
    open_price = panel["open"].unstack("secid")
    close_price = panel["close"].unstack("secid")
    
    # Вычисляем ежедневную доходность VWAP
    vwap_ret = vwap.pct_change(fill_method=None).fillna(0.0)
    
    # Оцениваем долгосрочную бету к рынку через REGBETA (250 бар)
    beta = REGBETA(vwap_ret, mkt_ret, 250)
    
    # Находим остаточную доходность (очищенную от рыночной беты) со сдвигом беты на 1 день
    beta_shifted = beta.shift(1)
    mkt_ret_copied = mkt_ret.to_frame().reindex(vwap_ret.index).iloc[:, 0]
    resid_ret = vwap_ret.sub(beta_shifted.mul(mkt_ret_copied, axis=0))
    
    # Восстанавливаем кумулятивный остаточный ценовой ряд через кумулятивную сумму (избегаем cumprod)
    resid_price = resid_ret.cumsum()
    
    # Нормируем объем через rolling TS_RANK за полугодие (120 дней) для подавления выбросов
    vol_rank_120 = TS_RANK(volume, 120)
    
    # Рассчитываем знак ночного гэпа (открытие относительно вчерашнего закрытия)
    prior_close = SHIFT(close_price, 1)
    overnight_gap = open_price - prior_close
    # Сглаживаем ночной гэп за 21 день для стабильности знака
    smoothed_gap = TS_MEAN(overnight_gap, 21)
    gap_direction = SIGN(smoothed_gap)
    
    blend = None
    horizons = (60, 90, 120, 180, 250)
    
    # Рассчитываем согласованность остаточных трендов на различных горизонтах
    for lag in horizons:
        # Отклонение остаточной цены от её скользящего среднего
        resid_ma = TS_MEAN(resid_price, lag)
        trend_dev = resid_price - resid_ma
        
        # Усиливаем тренд с помощью ранга объема и направления ночного гэпа
        # Это гибридизирует ценовую динамику с ликвидностью и микроструктурными разрывами
        conditioned_signal = trend_dev * vol_rank_120 * gap_direction
        
        # Кросс-секционный ранг сигнала на данном горизонте
        sig_rank = RANK(conditioned_signal)
        
        # Суммируем сигналы
        blend = sig_rank if blend is None else blend + sig_rank
        
    # Средний ранг по всем временным горизонтам
    avg_rank = blend / float(len(horizons))
    
    # Сглаживаем итоговый ранг с помощью EMA (40 дней), чтобы минимизировать оборачиваемость
    smoothed_factor = EMA(avg_rank, 40)
    
    # Возвращаем финальное кросс-секционное ранжирование
    return RANK(smoothed_factor)