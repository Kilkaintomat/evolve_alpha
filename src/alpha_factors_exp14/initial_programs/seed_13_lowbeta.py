"""Seed #13 (G. Low risk): low beta (flat security market line).

The empirical security market line is too flat: low-beta names earn positive CAPM alpha. A
defensive tilt that cushions drawdowns, straight in line with the Calmar objective. Long low
beta. Slow decay. Data: ret + mkt_ret.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, REGBETA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")                    # дневные доходности бумаг
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # дневная доходность IMOEX
    beta = REGBETA(ret, mkt, 250)                          # скользящая годовая бета к рынку
    return -RANK(beta)                                     # минус ранг: низкобетовые — наверху
