from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MAX, REGBETA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")   # дневные доходности (даты x бумаги)
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # дневная доходность IMOEX (одна на дату)

    # Estimate beta for residualization, using a common window length for robustness
    beta = REGBETA(ret, mkt, 250)      # скользящая годовая бета каждой бумаги к рынку
    # Calculate residual returns by subtracting market-attributable returns
    # Use shifted beta to prevent look-ahead bias
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0)) # остаток: доходность минус вчерашняя бета x рынок

    # Calculate the maximum daily residual return over a month (lottery effect)
    # Applied to residual returns to isolate idiosyncratic 'lottery' behavior
    resid_mx = TS_MAX(resid, 21)                  # максимальный дневной выстрел за месяц из остаточной доходности

    # Rank the residual maximum returns. The sign is positive to explore if high residual lottery
    # might correlate with higher future returns, reversing the original hypothesis given its poor performance.
    return RANK(resid_mx)                      # ранг: выше — сильнее чистый лотерейный эффект