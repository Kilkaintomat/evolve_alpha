"""Seed #21 (I. Skewness): coskewness (Harvey-Siddique 2000).

Coskewness is the loading of a stock's return on the SQUARED market return: negative
coskewness means poor payoffs exactly when the market is turbulent, and such names must pay a
premium (~3.6%/yr in the original test). Long negative coskewness: a crash-insurance tilt
that also serves the Calmar objective. Data: ret + mkt_ret.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, REGBETA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")                    # дневные доходности бумаг
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # дневная доходность IMOEX
    cosk = REGBETA(ret, mkt ** 2, 252)                     # наклон на квадрат рынка: чувствительность к турбулентности
    return -RANK(cosk)                                     # минус ранг: отрицательная косая бета (страдающие в шторм) наверху
