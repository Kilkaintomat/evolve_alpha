from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MEAN, TS_SUM, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Beta-neutralize returns and gaps to focus on idiosyncratic signals
    beta = REGBETA(ret, mkt, 250).shift(1)
    resid_ret = ret - beta * mkt
    gap = (o / c.shift(1) - 1) - beta * mkt

    # 2. VWAP pressure metric: divergence of price from volume-weighted average
    # Normalize by price to make it scale-invariant
    vwap_pressure = (c - vwap) / c

    # 3. Liquidity adjustment: penalize transient volume spikes
    # Use 60-bar median turnover to isolate flow from volume noise
    med_turnover = turnover.rolling(60, min_periods=40).median()
    adj_flow = vol / med_turnover.replace(0, np.nan)

    # 4. Combine signals: VWAP pressure weighted by adj_flow, adjusted by overnight gap
    # Use a 5-day window for sensitivity to microstructure dynamics
    raw_signal = (vwap_pressure * adj_flow) + (gap * 0.5)
    factor = raw_signal.rolling(5, min_periods=3).mean()

    # Return factor
    return factor