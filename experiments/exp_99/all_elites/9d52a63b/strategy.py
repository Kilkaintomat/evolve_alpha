from __future__ import annotations

import numpy as np
import pandas as pd

from helper import RANK, TS_MAX, TS_MIN, TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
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
    # Invert the factor and use a shorter smoothing window to align with positive correlation
    # The original factor had negative ICs, so inverting should make it long-beneficial.
    # The window was changed from 21 to 10 to explore a faster-response smoothing period.
    return RANK(-TS_MEAN(spread, 10))              # месячное среднее и ранг: шире спред — выше премия (инвертировано)