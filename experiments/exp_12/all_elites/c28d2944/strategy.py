from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_RANK, SHIFT, SIGN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Извлекаем базовые матрицы
    vwap = panel["vwap"].unstack("secid")
    volume = panel["volume"].unstack("secid")
    open_price = panel["open"].unstack("secid")
    close_price = panel["close"].unstack("secid")

    # Базовый объемный фильтр: средний объем за длительный период для нормирования
    long_vol_ma = TS_MEAN(volume, 120)
    # Отношение текущего объема к долгосрочному среднему (фильтр всплеска активности)
    vol_ratio = volume / long_vol_ma.where(long_vol_ma > 0)
    # Заменяем сырой всплеск на 60-дневный временной ранг для подавления выбросов и снижения оборачиваемости
    vol_surge_rank = TS_RANK(vol_ratio, 60)

    # Рассчитываем знак ночного гэпа (текущее открытие относительно вчерашнего закрытия)
    prior_close = SHIFT(close_price, 1)
    overnight_gap = open_price - prior_close
    # Сглаживаем ночной гэп за 21 день для стабильности знака
    smoothed_gap = TS_MEAN(overnight_gap, 21)
    gap_direction = SIGN(smoothed_gap)

    blend = None
    horizons = (60, 90, 120, 180, 250)

    # Расчет согласованности трендов по медленным горизонтам
    for lag in horizons:
        # Отклонение VWAP от своего скользящего среднего
        vwap_ma = TS_MEAN(vwap, lag)
        trend_dev = vwap / vwap_ma.where(vwap_ma > 0) - 1.0

        # Усиливаем тренды, подтвержденные стабильным объемом и направлением ночных гэпов
        conditioned_signal = trend_dev * vol_surge_rank * gap_direction

        # Получаем кросс-секционный ранг сигнала
        sig_rank = RANK(conditioned_signal)

        # Суммируем сигналы со всех горизонтов
        blend = sig_rank if blend is None else blend + sig_rank

    # Возвращаем средний ранг по всем горизонтам
    return blend / float(len(horizons))