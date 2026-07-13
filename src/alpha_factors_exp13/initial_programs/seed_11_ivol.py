"""Seed #11 (G. Low risk): idiosyncratic volatility (Ang-Hodrick-Xing-Zhang 2006).

High idiosyncratic volatility predicts abnormally LOW returns (the IVOL puzzle); calm names
also drift less, which helps the Calmar objective. Long low IVOL. Mid decay.
Data: ret + mkt_ret.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, REGBETA, TS_STD


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")                    # дневные доходности бумаг
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # дневная доходность IMOEX
    beta = REGBETA(ret, mkt, 250)                          # скользящая бета к рынку
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))        # собственная доходность (без рыночной части)
    ivol = TS_STD(resid, 21)                               # месячная волатильность собственной доходности
    return -RANK(ivol)                                     # минус ранг: спокойные бумаги получают верх рейтинга
