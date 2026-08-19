from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, TS_MEAN, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volume data for microstructure analysis
    # Unstacking to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')

    # Parkinson Volatility as a proxy for intraday range-based noise
    # Normalizing by this range helps filter out volatile, low-conviction price moves
    parkinson = (LOG(h / l))**2
    avg_parkinson = TS_MEAN(parkinson, 60)
    
    # Abnormal Turnover: Measure liquidity shocks relative to 60-bar baseline
    # High turnover relative to mean suggests institutional activity
    avg_v = TS_MEAN(v, 60)
    abnormal_vol = v / avg_v.replace(0, 1.0)

    # Normalized reversal mechanism: Close-to-low proximity adjusted for liquidity
    # A lower low-to-close relative to the range and volume implies an oversold condition
    # We use a 20-bar lookback for the minimum price floor
    from helper import TS_MIN
    raw_signal = (TS_MIN(l, 20) / c) * abnormal_vol / (avg_parkinson + 1e-6)
    
    # Smooth with DECAYLINEAR to suppress noise and control turnover
    # 60-bar window provides persistence and reduces churn significantly
    smoothed_signal = DECAYLINEAR(raw_signal, 60)
    
    # Final cross-sectional ZSCORE to ensure ranking stability
    return ZSCORE(smoothed_signal)