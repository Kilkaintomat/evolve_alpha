from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data fields
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Idiosyncratic Signal: Extract market-neutral residual returns
    # Use 250-day rolling beta to isolate stock-specific price action
    beta = REGBETA(ret, mkt_ret, 250)
    neutral_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Decompose returns into overnight and intraday components
    # Captured microstructure friction in the gap to lower style correlation
    overnight = (o / c.shift(1)) - 1
    
    # 3. Volume-Conditioned Flow: Normalize by dollar volume
    # Amihud-style impact proxy to capture microstructure noise/alpha
    # Adjusting by overnight gap to diversify signals beyond pure momentum
    flow_signal = (neutral_ret + overnight) / (v + 1e-9)
    
    # 4. Dynamic Volatility Scaling
    # Normalize by trailing 20-day standard deviation to manage drawdown risk
    vol_adj = TS_STD(neutral_ret, 20) + 1e-9
    scaled_signal = flow_signal / vol_adj
    
    # 5. Smoothing: Decay-linear prioritizes recent information for recency-weighting
    # Increased window to 75 to balance responsiveness with turnover reduction
    smoothed = DECAYLINEAR(scaled_signal, 75)
    
    # Return cross-sectional rank for long-only book construction
    return RANK(smoothed)