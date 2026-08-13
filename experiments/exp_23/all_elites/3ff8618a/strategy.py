from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, RANK, TS_MEAN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Overnight Gap Signal
    # Captures short-term sentiment shifts not captured by intraday returns
    gap = o / c.shift(1) - 1

    # 2. Volume-based Liquidity Weighting
    # Normalize volume to identify abnormal trading activity
    # Higher volume validates the gap signal's significance
    vol_norm = v / TS_MEAN(v, 60)
    gap_weighted = gap * vol_norm

    # 3. Market Regime Conditioning
    # Scale by the 5-day market trend to ensure the signal aligns with market direction
    # Using EWM mean for smoother trend estimation
    market_trend = EMA(mkt, 5)
    conditioned_signal = gap_weighted * np.sign(market_trend)

    # 4. Signal Smoothing
    # Use a shorter 40-day DECAYLINEAR to improve responsiveness to recent alpha regimes
    # Compared to the original 150-day window, this reduces the lag in signal decay
    smoothed = DECAYLINEAR(conditioned_signal, 40)

    # 5. Cross-sectional Normalization
    # ZSCORE standardizes the signal across the 50-name liquid universe
    # This prevents extreme outliers from dominating the ranking
    return ZSCORE(smoothed)