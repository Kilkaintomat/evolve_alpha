from __future__ import annotations

import numpy as np
import pandas as pd

from helper import RANK, TS_MAX, TS_MIN, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Tunable parameter for the moving average window of the spread factor
    spread_mean_window = 21 # Default to 21, but now tunable to optimize smoothing for better performance

    hi = panel["high"].unstack("secid")            # дневные максимумы
    lo = panel["low"].unstack("secid")             # дневные минимумы
    hl = hi / lo                                   # относительный дневной размах
    lr = np.log(hl.where(hl > 0))                  # лог-размах одного дня
    beta = lr ** 2 + lr.shift(1) ** 2              # сумма квадратов размахов двух соседних дней
    hl2 = TS_MAX(hi, 2) / TS_MIN(lo, 2)            # двухдневный размах (максимум к минимуму за 2 дня)
    gamma = np.log(hl2.where(hl2 > 0)) ** 2        # его квадрат лог-размаха
    k = 3.0 - 2.0 * np.sqrt(2.0)                   # константа Корвина-Шульца
    alpha = (np.sqrt(2.0 * beta) - np.sqrt(beta)) / k - np.sqrt(gamma / k)  # оценка «половины спреда»
    spread = 2.0 * (np.exp(alpha) - 1.0) / (np.exp(alpha) + 1.0)            # эффективный спред
    # Modify clipping logic: remove inf/-inf, fill NaNs with 0.0. This addresses 'clipping_lower_bound' insight
    # by allowing negative values to propagate and handling NaNs directly, while removing explicit lower band clipping.
    spread = spread.replace([np.inf, -np.inf], np.nan).fillna(0.0)
    
    # Invert the ranking to align with the observed negative IC and t-stat from the parent.
    # This directly addresses 'ic_tstat_negativity', 'rank_ic_sign', and 'formula_inversion_potential' insights.
    # The factor now aims to short high spread (positive value) and long low spread (negative value) stocks.
    return RANK(-TS_MEAN(spread, spread_mean_window)) # Месячное среднее и ранг: шире спред — ниже ранг (короче позиция)