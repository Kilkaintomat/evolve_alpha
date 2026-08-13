from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, RSQUARE_T, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Microstructure: Normalized overnight gap signal
    # Using a wider decay window (120) to reduce signal churn and transaction costs
    overnight_gap = RANK(np.log((o / (c_prev + 1e-9)).clip(0.9, 1.1)))

    # 2. Trend: Parkinson-vol-normalized consistency
    # Use 60-bar window for structural stability as per proven parent lineage
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Regime Filter: Market volatility-normalized conditioning
    # EMA-based filtering provides stability against rapid market-wide reversals
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * mkt_ret.ewm(span=60, adjust=False).mean() / mkt_vol)

    # 4. Signal Synthesis: Combine signals with distinct persistence profiles
    # Lengthening DECAYLINEAR for gap component to favor trend-following over noise
    raw_signal = (0.4 * DECAYLINEAR(overnight_gap, 120) + 0.6 * DECAYLINEAR(trend_consistency, 240)) * regime_mask
    
    # 5. Volatility adjustment: Parkinson-based range volatility penalty (intraday)
    # Replaced return-based std with range-vol to better capture sudden tail risks
    parkinson_vol = (np.log(high / (low + 1e-9))**2).rolling(20, min_periods=5).mean()
    final_signal = raw_signal / (parkinson_vol + 1e-9)
    
    # Return final cross-sectional rank for stable long-only participation
    return RANK(final_signal)