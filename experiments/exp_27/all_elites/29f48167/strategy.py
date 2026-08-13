from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for factor calculation
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Corwin-Schultz Spread Proxy: Estimate liquidity based on daily range
    # High-low ratios serve as a proxy for the structural bid-ask spread
    high_low_sum = (np.log(high / (low + 1e-9))**2)
    c_s_spread = EMA(high_low_sum, span=20)

    # 2. Parkinson Volatility: Tracking regime-specific dispersion
    # EMA allows for more fluid regime adaptation compared to static windows
    parkinson = (np.log(high / (low + 1e-9))**2) / (4 * np.log(2))
    vol_regime = EMA(parkinson, span=60)

    # 3. Market Trend Deviation: Capture directional regime context
    # Modulating trend strength by how far the market has deviated from its recent mean
    mkt_trend = mkt_ret - TS_MEAN(mkt_ret, 60)

    # 4. Liquidity and Vol-Adjusted Momentum
    # Combine trend with liquidity costs and market regime context
    trend_strength = EMA(ret, span=20)
    raw_signal = (trend_strength * (1 + mkt_trend)) / (c_s_spread + 1e-9) / (vol_regime + 1e-9)

    # 5. Long-Horizon Smoothing: 90-day EMA to reduce churn
    # Reducing churn is essential for minimizing the turnover regularizer penalty
    smoothed = EMA(raw_signal, span=90)

    # 6. Final Ranking for Beta-Neutral projection
    # ZSCORE keeps the cross-sectional distribution intact for the projection engine
    return ZSCORE(smoothed)