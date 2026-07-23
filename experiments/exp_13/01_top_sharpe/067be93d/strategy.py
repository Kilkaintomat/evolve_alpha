from __future__ import annotations

import pandas as pd
from helper import RANK, SIGN, DELTA, TS_MEAN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Извлекаем цены и нормированную оборачиваемость (turnover = volume / shares outstanding)
    px = panel["adj_close"].unstack("secid")
    turn = panel["turnover"].unstack("secid").fillna(0.0)

    # 2. Накопление оборачиваемости с учётом знака дневного движения (аналог OBV на базе turnover)
    # Это устраняет размерное смещение крупных компаний и нормирует объёмный поток
    signed_turn = SIGN(DELTA(px, 1)) * turn
    obv_turn = signed_turn.cumsum()

    # 3. Находим наклон накопленной оборачиваемости за среднесрочный период (63 бара ~ 3 месяца)
    # Делим на историческое среднее оборачиваемости за 126 баров для масштабирования
    denom = TS_MEAN(turn, 126).fillna(1e-6)
    slope = DELTA(obv_turn, 63) / (63.0 * denom)

    # 4. Применяем медленное EMA-сглаживание (63 бара) для радикального снижения оборачиваемости портфеля
    slow_slope = EMA(slope, 63)

    # 5. Возвращаем кросс-секционный ранг: устойчивый приток объёма в рост находится наверху
    return RANK(slow_slope)