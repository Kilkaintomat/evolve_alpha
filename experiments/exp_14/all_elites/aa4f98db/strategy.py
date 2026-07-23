from __future__ import annotations

import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, SHIFT, TS_STD, TS_MEAN, LOG, SIGN, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Извлекаем основные ценовые, объемные и оборотные поля
    # Использование скорректированных цен критически важно для корректного расчета доходностей
    c = panel["adj_close"].unstack("secid")
    o = panel["open"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")
    ret = panel["ret"].unstack("secid")

    # 2. Компонент 1: Всплеск оборачиваемости (Parent 1) с фильтрацией направления тренда
    # Положительные всплески на растущем тренде ранжируются высоко, на падающем тренде — низко
    turnover_surge = TS_MEAN(turnover, 10) / (TS_MEAN(turnover, 63) + 1e-5)
    trend_sign = SIGN(DECAYLINEAR(DELTA(c, 21), 10))
    conditioned_surge = ZSCORE(turnover_surge * trend_sign)

    # 3. Компонент 2: Ночной гэп через логарифмическую разность цен (Parent 2)
    # Это устраняет математическую нестабильность деления на малые цены дешевых акций
    prev_c = SHIFT(c, 1)
    overnight_gap = LOG(o) - LOG(prev_c)
    overnight_gap_norm = ZSCORE(overnight_gap)

    # 4. Компонент 3: Внутридневное давление покупателей относительно VWAP
    # Нормализуем по волатильности доходностей (ret) вместо волатильности цен для защиты от масштабного шума
    vol_ret = TS_STD(ret, 21)
    vwap_pressure = (c - vwap) / (c * vol_ret + 1e-5)
    vwap_pressure_norm = ZSCORE(vwap_pressure)

    # 5. Объединение независимых альфа-источников через Z-Score
    # Смешиваем трендовую ликвидность, ночной риск-премиум и внутридневное давление покупателей
    combined_signal = conditioned_surge + overnight_gap_norm + vwap_pressure_norm

    # 6. Сглаживание через длинный фильтр DECAYLINEAR (63 дня) для минимизации транзакционных издержек
    smoothed_signal = DECAYLINEAR(combined_signal, 63)

    # 7. Итоговое кросс-секционное ранжирование
    return RANK(smoothed_signal)