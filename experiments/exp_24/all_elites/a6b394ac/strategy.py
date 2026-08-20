from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, RSQUARE_T, DECAYLINEAR, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack standard price and turnover inputs for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Microstructure: Normalized overnight gap signal
    # Captured as log return, ranked to neutralize extreme outlier gaps
    overnight_gap = RANK(np.log((o / (c_prev + 1e-9)).clip(0.9, 1.1)))

    # 2. Liquidity: Abnormal turnover to capture institutional conviction/shocks
    # 60 day mean provides a stable baseline for volume-based anomaly detection
    abnormal_turnover = turnover / (turnover.rolling(60).mean() + 1e-9)

    # 3. Path Quality: Parkinson-vol-normalized trend consistency
    # 60 day window provides structural stability over noisy short-term price moves
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 4. Regime Filter: Market volatility normalization
    # 60 day EWMA for market volatility provides adaptive scaling for signal exposure
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * mkt_ret.ewm(span=60, adjust=False).mean() / mkt_vol)

    # 5. Signal Synthesis: Combine signals with 480-day decay to minimize turnover
    # Using 480-bar decay to force the model to look for long-term persistence rather than fast churn
    raw_signal = (0.2 * DECAYLINEAR(overnight_gap, 480) + 
                  0.5 * DECAYLINEAR(trend_consistency, 480) + 
                  0.3 * RANK(abnormal_turnover)) * regime_mask
    
    # 6. Final Risk Adjustment: Parkinson volatility dampener
    # Dampens signals during high idiosyncratic volatility to protect the long-only book
    dampener = 1.0 / (1.0 + RANK(parkinson.rolling(60).mean()))
    final_signal = raw_signal * dampener
    
    # Return final scaled cross-sectional rank
    return RANK(final_signal)