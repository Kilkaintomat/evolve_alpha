from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, RANK, RSQUARE_T, ZSCORE, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core extracted data
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. Microstructure: Normalized VWAP divergence using Parkinson range volatility
    # Parkinson range is a better intraday volatility proxy, avoiding close-to-close skew
    log_range = np.log(h / (l + 1e-9))
    parkinson_vol = (log_range**2).rolling(21).mean().pow(0.5)
    vwap_pressure = -(c - vw) / (c * (parkinson_vol + 1e-9))
    
    # 2. Quality-weighted volume trend
    # Use RSQUARE_T to filter out noisy, non-trending periods
    vw_trend = EMA(ret * vol, 60) / (EMA(vol, 60) + 1e-9)
    trend_quality = RSQUARE_T(ret, 40)
    quality_trend = vw_trend * trend_quality
    
    # 3. Liquidity: Relative abnormal volume
    # Measures trading conviction relative to 60-day baseline
    avg_vol = vol.rolling(60).mean()
    abnormal_vol = vol / (avg_vol + 1e-9)
    
    # 4. Rank-based Ensemble
    # Replacing ZSCORE with RANK to enforce cross-sectional uniformity
    # This prevents dominant outliers from skewing the signal
    raw_alpha = RANK(vwap_pressure) + RANK(abnormal_vol) + RANK(quality_trend)
    
    # 5. Long-horizon smoothing to reduce turnover
    # Increased window to 180 to target the regularizer penalty directly
    # Added small weight to fast DELTA component for residual reactivity
    smoothed_factor = EMA(raw_alpha, 180) + 0.1 * DELTA(raw_alpha, 5)
    
    return RANK(smoothed_factor)