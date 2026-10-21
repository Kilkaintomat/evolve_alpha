"""Seed #20 (I. Skewness): idiosyncratic skewness (Boyer-Mitton-Vorkink 2010).

High idiosyncratic skewness predicts low returns: investors overpay for positively skewed
payoffs. Realized skewness of market-residual returns proxies the expected one. Long low
skewness. Mid decay. Data: ret + mkt_ret.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, REGBETA, TS_SKEW


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")                    # дневные доходности бумаг
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # дневная доходность IMOEX
    beta = REGBETA(ret, mkt, 250)                          # скользящая бета к рынку
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))        # собственная доходность бумаги
    skew = TS_SKEW(resid, 63)                              # асимметрия собственной доходности за квартал
    return -RANK(skew)                                     # минус ранг: без правого «лотерейного» хвоста — наверху
