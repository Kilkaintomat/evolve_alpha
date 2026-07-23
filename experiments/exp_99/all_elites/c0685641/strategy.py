from __future__ import annotations

import numpy as np
import pandas as pd

from helper import RANK, TS_MAX, TS_MIN, TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Define an optimizable window parameter for the moving average of the spread.
    # This allows the evolutionary system to find the best lookback period for smoothing.
    N_SPREAD_WINDOW = 21  # Default value, will be optimized by the harness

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
    spread = spread.replace([np.inf, -np.inf], np.nan).clip(lower=0.0)      # отрицательные оценки в ноль
    
    # The parent factor had a negative IC, indicating an inverse relationship.
    # Inverting the spread before ranking aligns the signal for positive correlation with returns.
    # The factor now aims to rank lower-spread stocks higher, assuming they outperform.
    return RANK(-TS_MEAN(spread, N_SPREAD_WINDOW)) # месячное среднее и ранг: уже спред — выше премия (инвертирован)