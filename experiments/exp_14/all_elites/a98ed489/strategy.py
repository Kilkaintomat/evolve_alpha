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
    
    # 2. Оценка волатильности через истинный диапазон High/Low
    hi = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    hl_ratio = hi / lo.where(lo > 0)
    log_range = np.log(hl_ratio.where(hl_ratio > 0))
    vol_proxy = TS_MEAN(log_range, 30)
    
    # 3. Добавление ночной компоненты волатильности / гэпа (open_t / close_t-1)
    prev_close = SHIFT(px_close, 1)
    overnight_gap = (px_open / prev_close.where(prev_close > 0)) - 1.0
    overnight_vol = TS_MEAN(np.abs(overnight_gap), 30)
    
    # 4. Ранговое взаимодействие (Rank subtraction) вместо деления во избежание выбросов
    # Мы поощряем сильный тренд (высокий ранг gap) и наказываем высокую волатильность (низкий ранг vol)
    trend_rank = RANK(gap)
    vol_rank = RANK(vol_proxy + overnight_vol)
    interaction_signal = trend_rank - vol_rank
    
    # 5. Сглаживание итоговой матрицы через 30-дневный EMA для подавления шума и транзакционных издержек
    smoothed_signal = EMA(interaction_signal, 30)
    
    # Возвращаем финальный кросс-секционный ранг
    return RANK(smoothed_signal)