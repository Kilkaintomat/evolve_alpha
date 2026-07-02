"""Seed #9 (B. Reversal): residual short-term reversal (Blitz-Huij-Lansdorp-Verbeek 2013).

The one-month reversal on market-residual returns: removing the market component makes it
steadier than the raw version (the dip must be the stock's own, not the index's). Fast decay.
Data: ret + mkt_ret.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, REGBETA, TS_SUM


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")                    # дневные доходности бумаг
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # дневная доходность IMOEX
    beta = REGBETA(ret, mkt, 250)                          # скользящая бета бумаги к рынку
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))        # собственная (очищенная от рынка) доходность
    st = TS_SUM(resid, 21)                                 # накопленный собственный ход за месяц
    return -RANK(st)                                       # минус ранг: свои падения откупаем, свои взлёты избегаем
