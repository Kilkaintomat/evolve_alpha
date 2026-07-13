from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, TS_MEAN, TS_RANK, SHIFT, SIGN, DECAYLINEAR, LOG, TS_STD


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Извлекаем базовые матрицы
    vwap = panel["vwap"].unstack("secid")
    volume = panel["volume"].unstack("secid")
    open_price = panel["open"].unstack("secid")
    close_price = panel["close"].unstack("secid")
    high_price = panel["high"].unstack("secid")
    low_price = panel["low"].unstack("secid")

    # Базовый объемный фильтр: средний объем за длительный период для нормирования
    long_vol_ma = TS_MEAN(volume, 120)
    # Отношение текущего объема к долгосрочному среднему (всплеск активности)
    vol_ratio = volume / long_vol_ma.where(long_vol_ma > 0)
    # Заменяем сырой всплеск на 60-дневный временной ранг для подавления выбросов
    vol_surge_rank = TS_RANK(vol_ratio, 60)

    # Оценка внутридневного диапазона (аналог волатильности Паркинсона)
    # Используем логарифм отношения High/Low для оценки неопределенности
    hl_ratio = LOG(high_price / low_price.where(low_price > 0))
    smoothed_hl = TS_MEAN(hl_ratio, 21)
    # Низкая волатильность повышает надежность тренда
    low_vol_regime = 1.0 - TS_RANK(smoothed_hl, 60)

    # Направление ночного гэпа, стабилизированное за 21 день
    prior_close = SHIFT(close_price, 1)
    overnight_gap = open_price - prior_close
    smoothed_gap = TS_MEAN(overnight_gap, 21)
    gap_direction = SIGN(smoothed_gap)

    blend = None
    # Используем набор медленных горизонтов для устойчивости тренда
    horizons = (60, 90, 120, 180, 250)

    for lag in horizons:
        # Отклонение VWAP от своего скользящего среднего
        vwap_ma = TS_MEAN(vwap, lag)
        trend_dev = vwap / vwap_ma.where(vwap_ma > 0) - 1.0

        # Сигнал, взвешенный на объемный сурж, низкую волатильность и направление гэпа
        conditioned_signal = trend_dev * vol_surge_rank * gap_direction * low_vol_regime

        # Кросс-секционный ранг
        sig_rank = RANK(conditioned_signal)

        # Суммируем сигналы со всех горизонтов
        blend = sig_rank if blend is None else blend + sig_rank

    # Нормируем объединенный сигнал
    blended_rank = blend / float(len(horizons))

    # Фильтруем шум: применяем линейное сглаживание к результату для снижения оборота
    final_smooth_rank = DECAYLINEAR(blended_rank, 21)

    # Возвращаем финальный кросс-секционный ранг
    return RANK(final_smooth_rank)