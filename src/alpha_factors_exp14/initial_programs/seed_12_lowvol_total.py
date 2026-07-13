"""Seed #12 (G. Low risk): total volatility, the low-volatility anomaly.

Calm names earn more per unit of risk; no factor model needed. A defensive tilt that suits
the Calmar objective directly. Long low volatility. Slow decay. Data: ret.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_STD


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")   # дневные доходности (даты x бумаги)
    vol = TS_STD(ret, 21)                 # волатильность за последний месяц
    return -RANK(vol)                     # минус ранг: наименее волатильные — наверху
