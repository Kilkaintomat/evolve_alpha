from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, RSQUARE_T, DECAYLINEAR, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core components for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap with rank-capping
    # Replaced hard clipping with RANK to prevent outlier influence
    overnight_gap = RANK(np.log(o / (c.shift(1) + 1e-9)))

    # 2. Liquidity Adjustment: Amihud-style friction penalty
    # Suppress signals in names where price impact (High/Low range) is high relative to volume
    amihud = np.log(high / (low + 1e-9)) / (vol + 1e-9)
    liquidity_penalty = 1.0 - RANK(amihud)

    # 3. Path Quality: Parkinson-vol-normalized trend consistency
    # Increased window to 60 for better structural trend stability
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 4. Regime Filter: Market volatility-normalized conditioning
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * mkt_ret.ewm(span=60, adjust=False).mean() / mkt_vol)

    # 5. Signal Synthesis: Combine signals with long-term decay profiles to reduce churn
    # Increased decay window to 360 to force lower autocorrelation and improve turnover costs
    raw_signal = (0.3 * overnight_gap + 0.7 * DECAYLINEAR(trend_consistency, 360)) * regime_mask
    
    # 6. Volatility adjustment: Fast 20-bar penalty to suppress recent tail risk
    fast_vol = ret.rolling(20, min_periods=5).std() + 1e-9
    final_signal = (raw_signal * liquidity_penalty) / fast_vol
    
    # Return final cross-sectional rank for stable long-only participation
    return RANK(final_signal)