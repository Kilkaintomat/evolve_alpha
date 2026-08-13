from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, RSQUARE_T, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core pricing and volume data from panel
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Microstructure: Normalized overnight gap signal
    # Use RANK to control for outliers and standardize diffusion patterns
    overnight_gap = RANK(np.log((o / (c.shift(1) + 1e-9)).clip(0.95, 1.05)))

    # 2. Trend: Parkinson-volatility normalized consistency
    # Extended window to 60 for structural reliability
    log_range = np.log((high / (low + 1e-9)).clip(1, 10)) ** 2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Liquidity Adjustment: Dampen based on turnover ratio (abnormal turnover)
    # Log-transform helps normalize extreme liquidity spikes
    liquidity_damp = 1.0 / (1.0 + np.log1p(turnover / (turnover.rolling(20).mean() + 1e-9)))

    # 4. Volatility-of-Volatility Filter (Risk-Management)
    # Suppress signals during regime-shifting periods (high vol-of-vol)
    parkinson_vol_vol = parkinson.rolling(20).std() / (parkinson.rolling(60).mean() + 1e-9)
    vol_dampener = 1.0 / (1.0 + RANK(parkinson_vol_vol))

    # 5. Regime Filter: Market volatility normalization
    # EWMA market return provides dynamic reaction vs 60-day volatility
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * mkt_ret.ewm(span=60, adjust=False).mean() / mkt_vol)

    # 6. Signal Synthesis: Combine signals with long 360-day decay
    # Increased decay window lowers signal turnover and improves stability
    combined_raw = (0.4 * overnight_gap + 0.6 * trend_consistency) * liquidity_damp
    smoothed_signal = DECAYLINEAR(combined_raw, 360) * regime_mask * vol_dampener
    
    # Final return for cross-sectional ranking
    return RANK(smoothed_signal)