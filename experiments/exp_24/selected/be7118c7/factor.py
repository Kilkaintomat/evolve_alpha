from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, RSQUARE_T, DECAYLINEAR, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack inputs for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Microstructure: Normalized overnight gap signal, ranked to suppress outliers
    overnight_gap = RANK(np.log((o / (c_prev + 1e-9)).clip(0.9, 1.1)))

    # 2. Trend: Parkinson-vol-normalized consistency for structural trend capture
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Liquidity Anomaly: Abnormal turnover ratio captures potential liquidity shocks
    abnormal_turnover = turnover / (TS_MEAN(turnover, 20) + 1e-9)
    
    # 4. Regime Filter: Market volatility normalization via EWMA for dynamic macro adaptation
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * mkt_ret.ewm(span=60, adjust=False).mean() / mkt_vol)

    # 5. Signal Synthesis: Combined components with 360-day decay to reduce turnover
    # Blending gap, trend, and abnormal turnover to maximize information diversity
    raw_signal = (0.3 * DECAYLINEAR(overnight_gap, 360) + 
                  0.4 * DECAYLINEAR(trend_consistency, 360) + 
                  0.3 * RANK(abnormal_turnover)) * regime_mask
    
    # 6. Risk Adjustment: Parkinson volatility dampener to penalize intraday tail risks
    dampener = 1.0 / (1.0 + RANK(parkinson.rolling(60).mean()))
    final_signal = raw_signal * dampener
    
    # Final cross-sectional rank for long-only participation
    return RANK(final_signal)