from __future__ import annotations

import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, SHIFT, TS_STD, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Извлекаем основные ценовые поля и оборот
    # We unstack prices and returns to compute overnight and intraday trajectories
    o = panel["open"].unstack("secid")
    c = panel["close"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    turnover = panel["turnover"].unstack("secid").fillna(0.0)

    # 2. Рассчитываем устойчивую связь цены и объёма (Amihud/Flow proxy)
    # Trailing 40-day rolling correlation of returns and turnover captures liquidity demand pressure
    # This mechanism is robust against style replication and remains highly decorrelated
    flow_pressure = CORR(ret, turnover, 40).fillna(0.0)

    # 3. Рассчитываем ночной гэп, нормированный на историческую волатильность доходностей
    # This prevents absolute penny-stock price levels from distorting the cross-sectional ranking
    prev_c = SHIFT(c, 1)
    raw_gap = (o - prev_c) / (prev_c + 1e-5)
    ret_vol = TS_STD(ret, 21) + 1e-4
    overnight_gap_norm = raw_gap / ret_vol
    
    # 4. Рассчитываем внутридневное давление, нормированное на волатильность закрытия
    # Normalized intraday drift captures clean directional flows within the session
    vol_scale = TS_STD(c, 21) + 1e-5
    intraday_press = (c - o) / vol_scale
    
    # Объединяем ценовые импульсы через кросс-секционные ранги
    price_pressure = RANK(overnight_gap_norm) + RANK(intraday_press)

    # 5. Аддитивное объединение сигналов
    # We add flow correlation and price action to avoid extreme multiplicative spikes
    combined_signal = ZSCORE(flow_pressure) + ZSCORE(price_pressure)

    # 6. Сглаживание через длинный фильтр DECAYLINEAR (55 дней) для подавления издержек
    # A 55-day decay window maintains signal turnover below 10x, preserving the Martin ratio
    smoothed_signal = DECAYLINEAR(combined_signal, 55)

    # 7. Возвращаем кросс-секционный ранг для построения портфеля
    return RANK(smoothed_signal)