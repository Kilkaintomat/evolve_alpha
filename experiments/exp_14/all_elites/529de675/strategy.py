from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, ZSCORE, DECAYLINEAR, SHIFT, LOG, TS_STD, TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Извлекаем сырые ценовые и объемные поля из панели
    o = panel["open"].unstack("secid")
    c = panel["close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    volume = panel["volume"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")

    # 2. Масштабно-инвариантный ночной гэп через разность логарифмов
    # Предотвращает выбросы дешевых бумаг и избавляет от деления на малые числа
    prev_c = SHIFT(c, 1)
    overnight_gap = LOG(o) - LOG(prev_c)

    # 3. Внутридневное давление покупателей относительно VWAP (ликвидная оценка)
    # Показывает, насколько закрытие выше средней цены сделок за день
    vwap_spread = LOG(c) - LOG(vwap)

    # 4. Фактор ликвидности и оборота: нормированный оборот акций
    # Аномалия низкой ликвидности / затухания аномальной активности
    turnover_std = TS_STD(turnover, 21)
    turnover_normalized = (turnover - TS_MEAN(turnover, 21)) / (turnover_std + 1e-5)

    # 5. Сложение Z-оценок независимых ортогональных сигналов
    # Предотвращает доминирование одного признака над другими
    liq_pressure = ZSCORE(vwap_spread) - ZSCORE(turnover_normalized)
    total_pressure = ZSCORE(overnight_gap) + ZSCORE(liq_pressure)

    # 6. Медленное сглаживание фильтром DECAYLINEAR (63 дня)
    # Эффективно снижает годовой оборот портфеля (turnover) и повышает чистый Martin ratio
    smoothed_signal = DECAYLINEAR(total_pressure, 63)

    return RANK(smoothed_signal)