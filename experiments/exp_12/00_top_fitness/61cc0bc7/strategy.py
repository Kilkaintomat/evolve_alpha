from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, TS_MEAN, TS_RANK, SHIFT, SIGN, DECAYLINEAR, LOG, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Извлекаем базовые матрицы
    vwap = panel["vwap"].unstack("secid")
    volume = panel["volume"].unstack("secid")
    open_price = panel["open"].unstack("secid")
    close_price = panel["close"].unstack("secid")
    high_price = panel["high"].unstack("secid")
    low_price = panel["low"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    ret = panel["ret"].unstack("secid")

    # Базовый объемный фильтр: средний объем за длительный период для нормирования
    # Мы сглаживаем объем заранее, чтобы сократить транзакционный шум на входе
    long_vol_ma = TS_MEAN(volume, 120)
    vol_ratio = volume / long_vol_ma.where(long_vol_ma > 0)
    # Применяем кросс-секционный ранг вместо временного для стабильности
    vol_surge_rank = RANK(TS_MEAN(vol_ratio, 20))

    # Оценка внутридневного диапазона (волатильность Паркинсона)
    hl_ratio = LOG(high_price / low_price.where(low_price > 0))
    smoothed_hl = TS_MEAN(hl_ratio, 21)
    # Переводим в кросс-секционный ранг низкой волатильности (чем меньше волатильность, тем выше ранг)
    low_vol_regime = RANK(1.0 / (smoothed_hl + 1e-8))

    # Оценка направления ночного гэпа, сглаженная за 21 день
    prior_close = SHIFT(close_price, 1)
    overnight_gap = LOG(open_price / prior_close.where(prior_close > 0))
    smoothed_gap = TS_MEAN(overnight_gap, 21)
    gap_direction = SIGN(smoothed_gap)

    blend = None
    # Медленные и стабильные горизонты для исключения шума
    horizons = (60, 90, 120, 180)

    for lag in horizons:
        # Вычисляем бету к рынку для очистки тренда от общих движений индекса МосБиржи
        beta = REGBETA(ret, mkt_ret, lag)
        # Сдвигаем на 1 день для детерминированности и исключения заглядывания
        beta_clean = SHIFT(beta, 1)
        
        # Находим тренд отклонения VWAP
        vwap_ma = TS_MEAN(vwap, lag)
        trend_dev = vwap / vwap_ma.where(vwap_ma > 0) - 1.0
        
        # Очищаем тренд от влияния общерыночного бета-движения
        residual_trend = trend_dev - beta_clean * TS_MEAN(mkt_ret, lag)

        # Мультипликативно кондиционируем сигнал на объемные импульсы, волатильность и гэпы
        conditioned_signal = residual_trend * vol_surge_rank * gap_direction * low_vol_regime

        # Кросс-секционный ранг на текущем горизонте
        sig_rank = RANK(conditioned_signal)

        # Суммируем сигналы по всем горизонтам
        blend = sig_rank if blend is None else blend + sig_rank

    # Средний объединенный ранг по всем горизонтам
    blended_rank = blend / float(len(horizons))

    # Применяем экспоненциальное сглаживание с окном 45 дней для подавления шума и удержания оборота в пределах лимитов
    final_smooth_rank = EMA(blended_rank, 45)

    # Финальный кросс-секционный ранг
    return RANK(final_smooth_rank)