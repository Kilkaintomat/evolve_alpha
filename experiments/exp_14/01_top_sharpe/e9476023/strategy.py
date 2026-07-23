from __future__ import annotations

import numpy as np
import pandas as pd

from helper import EMA, RANK, TS_MEAN, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Распаковка цен закрытия, открытия и базового долгосрочного тренда
    px_close = panel["adj_close"].unstack("secid")
    px_open = panel["open"].unstack("secid")
    
    # Длинная база тренда (90 дней) для устойчивости сигнала
    trend_anchor = TS_MEAN(px_close, 90)
    gap = (px_close / trend_anchor) - 1.0
    
    # 2. Оценка волатильности через сокращенное окно (15 дней) для быстрой реакции на риски
    hi = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    hl_ratio = hi / lo.where(lo > 0)
    log_range = np.log(hl_ratio.where(hl_ratio > 0))
    vol_proxy = TS_MEAN(log_range, 15) # Сокращено с 30 до 15
    
    # 3. Добавление ночной компоненты волатильности также на 15-дневном окне
    prev_close = SHIFT(px_close, 1)
    overnight_gap = (px_open / prev_close.where(prev_close > 0)) - 1.0
    overnight_vol = TS_MEAN(np.abs(overnight_gap), 15) # Сокращено с 30 до 15
    
    # 4. Учет ликвидности: Отношение текущего оборота к среднему 63-дневному
    turnover = panel["turnover"].unstack("secid")
    mean_turnover = TS_MEAN(turnover, 63)
    turnover_ratio = turnover / mean_turnover.where(mean_turnover > 0)
    
    # 5. Ранговое взаимодействие с учетом ликвидности
    # Поощряем сильный ликвидный тренд и наказываем за высокую суммарную волатильность
    trend_rank = RANK(gap) * RANK(turnover_ratio)
    vol_rank = RANK(vol_proxy + overnight_vol)
    interaction_signal = trend_rank - vol_rank
    
    # 6. Сглаживание через 18-дневный EMA для удержания оптимального баланса PnL и оборота
    smoothed_signal = EMA(interaction_signal, 18) # Изменено с 30 до 18
    
    # Возвращаем финальный кросс-секционный ранг
    return RANK(smoothed_signal)