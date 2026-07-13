"""Seed #34 (G. Low risk): volatility of volatility (Baltussen-Van Bekkum-Van der Grient 2018).

Uncertainty about a stock's risk level: names whose realized volatility itself swings
underperform stable-volatility names by ~10%/yr, distinct from the vol LEVEL (#12) and IVOL
(#11). Realized proxy of the option-implied original. Long low vol-of-vol. Medium decay.
Data: ret.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_STD


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")                    # дневные доходности
    vol = TS_STD(ret, 21)                                  # месячная волатильность (ряд по времени)
    vov = TS_STD(vol, 63) / vol.rolling(63, min_periods=31).mean()  # изменчивость волы, нормированная её уровнем
    return -RANK(vov)                                      # минус ранг: предсказуемый риск — наверху
