from __future__ import annotations

import pandas as pd
from helper import RANK, SIGN, DELTA, DECAYLINEAR, TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Извлекаем цены и нормированные объёмы (turnover = volume / shares outstanding)
    px = panel["adj_close"].unstack("secid")
    turnover = panel["turnover"].unstack("secid").fillna(0.0)

    # 2. Определяем знак долгосрочного и среднесрочного тренда
    # Это отсекает хаотичные дневные колебания рынка
    price_trend = SIGN(DELTA(px, 10))

    # 3. Рассчитываем накопленный приток ликвидности (Volume-Flow Proxy)
    # Умножаем знак тренда на текущую интенсивность торгов (отношение текущего оборота к среднему за 42 дня)
    avg_turnover = TS_MEAN(turnover, 42)
    relative_turnover = turnover / (avg_turnover + 1e-8)
    flow = price_trend * relative_turnover

    # 4. Сглаживаем сигнал с помощью длительного фильтра DECAYLINEAR (42 дня)
    # Медленный сигнал гарантирует низкий turnover книги и устойчивое удержание позиций
    slow_flow = DECAYLINEAR(flow, 42)

    # 5. Возвращаем кросс-секционный ранг очищенной от шума структуры потока
    return RANK(slow_flow)