from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, RSQUARE_T, DECAYLINEAR, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking inputs for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Microstructure: Normalized overnight gap signal to capture diffusion
    # Using LOG return for linearity and RANK to dampen outliers
    c_prev = c.shift(1)
    overnight_gap = RANK(np.log((o / (c_prev + 1e-9)).clip(0.9, 1.1)))

    # 2. Trend: Parkinson-volatility-normalized consistency
    # Rolling OLS (RSQUARE) captures trend quality adjusted for intraday range
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Institutional Flow: Abnormal turnover ratio
    # Measures deviations from local liquidity norms to identify momentum persistence
    abnormal_turnover = RANK(turnover / (TS_MEAN(turnover, 20) + 1e-9))

    # 4. Regime Filter: Market volatility normalization
    # Using a 120-day EWMA to provide a smoother, regime-aware scaling factor
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(1.5 * mkt_ret.ewm(span=120, adjust=False).mean() / mkt_vol)

    # 5. Signal Synthesis: Weighted combination of gap, trend, and turnover
    # Using longer 360-day decay to significantly reduce signal churn
    raw_signal = (0.3 * DECAYLINEAR(overnight_gap, 360) + 
                  0.4 * DECAYLINEAR(trend_consistency, 360) + 
                  0.3 * DECAYLINEAR(abnormal_turnover, 360)) * regime_mask
    
    # 6. Risk Adjustment: Parkinson volatility dampener
    # Penalizes high-vol regimes to ensure long-only stability
    dampener = 1.0 / (1.0 + RANK(parkinson.rolling(60).mean()))
    final_signal = raw_signal * dampener
    
    # Return final rank for cross-sectional participation
    return RANK(final_signal)