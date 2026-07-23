from __future__ import annotations

import numpy as np
import pandas as pd

from helper import EMA, RANK, TS_MAX, TS_MIN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    hi = panel["high"].unstack("secid")  # дневные максимумы
    lo = panel["low"].unstack("secid")  # дневные минимумы
    hl = hi / lo  # относительный дневной размах
    lr = np.log(hl.where(hl > 0))  # лог-размах одного дня
    # сумма квадратов лог-размахов двух соседних дней. Beta in Corwin-Schultz. Used to isolate volatility.
    beta = lr**2 + lr.shift(1)**2
    # двухдневный размах (максимум к минимуму за 2 дня). Used to capture spread over two days.
    hl2 = TS_MAX(hi, 2) / TS_MIN(lo, 2)
    gamma = np.log(hl2.where(hl2 > 0))**2  # его квадрат лог-размаха. Gamma in Corwin-Schultz.
    k = 3.0 - 2.0 * np.sqrt(2.0)  # константа Корвина-Шульца, derived from geometric Brownian motion assumptions.
    # оценка «половины спреда» based on the Corwin-Schultz formula.
    alpha = (np.sqrt(2.0 * beta) - np.sqrt(beta)) / k - np.sqrt(gamma / k)
    # эффективный спред. Transformed alpha to a percentage spread.
    spread = 2.0 * (np.exp(alpha) - 1.0) / (np.exp(alpha) + 1.0)
    # Clip negative spread estimates to zero as spread cannot be negative. Handles cases where the formula yields negative values.
    spread = spread.replace([np.inf, -np.inf], np.nan).clip(lower=0.0)
    # Invert the factor: originally, wider spread -> higher rank. Given negative ICs, we want wider spread to be lower rank.
    # Smooth with EMA over 21 days for a more responsive trend capture, then rank cross-sectionally.
    return RANK(-EMA(spread, 21))