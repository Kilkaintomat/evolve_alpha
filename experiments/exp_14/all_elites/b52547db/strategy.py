from __future__ import annotations

import pandas as pd

from helper import RANK, SIGN, DELTA, DECAYLINEAR, TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Извлекаем цены закрытия и рублевый оборот по акциям
    px = panel["adj_close"].unstack("secid")          # скорректированные цены
    val = panel["value"].unstack("secid")              # рублевый оборот

    # 2. Рассчитываем импульс рублевого объема: отношение краткосрочного среднего к долгосрочному
    val_surge_raw = TS_MEAN(val, 5) / TS_MEAN(val, 63)

    # 3. Нормируем импульс объема кросс-секционно через RANK, убирая выбросы
    val_surge_norm = RANK(val_surge_raw)

    # 4. Формируем более стабильный трендовый фильтр цен за 10 дней
    trend_sign = SIGN(DELTA(px, 10))

    # 5. Умножаем нормированный импульс объема на направление тренда
    signed_surge = trend_sign * val_surge_norm

    # 6. Применяем медленный 63-дневный линейный распад для снижения оборачиваемости (turnover)
    smoothed_factor = DECAYLINEAR(signed_surge, 63)

    # 7. Финальное кросс-секционное ранжирование
    return RANK(smoothed_factor)