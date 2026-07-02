"""Seed #15 (H. Liquidity): Amihud illiquidity (Amihud 2002).

ILLIQ = average |return| per ruble of volume, a price-impact proxy (Kyle's lambda). Illiquid
names carry an illiquidity premium. Long high ILLIQ. Scaled by 1e6 for readable magnitudes
(rank is scale-free). Data: ret + value.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")             # дневные доходности бумаг
    value = panel["value"].unstack("secid")         # дневной оборот в рублях
    illiq = 1e6 * ret.abs() / value.where(value > 0)  # |доходность| на рубль оборота (защита от нулевого оборота)
    return RANK(TS_MEAN(illiq, 21))                 # месячное среднее и ранг: выше — неликвиднее (премия)
