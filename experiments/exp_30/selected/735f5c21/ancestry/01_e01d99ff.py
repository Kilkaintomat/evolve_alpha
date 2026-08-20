from __future__ import annotations
import pandas as pd
from helper import RANK, TS_SUM, REGBETA, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primary data structures for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['turnover'].unstack('secid')
    # Estimate rolling beta to isolate idiosyncratic return components
    beta = REGBETA(ret, mkt, 250)
    # Beta-neutralize returns to reduce market-wide PnL dependency
    resi_ret = ret - beta.shift(1) * mkt
    # Calculate overnight gap as a signal of overnight sentiment
    gap = (o / c.shift(1)) - 1
    # Combine idiosyncratic return and gap information, scaled by liquidity
    # We use a 60-bar window for stability to reduce signal turnover
    signal = TS_MEAN(resi_ret + gap, 60) / (TS_MEAN(vol, 60) + 1e-9)
    # Rank cross-sectionally to output a continuous, beta-neutral factor
    return RANK(signal)