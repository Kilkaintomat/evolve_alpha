from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_STD, ZSCORE, RANK, TS_MAX, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Measures daily price range as an indicator of information-driven friction
    h_lo = (np.log(h / l))**2
    spread = EMA(h_lo, 10).replace(0.0, np.nan)
    liquidity_friction = RANK(spread)

    # 2. Overnight component: Gap risk filtered by 20-day volatility
    # Using a shorter, more responsive vol scale to derisk during overnight volatility spikes
    gap = (o / c.shift(1)) - 1.0
    vol_20d = TS_STD(ret, 20).replace(0.0, np.nan)
    overnight_gap = ZSCORE(gap / (vol_20d + 1e-9))

    # 3. Momentum trend: Shortened window to 30 days for better regime responsiveness
    # Replaced 90-day signal with a more agile trend feature
    up_day = (c > c.shift(1)).astype(float)
    dn_day = (c < c.shift(1)).astype(float)
    trend_signal = DECAYLINEAR(up_day - dn_day, 30)

    # 4. Regime-aware volatility filter
    # Scaling by recent vol ensures signals are suppressed in high-volatility, low-alpha regimes
    recent_vol = TS_STD(ret, 30).replace(0.0, np.nan)
    
    # 5. Composite signal: Combine liquidity friction, sentiment, and trend
    # Using additive cross-sectional RANK to maintain bounded distribution
    raw_signal = trend_signal + overnight_gap - liquidity_friction
    
    # 6. Final factor: Apply regime-aware dampening and smoothing
    # Smoothing with 10-day decay to reduce turnover while keeping the factor responsive
    factor = DECAYLINEAR(raw_signal / (recent_vol + 1e-9), 10)
    
    return factor