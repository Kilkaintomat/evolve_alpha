"""Seed #44 (G. Low risk): Parkinson range volatility, long low (Parkinson 1980).

The high-low range estimator is ~5x more efficient than close-to-close volatility and sees
intraday turbulence that closes hide. Low-range names are the calm compounders the Calmar
objective wants. Complements #12 (close-based vol) with a different estimator on different
columns. Long low range-vol. Data: high, low.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import RANK, TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    hi = panel["high"].unstack("secid")            # максимумы дня
    lo = panel["low"].unstack("secid")             # минимумы дня
    hl = hi / lo                                   # дневной размах
    lr2 = np.log(hl.where(hl > 0)) ** 2            # квадрат лог-размаха
    park = TS_MEAN(lr2, 21) / (4.0 * np.log(2.0))  # оценка Паркинсона: дисперсия из размахов за месяц
    return -RANK(park)                             # минус ранг: узкий внутридневной размах — наверху
