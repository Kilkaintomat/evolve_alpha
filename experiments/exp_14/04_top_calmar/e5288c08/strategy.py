from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA, SHIFT, TS_STD, TS_MEAN, LOG


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Извлекаем основные ценовые, объемные и рыночные поля
    # Использование скорректированных цен критически важно для корректного расчета доходностей
    c = panel["adj_close"].unstack("secid")
    o = panel["open"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt = panel["mkt_ret"].groupby(level="begin").first()

    # 2. Очищенный от рыночного шума низко-бета фактор (квартальное окно 63 бара)
    # Позволяет стабильно зарабатывать на неэффективности высокорискованных акций
    beta = REGBETA(ret, mkt, 63)
    low_beta_rank = -ZSCORE(beta)

    # 3. Стабильный ночной гэп через логарифмическую разность цен
    # Это устраняет математическую нестабильность деления на малые цены дешевых акций
    prev_c = SHIFT(c, 1)
    overnight_gap = LOG(o) - LOG(prev_c)
    overnight_gap_norm = ZSCORE(overnight_gap)

    # 4. Внутридневное давление покупателей относительно VWAP (микроструктурный сигнал)
    # Показывает, закрылась ли акция сильнее средней средневзвешенной цены дня
    vol_c = TS_STD(c, 21)
    vwap_pressure = (c - vwap) / (vol_c + 1e-5)
    vwap_pressure_norm = ZSCORE(vwap_pressure)

    # 5. Импульс оборота (отношение краткосрочной ликвидности к долгосрочной)
    # Рост оборота указывает на институциональный интерес и сильные ценовые движения
    val_surge = TS_MEAN(val, 5) / (TS_MEAN(val, 63) + 1e-5)
    val_surge_norm = RANK(val_surge)

    # 6. Интеграция объемного импульса с направлением внутридневного давления
    # Сигнал усиливается, когда взрывной оборот сопровождается закрытием выше VWAP
    signed_liquidity_flow = val_surge_norm * vwap_pressure_norm

    # 7. Объединение независимых альфа-источников через Z-Score
    # Комбинируем низкую бету, ночной разрыв и проторгованный объемный поток
    combined_signal = ZSCORE(low_beta_rank) + ZSCORE(overnight_gap_norm) + ZSCORE(signed_liquidity_flow)

    # 8. Сглаживание через длинный фильтр DECAYLINEAR (63 дня)
    # Радикально снижает оборачиваемость портфеля, сохраняя долгосрочную предиктивную силу
    smoothed_signal = DECAYLINEAR(combined_signal, 63)

    # 9. Итоговое кросс-секционное ранжирование
    return RANK(smoothed_signal)