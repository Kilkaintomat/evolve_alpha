from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, RSQUARE_T, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack inputs for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Microstructure: Normalized overnight gap signal
    # Use RANK to keep influence relative and dampen extreme outliers
    overnight_gap = RANK(np.log((o / (c_prev + 1e-9)).clip(0.9, 1.1)))

    # 2. Trend: Parkinson-vol-normalized consistency
    # 60 day window provides structural stability over noisy short-term price moves
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Regime Filter: Market volatility normalization
    # Provides stability against rapid market-wide reversals
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * mkt_ret.ewm(span=60, adjust=False).mean() / mkt_vol)

    # 4. Signal Synthesis: Combine gap and trend with long decay profiles
    # Increased gap decay to 240 to reduce high-frequency churn and turnover costs
    raw_signal = (0.4 * DECAYLINEAR(overnight_gap, 240) + 0.6 * DECAYLINEAR(trend_consistency, 240)) * regime_mask
    
    # 5. Risk Adjustment: Parkinson volatility dampener
    # Replaced reactive std with range-based vol to better capture intraday tail risks
    dampener = 1.0 / (1.0 + RANK(parkinson.rolling(60).mean()))
    final_signal = raw_signal * dampener
    
    # Return final cross-sectional rank for stable long-only participation
    return RANK(final_signal)