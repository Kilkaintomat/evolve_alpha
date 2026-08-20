from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, TS_STD, RANK, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and market context data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_shifted = c.shift(1)
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Faster component: 10-day overnight gap
    # Captures jump-risk and intraday mean-reversion, reducing autocorrelation (10-day window)
    gap = (o / c_shifted) - 1
    fast_signal = gap.rolling(10).mean()
    
    # 2. Beta-neutral residual return calculation
    # Isolate idiosyncratic alpha by subtracting market-beta-weighted returns
    beta = REGBETA(ret, mkt, 252)
    resid_ret = ret - beta.shift(1) * mkt
    
    # 3. Longer-term trend signal: 60-day decay-weighted residual momentum
    trend_signal = DECAYLINEAR(resid_ret, 60)
    
    # 4. Hybridize signals: Combine the faster gap signal with the residual trend
    # This balances tactical mean-reversion with persistent structural alpha
    raw_signal = fast_signal + trend_signal
    
    # 5. Volatility-scaling: Adjust for regime risk using 20-day return volatility
    # Stabilizes capital allocation during high-volatility regimes to improve Martin recency
    vol_adj = TS_STD(ret, 20)
    scaled_signal = raw_signal / (vol_adj + 1e-6)
    
    # 6. Final cross-sectional normalization
    # Robust ranking ensures consistent market-neutral output for the long-only book
    final_factor = ZSCORE(scaled_signal)
    
    return final_factor