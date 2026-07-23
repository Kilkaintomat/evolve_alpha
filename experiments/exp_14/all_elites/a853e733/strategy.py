from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, ZSCORE, EMA, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Извлекаем необходимые поля из панели
    close = panel["close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    
    # Находим отклонение закрытия от VWAP (VWAP Pressure)
    # Положительное отклонение означает силу покупателей внутри дня
    vwap_pressure = close / vwap.replace(0, np.nan) - 1.0
    
    # Сглаживаем давление за среднесрочный период и делим на волатильность
    # Это штрафует спекулятивные, высокорискованные всплески (высокий TS_STD)
    # и поощряет стабильные, тихие тренды (низкий TS_STD)
    smooth_pressure = TS_MEAN(vwap_pressure, 42)
    volatility = TS_STD(close.pct_change(), 42)
    
    # Отношение сигнал/риск (Risk-Adjusted Price Pressure)
    signal = smooth_pressure / volatility.replace(0, np.nan)
    
    # Ранжируем по сечению: сильное и стабильное давление закрытия относительно VWAP — выше рейтинг
    rank_signal = RANK(signal)
    
    # Применяем экспоненциальное сглаживание к рангам для радикального снижения turnover
    # Медленный фильтр позволяет удерживать позиции дольше, снижая транзакционные издержки
    final_signal = EMA(rank_signal, 21)
    
    return final_signal