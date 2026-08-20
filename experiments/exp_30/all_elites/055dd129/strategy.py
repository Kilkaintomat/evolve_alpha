from __future__ import annotations
import pandas as pd
from helper import RANK, REGBETA, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primary data fields
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    # Use turnover ratio as a stable liquidity proxy
    vol = panel['turnover'].unstack('secid')
    
    # Estimate rolling beta to isolate idiosyncratic components
    beta = REGBETA(ret, mkt, 250)
    
    # Beta-neutralize returns
    resi_ret = ret - beta.shift(1) * mkt
    
    # Calculate gap as a signal for overnight sentiment
    gap = (o / c.shift(1)) - 1
    
    # Combine idiosyncratic return and gap
    # Use EMA to smooth the signal and reduce churn (lookback ~20 bars)
    raw_signal = EMA(resi_ret + gap, 20)
    
    # Normalize by ranked liquidity to prevent turnover noise
    # RANK() creates a stable divisor range [0, 1]
    liq_adj = RANK(EMA(vol, 60))
    
    # Construct final factor, ZSCORE ensures cross-sectional stationarity
    factor = ZSCORE(raw_signal / (liq_adj + 0.01))
    
    # Return the final ranked signal
    return RANK(factor)