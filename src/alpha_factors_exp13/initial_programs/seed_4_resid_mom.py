"""Seed #4 (A. Momentum): residual (idiosyncratic) momentum 12-1 (Blitz-Huij-Martens 2011).

Momentum on returns residualized against the market: strips the dynamic beta exposure of raw
momentum, roughly doubling risk-adjusted performance and cutting momentum-crash risk. Long
high residual 12-1 return. Slow decay. Data: ret + mkt_ret.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, REGBETA, TS_SUM


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")                  # дневные полные доходности бумаг
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # дневная доходность IMOEX (одна на дату)
    beta = REGBETA(ret, mkt, 250)                        # скользящая годовая бета каждой бумаги к рынку
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))      # остаток: доходность минус вчерашняя бета x рынок
    mom = TS_SUM(resid, 252) - TS_SUM(resid, 21)         # сумма остатков за год минус последний месяц (12-1)
    return RANK(mom)                                     # ранг по сечению: выше — сильнее чистый импульс
