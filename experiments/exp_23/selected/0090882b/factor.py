from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Corwin-Schultz spread estimation (microstructure-based liquidity)
    # Uses high/low ratio to estimate the bid-ask spread
    hl_ratio = np.log(high / low + 1e-9)
    spread = (hl_ratio**2).rolling(5).mean()
    
    # 2. Residual Momentum, volatility-adjusted to prioritize consistency
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    # Normalizing by trailing vol to target stable alpha paths (improves martin_recency)
    vol_adj = TS_STD(ret, 20) + 1e-9
    adj_momentum = resid_ret / vol_adj
    momentum_signal = DECAYLINEAR(adj_momentum, 252)
    
    # 3. Amihud Shock: Microstructure liquidity/impact proxy
    # Captured via relative turnover shock to identify illiquidity anomalies
    amihud = (ret.abs() / (val + 1e-9))
    amihud_shock = RANK(amihud / amihud.rolling(60).mean())
    
    # 4. Composite Alpha Mechanism
    # Combining risk-adjusted momentum with liquidity microstructure signals
    # Removed lead-lag (market-dependent) to improve beta-neutral book performance
    raw_signal = momentum_signal - 0.5 * RANK(spread) - 0.3 * amihud_shock
    
    # 5. Final smoothing for turnover control
    # Reduced window relative to parent to improve signal responsiveness/decay
    smoothed_signal = EMA(raw_signal, 10)
    
    return ZSCORE(smoothed_signal)