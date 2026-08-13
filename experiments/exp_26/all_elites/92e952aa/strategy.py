from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_CORR, RANK, ZSCORE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    lo = panel['low'].unstack('secid')
    hi = panel['high'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    c_lag = SHIFT(c, 1)

    # 1. Microstructure: VWAP-to-Close divergence (institutional execution slippage)
    # Normalizing by close price captures relative deviation, more persistent than range-based ratios
    pressure = (c - vw) / (c + 1e-9)
    
    # 2. Volume-conditioned conviction: 30-day correlation to improve recency response
    # Using 30d window instead of 60d allows for faster adaptation to regime shifts
    conviction = RANK(TS_CORR(ret, val, 30))
    
    # 3. Overnight Gap: Sentiment proxy
    # Rank-normalized to ensure parity in composite ensemble
    gap = RANK((o - c_lag) / (c_lag + 1e-9))
    
    # 4. Regime Gate: Dampen signals during high market volatility
    # Uses 60d rolling market standard deviation to scale down signal strength in unstable regimes
    mkt_vol = mkt_ret.rolling(60).std()
    regime_gate = 1.0 / (1.0 + mkt_vol)

    # 5. Composite Alpha Generation
    # Weighted ensemble combining microstructure pressure, conviction, and overnight gaps
    raw_signal = (0.3 * RANK(-pressure)) + (0.5 * conviction) + (0.2 * gap)
    raw_signal_gated = raw_signal * regime_gate
    
    # 6. Signal Persistence: 30-day decay window for balance between turnover and responsiveness
    # Reducing window from 60 to 30 targets the high autocorrelation/turnover bottleneck
    smoothed = DECAYLINEAR(raw_signal_gated, 30)
    
    # 7. Final cross-sectional normalization for B2 projection compatibility
    return ZSCORE(smoothed)